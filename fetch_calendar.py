#!/usr/bin/env python3
"""
fetch_calendar.py - Calendar 페이지(Finviz Calendar 구성)의 실적과 배당 자료

  Earnings : 영업(잠정)실적 공정공시에서 매출액, 영업이익, 순이익(당해 분기)과 전년 동기 대비 증감률
  Dividends: 현금ㆍ현물배당결정(1주당 배당금, 시가배당률, 배당기준일, 지급 예정일)과
             배당 기준일 결정 공시(금액 결정 전 기준일만 정한 경우)
자회사 주요경영사항으로 낸 공시(모회사가 자회사 대신 낸 것)는 뺌.

공시 목록: screener_cache/filings.json (최근 90일, fetch_extras.py) + DART list.json 최근 7일 (이 스크립트가 직접)
본문: DART document.xml, 접수번호별로 screener_cache/calendar_docs.json에 저장해 한 번만 읽음 (한 번 실행에 BUDGET건)
출력: docs/calendar.json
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
CACHE = "screener_cache/calendar_docs.json"
BUDGET = int(os.environ.get("CAL_BUDGET", "1500"))
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
CALLS = [0]


def log(*a):
    print(dt.datetime.now(KST).strftime("%H:%M:%S"), *a, flush=True)


def load(p, d):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return d


def dart(ep, **p):
    CALLS[0] += 1
    p["crtfc_key"] = KEY
    for i in range(3):
        try:
            r = S.get(f"{DART}/{ep}", params=p, timeout=40)
            return r.json() if ep.endswith(".json") else r
        except Exception:
            time.sleep(2 + 3 * i)
    return {} if ep.endswith(".json") else None


def tight(s):
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", s or ""))


def clean(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def num(t):
    s = tight(t).replace(",", "").replace("△", "-").replace("▲", "-")
    m = re.match(r"^\(?(-?\d+(?:\.\d+)?)\)?$", s)
    if not m:
        return None
    v = float(m.group(1))
    return -v if s.startswith("(") and v > 0 else v


def doc_text(rno):
    r = dart("document.xml", rcept_no=rno)
    if r is None or getattr(r, "content", b"")[:2] != b"PK":
        return None
    try:
        z = zipfile.ZipFile(io.BytesIO(r.content))
        raw = z.read(max(z.namelist(), key=lambda n: z.getinfo(n).file_size))
    except Exception:
        return None
    for enc in ("utf-8", "euc-kr", "cp949"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", "ignore")


def period_label(h):
    """('26.3Q ), (26년 3분기), (2026년 반기), (26년 연간) → Q3 2026, H1 2026, FY 2026"""
    s = tight(h)
    y = re.search(r"(20\d{2}|\d{2})(?:년|\.|')", s) or re.search(r"(20\d{2}|\d{2})", s)
    if not y:
        return None
    yy = y.group(1)
    yy = yy if len(yy) == 4 else "20" + yy
    if not 2015 <= int(yy) <= TODAY.year + 1:
        return None
    mo = re.search(r"(?:년|\.)(\d{1,2})월", s)
    if mo and 1 <= int(mo.group(1)) <= 12:
        return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][int(mo.group(1)) - 1] + " " + yy
    q = re.search(r"([1-4])(?:Q|분기)", s, re.I)
    if q:
        return f"Q{q.group(1)} {yy}"
    if "반기" in s:
        return f"H1 {yy}"
    if re.search(r"연간|누계|FY|결산|4분기", s):
        return f"FY {yy}"
    return yy


UNIT = {"천원": 1e3, "백만원": 1e6, "억원": 1e8, "원": 1}


def unit_of(txt):
    m = re.search(r"단위[:：]?(천원|백만원|억원|원)", tight(txt))
    return UNIT[m.group(1)] if m else None


def period_from_dates(x):
    """첫 표(실적기간)의 당기실적 시작일과 종료일로 기간 이름: 1개월 → Nov 2026, 3개월 → Q3 2026, 6개월 → H1 2026, 12개월 → FY 2026"""
    for tb in re.findall(r"<TABLE.*?</TABLE>", x, flags=re.S | re.I)[:3]:
        for r in grid(tb):
            if r and tight(r[0]) == "당기실적":
                ds = re.findall(r"(20\d{2})[-.](\d{2})[-.](\d{2})", " ".join(r[1:]))
                if len(ds) >= 2:
                    (y1, m1, _), (y2, m2, _) = ds[0], ds[-1]
                    span = (int(y2) - int(y1)) * 12 + int(m2) - int(m1) + 1
                    if span == 1:
                        return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][int(m2) - 1] + " " + y2
                    if span == 3 and int(m2) % 3 == 0:
                        return f"Q{int(m2) // 3} {y2}"
                    if span == 6:
                        return ("H1 " if int(m2) == 6 else "H2 ") + y2
                    if span == 12:
                        return "FY " + y2
    return None


def parse_earnings(x):
    """잠정실적 표: 당해실적 행의 당기, 전년동기, 전년동기 대비 증감률, 흑자적자전환 여부. 단위를 못 찾으면 버림"""
    for tb in re.findall(r"<TABLE.*?</TABLE>", x, flags=re.S | re.I):
        g = grid(tb)
        if not any(tight(c) == "당해실적" for r in g for c in r):
            continue
        hi = next((i for i, r in enumerate(g) if any(tight(c) == "당기실적" for c in r)), None)
        if hi is None:
            continue
        head, head2 = [tight(c) for c in g[hi]], [clean(c) for c in (g[hi + 1] if hi + 1 < len(g) else [])]
        pos = x.find(tb)
        mul = unit_of(tb) or unit_of(x[max(0, pos - 1500):pos])
        if not mul:
            return None
        c_cur = head.index("당기실적")
        c_yoy = next((i for i, h in enumerate(head) if h == "전년동기실적"), None)
        c_pct = next((i for i, h in enumerate(head) if h == "전년동기대비" and "증감" in tight(head2[i] if i < len(head2) else "")), None)
        c_turn = next((i for i, h in enumerate(head) if h == "전년동기대비" and "전환" in tight(head2[i] if i < len(head2) else "")), None)
        out = {"period": period_from_dates(x) or (period_label(head2[c_cur]) if c_cur < len(head2) else None), "unit": mul}
        want = [("rev", r"^(매출액|영업수익|수익\(매출액\)|매출)"), ("op", r"^영업이익"), ("ni", r"^당기순이익"), ("nic", r"^지배기업.*순이익")]
        for r in g[hi + 2:]:
            if len(r) <= c_cur or tight(r[1] if len(r) > 1 else "") != "당해실적":
                continue
            lab = tight(r[0])
            for k, pat in want:
                if k in out or not re.search(pat, lab):
                    continue
                cur = num(r[c_cur])
                if cur is None:
                    continue
                prev = num(r[c_yoy]) if c_yoy is not None and c_yoy < len(r) else None
                pct = num(r[c_pct]) if c_pct is not None and c_pct < len(r) else None
                turn = tight(r[c_turn]) if c_turn is not None and c_turn < len(r) else ""
                out[k] = [cur * mul, prev * mul if prev is not None else None, pct, {"흑자전환": "to profit", "적자전환": "to loss", "적자지속": "loss", "적자확대": "loss", "적자축소": "loss"}.get(turn)]
        if ("rev" in out or "op" in out) and out.get("period"):
            return out
    return None


def row_val(g, *keys, sub=None):
    for r in g:
        if len(r) < 3:
            continue
        a, b = tight(r[0]), tight(r[1])
        if all(k in a for k in keys) and (sub is None or sub in b):
            return clean(r[2])
    return None


def parse_dividend(x):
    for tb in re.findall(r"<TABLE.*?</TABLE>", x, flags=re.S | re.I):
        g = grid(tb)
        if not any("1주당배당금" in tight(r[0]) for r in g if r):
            continue
        kind = row_val(g, "배당구분") or ""
        dps = num(row_val(g, "1주당배당금", sub="보통") or "")
        yld = num(row_val(g, "시가배당률", sub="보통") or "")
        rec = re.sub(r"\D", "", row_val(g, "배당기준일") or "")
        pay = re.sub(r"\D", "", row_val(g, "지급예정일") or row_val(g, "배당금지급") or "")
        typ = row_val(g, "배당종류") or ""
        return {"kind": "Quarterly" if "분기" in kind else "Interim" if "중간" in kind else "Final" if "결산" in kind else "Special" if "특별" in kind else (kind or None),
                "dps": dps, "yld": yld, "rec": rec[:8] if len(rec) >= 8 else None, "pay": pay[:8] if len(pay) >= 8 else None, "cash": "현금" in typ or not typ}
    return None


def parse_record(x):
    for tb in re.findall(r"<TABLE.*?</TABLE>", x, flags=re.S | re.I):
        g = grid(tb)
        d = row_val(g, "기준일", sub="기준일") or row_val(g, "주주명부폐쇄", sub="기준일")
        if d:
            d = re.sub(r"\D", "", d)
            purpose = row_val(g, "목적") or ""
            return {"rec": d[:8] if len(d) >= 8 else None, "div": "배당" in purpose,
                    "kind": "Quarterly" if "분기" in purpose else "Interim" if "중간" in purpose else "Final" if "결산" in purpose else None}
    return None


def parse_ir(x):
    """기업설명회(IR) 개최: 행사일, 시작 시각, 방법, 실적 발표 여부"""
    for tb in re.findall(r"<TABLE.*?</TABLE>", x, flags=re.S | re.I):
        g = grid(tb)
        if not any("일시" in tight(r[0]) for r in g if r):
            continue
        day = tm = None
        for r in g:
            if r and "일시" in tight(r[0]):
                txt = " ".join(clean(c) for c in r[2:])
                d = re.search(r"(20\d{2})[-.](\d{2})[-.](\d{2})", txt)
                t = re.search(r"\b(\d{1,2})[:.](\d{2})\b", re.sub(r"(20\d{2})[-.](\d{2})[-.](\d{2})", "", txt))
                if d and not day:
                    day = f"{d.group(1)}-{d.group(2)}-{d.group(3)}"
                if t and not tm and int(t.group(1)) < 24:
                    tm = f"{int(t.group(1)):02d}:{t.group(2)}"
        if not day:
            continue
        val = lambda key: " ".join(clean(r[2]) for r in g if len(r) > 2 and key in tight(r[0]))
        method, purpose, body = val("실시방법"), val("실시목적"), val("주요내용")
        allt = tight(method + purpose + body)
        kind = ("call" if re.search(r"컨퍼런스콜|conferencecall|컨콜", allt, re.I) else "ndr" if re.search(r"NDR|Non-?Deal", method + purpose, re.I)
                else "conf" if re.search(r"컨퍼런스|Conference|IRDay|Corporate ?Day|포럼|Forum", method, re.I) else "meet")
        return {"day": day, "time": tm, "earn": 1 if re.search(r"실적|결산|분기", allt) else 0, "kind": kind,
                "online": 1 if re.search(r"온라인|웹캐스트|webcast|유튜브|Zoom", allt, re.I) else 0}
    return None


def recent_list(days=7):
    """DART 최근 days일 거래소 공시(I)와 주요사항(B) 중 실적, 배당 공시: (날짜, 접수번호, 이름, 종목코드)"""
    out = []
    for ty in ("I", "B"):
        for page in range(1, 400):
            j = dart("list.json", bgn_de=(TODAY - dt.timedelta(days=days)).strftime("%Y%m%d"), end_de=TODAY.strftime("%Y%m%d"), pblntf_ty=ty, page_no=page, page_count=100)
            L = j.get("list") or []
            for x in L:
                if x.get("stock_code") and kind_of(x["report_nm"]):
                    out.append((x["rcept_dt"], x["rcept_no"], x["report_nm"], x["stock_code"]))
            if page >= int(j.get("total_page") or 1):
                break
    return out


def kind_of(nm):
    t = tight(nm)
    if "자회사" in t:
        return None
    if "잠정)실적" in t or "잠정실적" in t:
        return "earn"
    if "현금ㆍ현물배당결정" in t or "현금·현물배당결정" in t or "현금배당결정" in t:
        return "div"
    if "배당을위한주주명부폐쇄" in t or ("기준일" in t and "배당" in t):
        return "rec"
    if "기업설명회" in t:
        return "ir"
    return None


def main():
    if not KEY:
        log("DART_API_KEY 없음"); return
    docs = load(CACHE, {})
    # 예전 규칙으로 잘못 읽은 실적(단위 없이 원으로 본 것, 이상한 연도)은 다시 읽음
    for k in [k for k, v in docs.items() if v.get("k") == "earn" and v.get("p") and (v["p"].get("unit") == 1 or not v["p"].get("period") or v["p"].get("period") in ("Q2 2042",) or len(v["p"].get("period") or "") == 4 or v.get("v") != 2)]:
        del docs[k]
    items = {}
    for t, lst in (load("screener_cache/filings.json", {}) or {}).items():
        for d, no, nm, en, who in lst:
            if kind_of(nm):
                items[no] = (d, no, nm, t)
    # 하루 한 번은 89일 전체 목록을 훑음 (공시가 많은 회사는 filings.json의 최근 60건에서 실적 공시가 밀려남)
    st = load("screener_cache/calendar_state.json", {})
    full = st.get("full") != TODAY.isoformat()
    for d, no, nm, t in recent_list(89 if full else 7):
        items[no] = (d, no, nm, t)
    if full:
        json.dump({"full": TODAY.isoformat()}, open("screener_cache/calendar_state.json", "w"))
        # 지난 스캔에서 찾은 공시도 계속 보관 (90일이 지나면 목록에서 빠짐)
    for no, v in docs.items():
        if no not in items and v.get("meta"):
            items[no] = tuple(v["meta"])
    log(f"실적, 배당 공시 {len(items)}건, 읽은 본문 {len(docs)}건, 목록 호출 {CALLS[0]}건")
    todo = sorted([v for k, v in items.items() if k not in docs], key=lambda v: v[0], reverse=True)
    for d, no, nm, t in todo:
        if CALLS[0] >= BUDGET:
            break
        x = doc_text(no)
        if x is None:
            docs[no] = {"bad": 1}
            continue
        k = kind_of(nm)
        p = parse_earnings(x) if k == "earn" else parse_dividend(x) if k == "div" else parse_ir(x) if k == "ir" else parse_record(x)
        docs[no] = {"k": k, "p": p, "v": 2, "meta": [d, no, nm, t]} if p else {"k": k, "bad": 1, "v": 2}
    os.makedirs("screener_cache", exist_ok=True)
    keep = set(items) | {k for k, v in docs.items() if v.get("k") and not v.get("bad")}
    json.dump({k: v for k, v in docs.items() if k in keep}, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    # 출력
    earn, div, rec, ir = [], [], [], []
    for no, (d, _, nm, t) in items.items():
        v = docs.get(no) or {}
        p = v.get("p")
        if not p:
            continue
        day = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
        if v["k"] == "earn":
            g = lambda k: p.get(k) or [None, None, None, None]
            ni = p.get("nic") or p.get("ni")
            earn.append([day, t, p.get("period"), "C" if "연결" in nm else "S"] + g("rev") + g("op") + (ni or [None, None, None, None]) + [no])
        elif v["k"] == "div" and p.get("cash"):
            iso = lambda s: f"{s[:4]}-{s[4:6]}-{s[6:8]}" if s else None
            div.append([day, t, p.get("kind"), p.get("dps"), p.get("yld"), iso(p.get("rec")), iso(p.get("pay")), no])
        elif v["k"] == "ir":
            ir.append([p["day"], t, p.get("time"), p.get("earn"), p.get("kind"), p.get("online"), day, no])
        elif v["k"] == "rec" and p.get("div") and p.get("rec"):
            rec.append([day, t, p.get("kind"), f"{p['rec'][:4]}-{p['rec'][4:6]}-{p['rec'][6:8]}", no])
    # 같은 회사, 같은 기간 실적이 연결과 별도로 둘 다 있으면 연결만
    seen, earn2 = set(), []
    for r in sorted(earn, key=lambda r: (r[0], r[3] != "C"), reverse=False):
        key = (r[1], r[2])
        if key in seen:
            continue
        seen.add(key); earn2.append(r)
    earn2.sort(key=lambda r: r[0], reverse=True)
    # 같은 회사, 같은 배당기준일의 배당 결정이 정정 공시로 두 번 있으면 마지막 공시만 (066360 지급일 11/27 → 11/30 정정 등)
    div.sort(key=lambda r: (r[0], r[7] or ""), reverse=True)
    seen_d, div2 = set(), []
    for r in div:
        key = (r[1], r[5]) if r[5] else (r[1], r[0], r[7])
        if key in seen_d:
            continue
        seen_d.add(key); div2.append(r)
    div = div2
    rec.sort(key=lambda r: r[0], reverse=True)
    out = {"updated": dt.datetime.now(KST).isoformat(timespec="minutes"),
           "earn_fields": ["date", "t", "period", "basis", "rev", "rev_prev", "rev_yoy", "rev_turn", "op", "op_prev", "op_yoy", "op_turn", "ni", "ni_prev", "ni_yoy", "ni_turn", "rcept"],
           "div_fields": ["date", "t", "kind", "dps", "yield", "record", "pay", "rcept"], "rec_fields": ["date", "t", "kind", "record", "rcept"],
           "ir_fields": ["event_date", "t", "time", "earnings", "kind", "online", "filed", "rcept"],
           "earnings": earn2, "dividends": div, "records": rec, "ir": sorted(ir, key=lambda r: (r[0], r[2] or ""))}
    json.dump(out, open("docs/calendar.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    log(f"실적 {len(earn2)}건, 배당 {len(div)}건, 기준일 {len(rec)}건, IR {len(ir)}건, 남은 본문 {max(0, len(todo) - (CALLS[0]))}건 이상, DART 호출 {CALLS[0]}건")


if __name__ == "__main__":
    main()
