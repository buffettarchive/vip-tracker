#!/usr/bin/env python3
"""
fetch_contracts.py - 단일판매ㆍ공급계약 공시 데이터베이스 (수주와 공급계약)

  공시 목록: DART list.json 거래소 수시공시(I001)에서 이름에 단일판매ㆍ공급계약체결, 단일판매ㆍ공급계약해지가 들어간 것.
            처음에는 2016-01부터 3개월 창으로 훑고(screener_cache/contracts_list.json에 창별로 기록), 그 뒤로는 최근 10일만.
  본문:     document.xml의 공시 표를 항목별로 읽음. 접수번호별로 screener_cache/contracts_docs.json에 저장해 한 번만 읽음.
            최신 공시부터, 한 번 실행에 CONTRACT_BUDGET건(기본 2500, DART 하루 한도 2만 건을 다른 수집과 나눠 씀).
  묶기:     기재정정은 본문의 관련공시 날짜로 원래 계약 공시에 붙여 금액, 기간을 최신 값으로 바꾸고 최초 금액을 남김.
            해지 공시는 관련공시 날짜로 원래 계약에 해지일, 해지금액을 붙임.
  번역:     계약명, 계약 상대, 지역, 계약 구분은 trlib(DeepL → Gemini)로 영어. screener_cache/contracts_en.json에 저장.
  출력:     screener_cache/contracts.json {종목코드: [계약, 최신순]} (종목 페이지와 스크리너가 읽음)

자회사 주요경영사항으로 낸 공시(모회사가 자회사 계약을 대신 공시)는 sub=1로 표시하고 그대로 둔다.
금액은 공시 표의 원화 금액 그대로이며 추정하지 않는다.
"""
import datetime as dt
import io
import json
import os
import re
import sys
import time
import zipfile

import requests

sys.path.insert(0, ".")
from bizlib import grid

KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()
KEY = os.environ.get("DART_API_KEY", "")
DART = "https://opendart.fss.or.kr/api"
C = "screener_cache"
BUDGET = int(os.environ.get("CONTRACT_BUDGET", "2500"))
START = dt.date(2016, 1, 1)
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
CALLS = [0]
import threading
LOCK = threading.Lock()
LAST = [0.0]
PARSER = 3          # 파서를 고치면 올림: 그보다 낮은 버전에서 실패한 공시를 다시 읽음
GAP = float(os.environ.get("CONTRACT_GAP", "0.3"))
T0 = time.time()
MAX_MIN = float(os.environ.get("CONTRACT_MINUTES", "100"))
WORKERS = int(os.environ.get("CONTRACT_WORKERS", "6"))
RESERVE = int(os.environ.get("CONTRACT_LIST_RESERVE", "300"))   # 본문을 받고 과거 목록용으로 남기는 호출


def log(*a):
    print(dt.datetime.now(KST).strftime("%H:%M:%S"), *a, flush=True)


def load(p, d):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return d


def save(p, obj):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, p)


def out_of_budget():
    return CALLS[0] >= BUDGET or (time.time() - T0) / 60 > MAX_MIN


def dart(ep, **p):
    if out_of_budget():
        return None
    with LOCK:
        CALLS[0] += 1
        # DART는 1분에 1,000건 가까이 받으면 잠시 응답을 끊음: 호출 시작 간격을 GAP초 이상으로 (분당 약 200건)
        w = LAST[0] + GAP - time.time()
        if w > 0:
            time.sleep(w)
        LAST[0] = time.time()
    p["crtfc_key"] = KEY
    for i in range(3):
        try:
            r = S.get(f"{DART}/{ep}", params=p, timeout=40)
            if ep.endswith(".json"):
                j = r.json()
                if j.get("status") == "020":
                    log("DART 호출 한도 초과, 중단")
                    CALLS[0] = BUDGET
                    return None
                return j
            return r
        except Exception:
            time.sleep(2 + 3 * i)
    return None


def tight(s):
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", s or ""))


def clean(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def num(t):
    s = tight(t).replace(",", "")
    m = re.match(r"^-?\d+(?:\.\d+)?$", s)
    return float(s) if m else None


def ymd(t):
    m = re.search(r"(\d{4})[-.년\s]*(\d{1,2})[-.월\s]*(\d{1,2})", t or "")
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
    except ValueError:
        return None


# ── 공시 목록 ──────────────────────────────────────────────
def kind_of(nm):
    s = nm.replace(" ", "")
    if "단일판매ㆍ공급계약체결" in s or "단일판매·공급계약체결" in s:
        return "sign"
    if "단일판매ㆍ공급계약해지" in s or "단일판매·공급계약해지" in s:
        return "cancel"
    return None


def list_window(a, b, L):
    """[a, b] 구간(3개월 이하)의 계약 공시를 L에 넣음. 끝까지 읽으면 True"""
    for page in range(1, 1000):
        j = dart("list.json", bgn_de=a.strftime("%Y%m%d"), end_de=b.strftime("%Y%m%d"), pblntf_ty="I", pblntf_detail_ty="I001", page_no=page, page_count=100)
        if j is None:
            return False
        for x in j.get("list") or []:
            if x.get("stock_code") and kind_of(x.get("report_nm", "")):
                L[x["rcept_no"]] = [x["rcept_dt"], x["stock_code"], x["report_nm"], x.get("corp_name", "")]
        if page >= int(j.get("total_page") or 1):
            return True
    return True


def windows():
    out, a = [], START
    while a <= TODAY:
        m = a.month + 3
        b = dt.date(a.year + (m - 1) // 12, (m - 1) % 12 + 1, 1) - dt.timedelta(days=1)
        out.append((a, min(b, TODAY)))
        a = b + dt.timedelta(days=1)
    return out


def update_list(older=False):
    """older=False: 최근 10일만. older=True: 아직 안 훑은 과거 3개월 창(최근 것부터)을 남은 호출로"""
    st = load(f"{C}/contracts_list.json", {"done": [], "items": {}})
    L = st["items"]
    if not older:
        list_window(TODAY - dt.timedelta(days=10), TODAY, L)
    else:
        for a, b in reversed(windows()):
            k = a.isoformat()
            if k in st["done"] or b >= TODAY - dt.timedelta(days=10):
                continue
            if out_of_budget():
                break
            if list_window(a, b, L):
                st["done"].append(k)
                log(f"목록 {a}~{b} 완료, 누계 {len(L)}건, 호출 {CALLS[0]}")
    save(f"{C}/contracts_list.json", st)
    return st


# ── 본문 ─────────────────────────────────────────────────
def doc_text(rno):
    r = dart("document.xml", rcept_no=rno)
    if r is None:
        return None
    if getattr(r, "content", b"")[:2] != b"PK":
        return ""
    try:
        z = zipfile.ZipFile(io.BytesIO(r.content))
        raw = z.read(max(z.namelist(), key=lambda n: z.getinfo(n).file_size))
    except Exception:
        return ""
    for enc in ("utf-8", "euc-kr", "cp949"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", "ignore")


def parse(x, kind):
    """공시 본문 → 항목 dict. 계약 표(계약금액이나 해지금액이 있는 표)를 찾지 못하면 None"""
    body = None
    for tb in re.findall(r"<TABLE.*?</TABLE>", x, flags=re.S | re.I):
        g = grid(tb)
        keys = "".join(tight("".join(r[:2])) for r in g if r)
        # 본문 표: 계약내역(또는 해지내역) 줄이 있고 정정사항 표가 아닌 것 (한 칸짜리 안내 문단 표는 제외)
        if len(g) >= 5 and ("계약내역" in keys or "해지내역" in keys) and "정정항목" not in keys:
            body = g
            break
    if body is None:
        return parse_corr(x)
    o = {}
    pending_note = False
    for r in body:
        if not r:
            continue
        a, b, v = tight(r[0]), tight(r[1]) if len(r) > 1 else "", clean(r[-1])
        if pending_note:
            if v and not a.startswith("※"):
                o["note"] = v[:600]
            pending_note = False
        hit = [i for i, c in enumerate(r) if "관련공시" in tight(c)]
        if hit:
            # ※ 관련공시 | 2026-10-02 단일판매ㆍ공급계약체결 (해지 공시는 기타 사항 줄 안에 같은 형태)
            tail = [ymd(c) for c in r[hit[0] + 1:] if ymd(c)] or [ymd(r[hit[0]])]
            if tail[0]:
                o["rel"] = tail[0]
            continue
        if "판매ㆍ공급계약구분" in a or "판매·공급계약구분" in a:
            o["type"] = v
        elif "체결계약명" in a:
            o["name"] = v
        elif re.search(r"판매[ㆍ·]공급계약(내용|해지내용)$", re.sub(r"^\d+\.", "", a)):
            o["name"] = o.get("name") or v
        elif "계약내역" in a or "해지내역" in a:
            if "계약금액총액" in b:
                o["amt"] = num(v)
            elif "확정계약금액" in b:
                o.setdefault("amt_fixed", num(v))
            elif "조건부계약금액" in b:
                o["cond"] = num(v)
            elif "조건부계약여부" in b:
                o["is_cond"] = "해당" in v and "미해당" not in v
            elif b.startswith("계약금액") or b.startswith("해지금액"):
                o.setdefault("amt", num(v))
            elif "최근매출액" in b:
                o["rev"] = num(v)
            elif "매출액대비" in b:
                o["pct"] = num(v)
        elif re.match(r"^\d*\.?계약상대", a):
            o["cp"] = v
        elif "회사와의관계" in a:
            o.setdefault("relation", v)
        elif "판매ㆍ공급지역" in a or "판매·공급지역" in a:
            o["region"] = v
        elif "계약기간" in a:
            if "시작" in b:
                o["start"] = ymd(v)
            elif "종료" in b:
                o["end"] = ymd(v)
        elif "계약(수주)일자" in a or "계약일자" in a:
            o["cdate"] = ymd(v)
        elif "해지일자" in a:
            o["cdate"] = ymd(v)
        elif "해지사유" in a:
            o["reason"] = v[:300]
        elif "유보기한" in b:
            o["defer"] = ymd(v)
        elif "기타투자판단" in a:
            if v and tight(v) != a:
                o["note"] = v[:600]
            else:
                pending_note = True
    if o.get("amt") is None and o.get("amt_fixed") is not None:
        o["amt"] = o["amt_fixed"]
    o.pop("amt_fixed", None)
    if o.get("amt") is None:
        if not o.get("name"):
            return None
        o["undisclosed"] = 1       # 계약금액을 공시 유보 (유보기한까지 비공개)
    if not o.get("rel"):
        m = re.search(r"정정관련\s*공시서류\s*제출일.*?(\d{4}-\d{2}-\d{2})", re.sub(r"<[^>]+>", " ", x), flags=re.S)
        if m:
            o["rel"] = m.group(1)
    # 계약 상대 비공개(유보) 표시
    return o



def parse_corr(x):
    """본문 표 없이 정정사항 표만 있는 기재정정: 정정 대상 공시일(관련공시 제출일)과 정정후 값(금액, 비율, 기간)만"""
    o = {}
    for tb in re.findall(r"<TABLE.*?</TABLE>", x, flags=re.S | re.I):
        g = grid(tb)
        on = False
        for r in g:
            if not r:
                continue
            a = tight(r[0])
            if "정정관련공시서류제출일" in a:
                o["rel"] = ymd(r[-1])
            if a.startswith("정정항목"):
                on = True
                continue
            if not on or len(r) < 3:
                continue
            after = clean(r[-1])
            first = re.match(r"^\s*([\d,]+(?:\.\d+)?)", after)
            nums = re.findall(r"[\d,]+(?:\.\d+)?", after)
            if "계약금액" in a and first and "조건부" not in a:
                o["amt"] = num(first.group(1))
            elif "매출액대비" in a and nums:
                o["pct"] = num(nums[-1])
            elif "종료일" in a:
                o["end"] = ymd(after) or o.get("end")
            elif "시작일" in a:
                o["start"] = ymd(after) or o.get("start")
            if "매출액대비" in a and "계약금액" in a and len(nums) >= 2:
                o["pct"] = num(nums[-1])
    if not o.get("rel") or not any(k in o for k in ("amt", "pct", "end", "start")):
        return None
    o["corr_only"] = 1
    return o

def fetch_docs(lst):
    """본문: DART document.xml이 한 건에 수 초씩 걸려 WORKERS개씩 동시에 받음 (최신 공시부터)"""
    from concurrent.futures import ThreadPoolExecutor
    docs = load(f"{C}/contracts_docs.json", {})
    for r in [r for r, v in docs.items() if v.get("fail") and v.get("fail2", 0) < PARSER]:
        del docs[r]          # 정정사항만 있는 기재정정을 새 파서로 한 번 더
    todo = sorted((r for r in lst["items"] if r not in docs), reverse=True)
    log(f"본문 미수집 {len(todo)}건")

    def one(rno):
        d, t, nm, corp = lst["items"][rno]
        x = doc_text(rno)
        if x is None:
            return rno, None
        kind = kind_of(nm)
        p = parse(x, kind) if x else None
        rec = {"d": d, "t": t, "nm": nm, "k": kind}
        if p:
            rec.update(p)
        else:
            rec["fail"] = 1
            rec["fail2"] = PARSER
        return rno, rec

    n = bad = 0
    with ThreadPoolExecutor(WORKERS) as ex:
        for i in range(0, len(todo), WORKERS * 10):
            if CALLS[0] >= BUDGET - RESERVE or (time.time() - T0) / 60 > MAX_MIN:
                break
            room = max(0, BUDGET - RESERVE - CALLS[0])
            batch = todo[i:i + min(WORKERS * 10, room)]
            miss = 0
            for rno, rec in ex.map(one, batch):
                if rec is None:
                    miss += 1
                    continue
                docs[rno] = rec
                n += 1
            save(f"{C}/contracts_docs.json", docs)
            if n and n % 400 < WORKERS * 10:
                log(f"본문 {n}건, 호출 {CALLS[0]}")
            if miss:
                bad += 1
                log(f"본문 {miss}건 응답 없음 ({bad}번째), 30초 쉬고 계속")
                if bad >= 3 or out_of_budget():
                    break
                time.sleep(30)
            else:
                bad = 0
    log(f"본문 이번 실행 {n}건, 전체 {len(docs)}건 (실패 {sum(1 for v in docs.values() if v.get('fail'))})")
    return docs


# ── 묶기와 번역 ────────────────────────────────────────────
def iso(d8):
    return f"{d8[:4]}-{d8[4:6]}-{d8[6:8]}"


def build(docs):
    by = {}
    signs = sorted(((r, v) for r, v in docs.items() if v.get("k") == "sign" and not v.get("fail")), key=lambda x: x[0])
    for rno, v in signs:
        corr = v["nm"].replace(" ", "").startswith("[")
        orig = v.get("rel") if corr and v.get("rel") else iso(v["d"])
        key = (v["t"], orig)
        lst = by.setdefault(key, [])
        # 기재정정: 원래 공시가 하나면 그것, 같은 날 여럿이면 계약명이 같은 것. 원래 공시가 목록에 없으면(2016년 전 등) 정정 공시만으로 새로 만듦
        tgt = None
        if corr and lst:
            same = [c for c in lst if tight(c["name_ko"]) == tight(v.get("name", ""))]
            tgt = lst[0] if len(lst) == 1 else (same[0] if same else None)
        if tgt is None and v.get("corr_only"):
            continue                 # 정정사항만 있는 정정은 원래 계약을 아직 못 읽었으면 다음에
        if tgt is None:
            tgt = {"t": v["t"], "d": orig, "rno": None if corr else rno, "amt0": None if corr else v.get("amt"), "name_ko": v.get("name", ""), "sub": int("자회사" in v["nm"]), "vol": int("자율공시" in v["nm"])}
            lst.append(tgt)
        for k in ("name", "cp", "type", "region", "relation", "amt", "cond", "rev", "pct", "start", "end", "cdate", "defer", "note"):
            if v.get(k) not in (None, "", "-"):
                tgt["name_ko" if k == "name" else k] = v[k]
        if corr:
            tgt["upd"] = iso(v["d"])
            tgt["rno_last"] = rno
        if tgt.get("amt0") is None and not corr:
            tgt["amt0"] = v.get("amt")
    for rno, v in docs.items():
        if v.get("k") != "cancel" or v.get("fail"):
            continue
        key = (v["t"], v.get("rel"))
        for c in by.get(key, []):
            c["cancel"] = {"d": iso(v["d"]), "amt": v.get("amt"), "rno": rno, "reason": v.get("reason")}
    out = {}
    for (t, _), lst in by.items():
        for c in lst:
            if not c.get("rno"):
                c["rno"] = c.get("rno_last")
            out.setdefault(t, []).append(c)
    for t in out:
        out[t].sort(key=lambda c: c["d"], reverse=True)
    return out


def translate(out):
    import trlib
    en = load(f"{C}/contracts_en.json", {})
    want = []
    for lst in out.values():
        for c in lst:
            for k in ("name_ko", "cp", "region", "type"):
                s = c.get(k)
                if s and re.search(r"[가-힣]", s) and s not in en and s not in want:
                    want.append(s)
    log(f"번역할 문구 {len(want)}개")
    for i in range(0, len(want), 200):
        part = want[i:i + 200]
        got = trlib.translate(part)
        for s, e in zip(part, got):
            if e:
                en[s] = e
        save(f"{C}/contracts_en.json", en)
        if not any(got):
            log("번역 경로가 막혀 중단 (다음 실행에서 이어서)")
            break
    for lst in out.values():
        for c in lst:
            for k in ("name_ko", "cp", "region", "type"):
                s = c.get(k)
                if s:
                    c[{"name_ko": "name", "cp": "cp_en", "region": "region_en", "type": "type_en"}[k]] = s if not re.search(r"[가-힣]", s) else en.get(s)
    return out


def main():
    if not KEY:
        sys.exit("DART_API_KEY 없음")
    # 순서: 새 공시 목록 → 본문(최신부터, 호출의 대부분) → 남은 호출로 과거 목록
    lst = update_list()
    docs = fetch_docs(lst)
    lst = update_list(older=True)
    out = build(docs)
    if "--no-translate" not in sys.argv:
        out = translate(out)
    save(f"{C}/contracts.json", {"updated": dt.datetime.now(KST).strftime("%Y-%m-%dT%H:%M+09:00"),
                                 "windows_done": len(lst["done"]), "windows_total": len(windows()), "by": out})
    log(f"계약 {sum(len(v) for v in out.values())}건, 종목 {len(out)}개, DART 호출 {CALLS[0]}")


if __name__ == "__main__":
    main()
