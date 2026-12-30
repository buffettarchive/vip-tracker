"""한국어 → 영어 번역 공용 모듈: DeepL → Google Gemini(무료 티어) 순서

환경 변수
  DEEPL_API_KEY   DeepL 키 (없거나 월 한도 90%를 넘었거나 456 등 오류면 Gemini로 넘어감)
  GEMINI_API_KEY  Google AI Studio 키 (없으면 Gemini 단계는 건너뜀)
  GEMINI_MODEL    선택. 기본 gemini-3.1-flash-lite, 404면 gemini-3.5-flash-lite, gemini-flash-lite-latest

translate(texts) → 입력과 같은 순서의 리스트. 번역하지 못한 항목은 None.
SDK 없이 REST만 사용한다.
"""
import json
import os
import re
import time

import requests

DEEPL_KEY = os.environ.get("DEEPL_API_KEY", "")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODELS = [m for m in dict.fromkeys([os.environ.get("GEMINI_MODEL", ""), "gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-flash-lite-latest"]) if m]
DEEPL_LIMIT_RATIO = 0.9
GEMINI_GAP = 4.5               # 무료 티어 분당 요청 한도 보호 (초)

S = requests.Session()
_state = {"deepl": None, "gemini": True, "model": 0, "last": 0.0}
used = {"deepl": 0, "gemini": 0}

PROMPT = """You translate Korean stock market text (Korean listed companies, DART filings, news headlines, ETF names, business segments) into concise, natural financial English as used by Bloomberg, Reuters and Finviz.

Rules:
- Return ONLY a JSON array of strings, the same length and order as the input array. One output per input. Never merge, split or skip items.
- Keep numbers, tickers, units, percentages and dates exactly. Convert 억원 / 조원 amounts to KRW with the same figure (e.g. 500억원 -> KRW 50 billion, 1조2천억원 -> KRW 1.2 trillion).
- Keep company and brand names in their official English form when well known (삼성전자 Samsung Electronics, SK하이닉스 SK hynix, 현대차 Hyundai Motor, LG에너지솔루션 LG Energy Solution); otherwise romanize.
- No Korean characters in the output. No explanations, no quotes around items, no trailing periods on headlines.
- Glossary:
  수주잔고 order backlog; 수주 order win; 흑자전환 swing to profit; 적자전환 swing to loss; 적자지속 continued loss;
  유상증자 rights offering (paid-in capital increase); 무상증자 bonus issue; 전환사채 convertible bonds; 신주인수권부사채 bonds with warrants;
  자기주식 취득 share buyback; 자기주식 소각 share cancellation; 자사주 treasury shares; 공매도 short selling; 대차잔고 stock lending balance;
  주주환원 shareholder returns; 배당 dividend; 실적 컨센서스 earnings consensus; 어닝 서프라이즈 earnings beat; 어닝 쇼크 earnings miss;
  목표주가 상향 target price raised; 목표주가 하향 target price cut; 투자의견 rating; 매수 Buy; 중립 Hold; 비중확대 Overweight;
  영업이익 operating profit; 매출 revenue; 순이익 net profit; 잠정실적 preliminary results; 최대주주 largest shareholder; 특수관계인 related parties;
  상장폐지 delisting; 관리종목 administrative issue designation; 거래정지 trading halt; 코스피 KOSPI; 코스닥 KOSDAQ; 외국인 foreign investors; 기관 institutions; 개인 retail investors.

Input:
"""


def _deepl_ok():
    """DeepL을 쓸 수 있는지 한 번만 확인 (키, 월 한도 90%)"""
    if _state["deepl"] is not None:
        return _state["deepl"]
    ok = bool(DEEPL_KEY)
    if ok:
        try:
            u = S.get(_deepl_host() + "/v2/usage", headers={"Authorization": "DeepL-Auth-Key " + DEEPL_KEY}, timeout=15).json()
            c, lim = u.get("character_count", 0), u.get("character_limit") or 0
            print(f"[DeepL] 사용량 {c:,}/{lim:,}")
            if lim and c > lim * DEEPL_LIMIT_RATIO:
                print("[DeepL] 월 한도 90% 초과, Gemini 사용")
                ok = False
        except Exception as e:
            print("[DeepL] 사용량 확인 실패", e)
    _state["deepl"] = ok
    return ok


def _deepl_host():
    return "https://api-free.deepl.com" if DEEPL_KEY.endswith(":fx") else "https://api.deepl.com"


def _deepl(chunk):
    r = S.post(_deepl_host() + "/v2/translate", headers={"Authorization": "DeepL-Auth-Key " + DEEPL_KEY},
               data=[("text", t) for t in chunk] + [("source_lang", "KO"), ("target_lang", "EN-US")], timeout=60)
    if r.status_code != 200:
        print(f"[DeepL] HTTP {r.status_code} {r.text[:150]}, 이후 Gemini 사용")
        _state["deepl"] = False
        return None
    used["deepl"] += sum(map(len, chunk))
    return [x.get("text") or None for x in r.json().get("translations", [])]


def _gemini(chunk, prompt=None):
    for attempt in range(3):
        if _state["model"] >= len(GEMINI_MODELS):
            _state["gemini"] = False
            return None
        wait = GEMINI_GAP - (time.time() - _state["last"])
        if wait > 0:
            time.sleep(wait)
        _state["last"] = time.time()
        model = GEMINI_MODELS[_state["model"]]
        body = {
            "contents": [{"role": "user", "parts": [{"text": (prompt or PROMPT) + json.dumps(chunk, ensure_ascii=False)}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json",
                                 "responseSchema": {"type": "ARRAY", "items": {"type": "STRING"}}},
        }
        try:
            r = S.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                       headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"}, json=body, timeout=120)
        except Exception as e:
            print("[Gemini] 오류", e)
            # 시간 초과는 묶음이 커서인 경우가 많음: 반으로 나눠 다시 (같은 묶음을 그대로 재시도하지 않음)
            if "timed out" in str(e).lower() and len(chunk) > 4:
                h = len(chunk) // 2
                return (_gemini(chunk[:h], prompt) or [None] * h) + (_gemini(chunk[h:], prompt) or [None] * (len(chunk) - h))
            continue
        if r.status_code == 404:
            print(f"[Gemini] {model} 없음, 다음 모델")
            _state["model"] += 1
            continue
        if r.status_code == 429 or r.status_code >= 500:
            m = re.search(r'"retryDelay":\s*"(\d+)', r.text)
            d = min(int(m.group(1)) if m else 30, 60)
            if "PerDay" in r.text or "per day" in r.text.lower():
                # 무료 일일 한도는 모델마다 따로: 다음 모델로 (모두 쓰면 이번 실행 중단)
                print(f"[Gemini] {model} 일일 한도 도달, 다음 모델")
                _state["model"] += 1
                continue
            print(f"[Gemini] HTTP {r.status_code}, {d}초 후 재시도")
            time.sleep(d)
            continue
        if r.status_code != 200:
            print(f"[Gemini] HTTP {r.status_code} {r.text[:200]}")
            _state["gemini"] = False
            return None
        try:
            txt = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
            arr = json.loads(txt)
        except Exception as e:
            print("[Gemini] 응답 해석 실패", e)
            continue
        if not isinstance(arr, list) or len(arr) != len(chunk):
            print(f"[Gemini] 개수 불일치 {len(arr) if isinstance(arr, list) else '?'}/{len(chunk)}")
            if len(chunk) > 1:
                h = len(chunk) // 2
                return (_gemini(chunk[:h], prompt) or [None] * h) + (_gemini(chunk[h:], prompt) or [None] * (len(chunk) - h))
            return None
        used["gemini"] += sum(map(len, chunk))
        return [str(x).strip() or None if x is not None else None for x in arr]
    return None


def translate(texts, chunk_size=40, prompt=None, gemini_only=False):
    """texts와 같은 순서의 번역 리스트 (실패 항목 None). DeepL이 막히면 Gemini로 이어서 번역"""
    out = [None] * len(texts)
    for i in range(0, len(texts), chunk_size):
        chunk = texts[i:i + chunk_size]
        res, src = None, ""
        if not gemini_only and _deepl_ok():
            try:
                res, src = _deepl(chunk), "deepl"
            except Exception as e:
                print("[DeepL] 오류", e)
                _state["deepl"] = False
        if res is None and GEMINI_KEY and _state["gemini"]:
            res, src = _gemini(chunk, prompt), "gemini"
        if res is None:
            if not (_state["deepl"] or (GEMINI_KEY and _state["gemini"])):
                break
            continue
        for j, x in enumerate(res[:len(chunk)]):
            # DeepL 결과는 예전처럼 그대로 (호출부가 거름), Gemini 결과는 한글이 남으면 버림
            if x and (src == "deepl" or not re.search(r"[가-힣]", x)):
                out[i + j] = x
    return out


def available():
    return bool(DEEPL_KEY or GEMINI_KEY)


def summary():
    return f"DeepL {used['deepl']:,}자 / Gemini {used['gemini']:,}자"
