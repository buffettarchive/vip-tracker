"""fix_profile_style.py - 영문 회사 프로필에서 출처를 가리키는 문장을 미국 금융 사이트 문체로 다시 씀

'the source says', 'according to the report', 'the report expects' 처럼 원문 자료를 가리키는 표현은 AI가 쓴 글처럼 보인다.
그런 문장만 골라 Claude(Haiku)로 다시 쓰고 결과를 screener_cache/profile_style.json {원문 문장: 고친 문장}에 저장한다.
빈 문자열이면 그 문장을 뺀다(자료 자체에 관한 문장). build_stocks.py가 페이지를 만들 때 이 표로 바꿔 쓴다.
숫자, 고유명사, 사실은 바꾸지 않는다. 환경 변수 ANTHROPIC_API_KEY.
"""
import glob
import json
import threading
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests

sys.path.insert(0, ".")
KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL = os.environ.get("STYLE_MODEL", "claude-haiku-5-5")
OUT = "screener_cache/profile_style.json"
META = re.compile(r"\b(the source|the report|this report|according to|\bSources?:|report's|source's|reports? (?:say|says|said|states|notes|expects|estimates|projects|describes)|describes? (?:it|itself|them|this|the company) as|the filing|the company states|states that|is described as|the business report|annual report|IR report|KIRS|the document|the analyst report|research report)", re.I)
SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(])")
# 출처 표현이 없어도 AI 문체 낱말이 있는 문단도 다시 씀 (humanizer 규칙). 낱말 하나만으로는 오탐이 많아 두 개 이상이거나 강한 표현일 때만
AIW = re.compile(r"\b(delve|leverag(?:e|es|ing)|underscor(?:e|es|ing)|notably|robust|showcas(?:e|es|ing)|pivotal|realm|landscape|foster(?:s|ing)?|navigat(?:e|es|ing)|comprehensive|cutting-edge|seamless(?:ly)?|serves as|stands as|boasts?|testament|tapestry|intricate|crucial|additionally|it is worth noting|meaningful|enduring|groundbreaking|highlighting|reflecting|not just)\b", re.I)
STRONG = re.compile(r"\b(delve|serves as|stands as|testament|tapestry|it is worth noting|not just|groundbreaking|cutting-edge|seamless)\b", re.I)


def needs(text):
    return bool(META.search(text) or STRONG.search(text) or len(AIW.findall(text)) >= 2)


FIELDS = ("tagline", "overview", "products", "customers", "competition", "milestones", "segments", "governance", "points", "risks")

SYSTEM = """You edit company profile paragraphs for a US-style stock research website (think Finviz or StockAnalysis company profiles).
Each input paragraph refers to its own source somewhere (for example "the source says", "according to the report", "the report expects", "the company describes it as", "Source:").
Change only the words that refer to the source. Leave every other sentence exactly as it is. State the information directly, the way a professional American financial site would, with no reference to any source, report, filing, document, author or analyst note.
Rules:
- Keep every fact, number, unit, date, name and product exactly. Do not add facts or opinions.
- A forecast or judgment that came from the report becomes a plain expectation ("2026 sales are expected to ...", "Demand is expected to ...") or, for a company claim, "the company says" only if the claim is promotional and cannot be stated as fact (for example "the only domestic supplier").
- Remove sentences that are only about the source itself (what document it is, that it was AI generated, that it does not mention something, chart versus text discrepancies). If nothing is left, return an empty string.
- Plain, dry, data-first American English, the tone of a financial data site investors read every day. No em dashes, no en dashes, no middle dots, no double quotes, no semicolons unless needed.
- While editing, also remove signs of AI writing (from the Wikipedia guide Signs of AI writing): "not just X but Y" contrasts, dramatic one-line closers, staged openers, forced groups of three, stacked hedges ("could potentially"), inflated significance, vague praise, "-ing" tails that add commentary ("highlighting", "underscoring", "reflecting"), sales words (groundbreaking, seamless, cutting-edge, robust, comprehensive), borrowed authority ("experts say"), "serves as", "stands as", "boasts", "features" used instead of is, are or has, and words like delve, leverage, underscore, notably, showcase, pivotal, realm, landscape, foster, navigate, crucial, additionally, testament, tapestry, intricate, meaningful, it is worth noting. Use is, are, has. Keep the strength of every claim, number and comparison exactly.
- Return ONLY a JSON array of strings, one rewritten paragraph per input paragraph, same length and order."""


def load(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, list):
        for x in o:
            yield from strings(x)
    elif isinstance(o, dict):
        if "en" in o:
            yield from strings(o["en"])
        else:
            for v in o.values():
                if isinstance(v, (dict, list)):
                    yield from strings(v)


def collect():
    """출처를 가리키는 표현이 있는 영문 문단 (build_stocks.tidy_en을 거친 뒤의 모양 그대로)"""
    import build_stocks as B
    out = set()
    for f in glob.glob("screener_cache/profiles/*.json"):
        d = load(f, {})
        typ = (d.get("source") or {}).get("type")
        for k in FIELDS:
            for s in strings(d.get(k)):
                s = B.tidy_en(s, typ) or ""
                if s:
                    out.add(s)
    return sorted(out)


NUM = re.compile(r"\d[\d,.]*")


def same_numbers(a, b):
    """고친 글에 원문 숫자가 모두 남아 있는지 (뺀 문장의 숫자는 예외로 두지 않음: 숫자가 사라지면 원문 유지)"""
    na = {x.rstrip(".,") for x in NUM.findall(a)}
    nb = {x.rstrip(".,") for x in NUM.findall(b)}
    return na <= nb


def rewrite(batch):
    body = {"model": MODEL, "max_tokens": 8000, "system": SYSTEM,
            "messages": [{"role": "user", "content": json.dumps(batch, ensure_ascii=False)}]}
    for i in range(4):
        try:
            r = requests.post("https://api.anthropic.com/v1/messages", json=body, timeout=180,
                              headers={"x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
            if r.status_code in (429, 529) or r.status_code >= 500:
                time.sleep(10 * (i + 1))
                continue
            r.raise_for_status()
            txt = "".join(c.get("text", "") for c in r.json().get("content", []))
            arr = json.loads(txt[txt.index("["):txt.rindex("]") + 1])
            if isinstance(arr, list) and len(arr) == len(batch):
                return [str(x).strip() for x in arr]
        except Exception as e:
            print("[style] 실패", type(e).__name__, flush=True)
            time.sleep(5)
    return None


BAD = re.compile("[\u2014\u2013\u00b7\u201c\u201d\"]")


def main():
    if not KEY:
        sys.exit("ANTHROPIC_API_KEY 없음")
    cache = load(OUT, {})
    done2 = set(cache.pop("__humanized__", []))      # humanizer 규칙으로 한 번 본 원문
    # 원문을 키로, 지금 화면에 나가는 글(고친 글이 있으면 그것)이 규칙에 걸리면 다시 씀
    todo = [s for s in collect() if s not in done2 and needs(cache.get(s, s))]
    limit = int(os.environ.get("STYLE_MAX", "40000"))
    todo = todo[:limit]
    print(f"[style] 고칠 문장 {len(todo)}개 (기존 {len(cache)}개)", flush=True)
    batches = [todo[i:i + 12] for i in range(0, len(todo), 12)]
    done = [0]
    lock = threading.Lock()

    def save():
        # 스레드가 cache를 바꾸는 중에 쓰지 않게 잠그고, 임시 파일에 다 쓴 뒤 바꿔 끼움 (중간에 끊겨도 깨진 JSON이 남지 않게)
        with lock:
            snap = dict(cache, __humanized__=sorted(done2))
        tmp = OUT + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(snap, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        os.replace(tmp, OUT)

    def job(b):
        with lock:
            src = [cache.get(a, a) for a in b]
        res = rewrite(src)
        if not res:
            return
        with lock:
            apply(b, res)
            done[0] += 1
            n = done[0]
        if n % 50 == 0:
            save()
            print(f"[style] {done[0]}/{len(batches)} 묶음", flush=True)

    def apply(b, res):
        for a, x in zip(b, res):
            x = BAD.sub(lambda m: "," if m.group(0) in "\u2014\u2013" else ("" if m.group(0) != "\u00b7" else ","), x).strip()
            if x and META.search(x):
                continue                     # 아직 출처를 가리키면 쓰지 않음 (다음 실행에서 다시)
            if x and not same_numbers(cache.get(a, a), x):
                continue                     # 숫자가 빠지거나 바뀌면 원문 유지
            cache[a] = x
            done2.add(a)                     # 받아들인 것만 끝난 것으로 (출처 표현이 남거나 숫자가 바뀌어 버린 문단은 다음 실행에서 다시)

    with ThreadPoolExecutor(6) as ex:
        list(ex.map(job, batches))
    save()
    print(f"[style] 완료: 표 {len(cache)}개", flush=True)


if __name__ == "__main__":
    main()
