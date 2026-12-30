"""fetch_insider_all.py - 임원, 주요주주 특정증권등 소유상황보고서의 모든 거래 (Finviz Insider 페이지용)

fetch_insider.py는 장내매수만 모으는 기존 파이프라인이고, 이 파일은 매수, 매도, 스톡옵션 행사, 증여 등
거래 유형 전부를 거래 단위로 모은다.

1) DART 공시목록(지분공시)에서 소유상황보고서 접수번호
2) 회사별 elestock으로 보고자 관계(직위, 주요주주 여부) 확인 (회사당 한 번)
3) 공시 본문의 세부변동내역 표에서 보고사유, 변동일, 주식 종류, 증감, 변동후, 단가
출력: docs/insider_all.json  {"updated", "rows": [[rcept_no, rcept_dt, ticker, corp, owner, rel, date, type, price, qty, total, kind]]}
      최근 DAYS일만 보관. 이미 본 접수번호는 screener_cache/insider_all_state.json에 기록해 다시 읽지 않음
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bizlib import grid, clean, tight  # noqa: E402

KEY = os.environ.get("DART_API_KEY", "")
DART = "https://opendart.fss.or.kr/api"
OUT = "docs/insider_all.json"
STATE = "screener_cache/insider_all_state.json"
DAYS = int(os.environ.get("INSIDER_DAYS", "90"))
SCAN = int(os.environ.get("INSIDER_SCAN", "4"))
BUDGET = int(os.environ.get("INSIDER_BUDGET", "900"))
REPORT = "임원ㆍ주요주주특정증권등소유상황보고서"
S = requests.Session()
S.headers["User-Agent"] = "koreanstocks-insider/1.0"
CALLS = [0]

# 보고사유 → Finviz식 거래 유형. 앞에서부터 처음 맞는 것
TYPES = [
    (r"주식매수선택권|스톡옵션", "Option Exercise"),
    (r"자사주상여금|성과급|주식보상|양도제한조건부", "Stock Award"),
    (r"장내매수|장외매수|시간외매수|장외취득|공개매수|시간외매매\(\+\)", "Buy"),
    (r"장내매도|장외매도|시간외매도|블록딜|처분|시간외매매\(-\)", "Sale"),
    (r"수증|증여", "Gift"),
    (r"상속", "Inheritance"),
    (r"전환권|전환사채|신주인수권|교환권|전환청구|CB|BW", "Conversion"),
    (r"유상증자|유상신주|제3자배정|신주배정|청약", "Rights Issue"),
    (r"무상증자|주식배당|무상신주", "Stock Dividend"),
    (r"신규상장|신규선임|신규보고|최초보고|임원선임|주요주주 ?신규|신규주요주주|임원퇴임|퇴임|특별관계", "Status Change"),
    (r"담보|대차|차입|상환|대여", "Pledge or Loan"),
    (r"합병|분할|교환|현물출자|감자|소각|주식병합|매수청구권", "Corporate Action"),
]


def log(*a):
    print(*a, flush=True)


def dart(ep, **p):
    CALLS[0] += 1
    p["crtfc_key"] = KEY
    for i in range(3):
        try:
            r = S.get(f"{DART}/{ep}", params=p, timeout=40)
            if ep.endswith(".json"):
                return r.json()
            return r
        except Exception:
            time.sleep(2 + 3 * i)
    return {} if ep.endswith(".json") else None


def num(t):
    s = (t or "").replace(",", "").replace(" ", "")
    s = s.replace("△", "-").replace("▲", "-")
    m = re.match(r"^\(?(-?\d+(?:\.\d+)?)\)?$", s)
    if not m:
        return None
    v = float(m.group(1))
    return -v if s.startswith("(") and v > 0 else v


def kind_of(text):
    t = tight(text)
    for pat, name in TYPES:
        if re.search(pat, t):
            return name
    return "Other"


def parse_doc(rno):
    """세부변동내역 행. 반환 (상태, [행]). 상태: ok, nodoc, err"""
    r = dart("document.xml", rcept_no=rno)
    if r is None or not getattr(r, "content", b"")[:2] == b"PK":
        return "nodoc", []
    try:
        z = zipfile.ZipFile(io.BytesIO(r.content))
        raw = z.read(max(z.namelist(), key=lambda n: z.getinfo(n).file_size))
        x = None
        for enc in ("utf-8", "euc-kr", "cp949"):
            try:
                x = raw.decode(enc)
                break
            except UnicodeDecodeError:
                pass
        x = x or raw.decode("utf-8", "ignore")
    except Exception:
        return "err", []
    rows = []
    for tb in re.findall(r"<TABLE.*?</TABLE>", x, flags=re.S | re.I):
        g = grid(tb)
        if len(g) < 2:
            continue
        head = " ".join(tight(c) for c in g[0] + (g[1] if len(g) > 1 else []))
        if "보고사유" not in head or "증감" not in head:
            continue
        # 머리글 행 수와 열 위치
        hrows = 2 if any("변동전" in tight(c) or "증감" in tight(c) for c in g[1]) and not any(num(c) is not None and re.search(r"\d{4}", c) for c in g[1]) else 1
        width = max(len(r) for r in g)
        cols = [" ".join(tight(g[i][c]) if c < len(g[i]) else "" for i in range(hrows)) for c in range(width)]
        def find(*keys):
            for c, h in enumerate(cols):
                if any(k in h for k in keys):
                    return c
            return None
        c_reason, c_date, c_kind = find("보고사유"), find("변동일"), find("종류")
        c_chg, c_after, c_price = find("증감"), find("변동후"), find("단가")
        if c_reason is None or c_chg is None:
            continue
        for r_ in g[hrows:]:
            r_ = r_ + [""] * (width - len(r_))
            reason = clean(r_[c_reason])
            if not reason or "합계" in tight(reason) or tight(reason) in ("계", "소계"):
                continue
            q = num(r_[c_chg])
            if q is None or q == 0:
                continue
            if "(-)" in reason and q > 0:      # 보고사유의 (+)/(-)가 방향을 정함
                q = -q
            d = re.sub(r"[^\d]", "", r_[c_date] if c_date is not None else "")
            rows.append({"reason": reason, "date": f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) >= 8 else "",
                         "kind": clean(r_[c_kind]) if c_kind is not None else "", "qty": q,
                         "after": num(r_[c_after]) if c_after is not None else None,
                         "price": abs(num(r_[c_price])) if c_price is not None and num(r_[c_price]) is not None else None})      # 단가는 부호 없음 (일부 공시가 -257,500처럼 적음)
        if rows:
            break
    return "ok", rows


def relation(corp, rno, cache):
    """elestock에서 보고자 직위와 주요주주 여부"""
    if corp not in cache:
        j = dart("elestock.json", corp_code=corp)
        cache[corp] = {x.get("rcept_no"): x for x in (j.get("list") or [])} if isinstance(j, dict) else {}
    x = cache[corp].get(rno) or {}
    ofc = (x.get("isu_exctv_ofcps") or "").strip()
    main = (x.get("isu_main_shrholdr") or "").strip()
    reg = (x.get("isu_exctv_rgist_at") or "").strip()
    rel = ofc if ofc and ofc != "-" else ""
    if main and main != "-":
        rel = (rel + ", " if rel else "") + main
    return rel or reg or "", x


def main():
    if not KEY:
        sys.exit("DART_API_KEY 없음")
    st = {}
    if os.path.exists(STATE):
        st = json.load(open(STATE, encoding="utf-8"))
    seen = set(st.get("seen", []))
    old = []
    if os.path.exists(OUT):
        old = (json.load(open(OUT, encoding="utf-8")) or {}).get("rows", [])
    first = not old
    today = dt.date.today()
    bgn = (today - dt.timedelta(days=(30 if first else SCAN))).strftime("%Y%m%d")
    todo = []
    for cls in ("Y", "K"):
        page = 1
        while True:
            j = dart("list.json", bgn_de=bgn, end_de=today.strftime("%Y%m%d"), pblntf_ty="D", corp_cls=cls, page_no=page, page_count=100)
            for x in (j.get("list") or []):
                if REPORT in x.get("report_nm", "") and x["rcept_no"] not in seen and x.get("stock_code"):
                    todo.append(x)
            if page >= int(j.get("total_page", 1) or 1):
                break
            page += 1
    todo.sort(key=lambda x: x["rcept_no"], reverse=True)
    log(f"새 소유상황보고서 {len(todo)}건 (기존 {len(old)}행)")
    rel_cache, new, waiting, bad = {}, [], 0, 0
    for x in todo:
        if CALLS[0] >= BUDGET:
            log("호출 한도 도달, 나머지는 다음 실행")
            break
        status, rows = parse_doc(x["rcept_no"])
        if status == "nodoc":
            waiting += 1
            continue
        if not rows:
            bad += 1
        rel, ex = relation(x["corp_code"], x["rcept_no"], rel_cache)
        owner = (ex.get("repror") or x.get("flr_nm") or "").strip()
        for r in rows:
            if r["kind"] and not re.search(r"보통주|주식|우선주", r["kind"]) and "종류" not in r["kind"]:
                continue        # 전환사채, 신주인수권 같은 증권 자체의 변동은 주식 거래가 아님
            typ = kind_of(r["reason"])
            new.append([x["rcept_no"], f"{x['rcept_dt'][:4]}-{x['rcept_dt'][4:6]}-{x['rcept_dt'][6:]}", x["stock_code"], x.get("corp_name", ""),
                        owner, rel, r["date"], typ, r["price"], r["qty"], r["after"], r["reason"]])
        seen.add(x["rcept_no"])
    if new == [] and bad > 20:
        raise SystemExit("변동 표를 하나도 읽지 못함, 파서 점검 필요 (상태 저장 안 함)")
    cut = (today - dt.timedelta(days=DAYS)).isoformat()
    keep = [r for r in old if r[1] >= cut]
    have = {r[0] for r in new}
    rows = sorted(new + [r for r in keep if r[0] not in have], key=lambda r: (r[0], r[6] or ""), reverse=True)
    os.makedirs("docs", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"updated": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="minutes"), "rows": rows}, f, ensure_ascii=False, separators=(",", ":"))
    # 홈 화면용: 최근 10일 거래만 (홈은 최신 6건과 7일 상위 거래만 씀)
    c10 = (today - dt.timedelta(days=10)).isoformat()
    with open("docs/insider_home.json", "w", encoding="utf-8") as f:
        json.dump({"updated": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="minutes"), "rows": [r for r in rows if r[1] >= c10]}, f, ensure_ascii=False, separators=(",", ":"))
    ys = (today - dt.timedelta(days=DAYS + 10)).strftime("%Y%m%d")
    st["seen"] = sorted(r for r in seen if r[:8] >= ys)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False)
    from collections import Counter
    log(f"거래 {len(new)}행 추가, 본문 대기 {waiting}건, 변동 표를 못 읽은 공시 {bad}건, 보관 {len(rows)}행, DART 호출 {CALLS[0]}건")
    log("유형별", Counter(r[7] for r in new).most_common())
    for r in new[:15]:
        log("  ", r)


if __name__ == "__main__":
    main()
