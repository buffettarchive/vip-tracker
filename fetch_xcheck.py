"""
fetch_xcheck.py - 재무 데이터 외부 교차 검증 (무료, 언어 모델 없이)

DART에서 계산한 값을 네이버페이 증권 재무 요약(FnGuide 기반, 억원 단위)과 대조함.
  연간: 최근 3개 사업연도 매출액, 영업이익, 당기순이익, 지배주주순이익
  분기: 최근 5개 분기 같은 항목 (12월 결산 회사만, 4분기는 연간 - 3분기 누적)
허용 오차: 1억원 이하 차이 또는 0.5% 이내 (네이버 값이 억원 반올림이므로)

비용을 줄이는 방식
  - 매일 전 종목을 보지 않음. 7일 넘게 검사하지 않은 종목과 최근 3일 안에 정기보고서를 낸 종목만 검사 (하루 수백 건)
  - 같은 요청에서 최근 뉴스 시각(뉴스 필터용)도 함께 받음
결과
  screener_cache/xcheck.json       종목별 {checked, n, bad: [[기간, 항목, DART, 네이버]]}
  screener_cache/news_latest.json  종목별 최근 뉴스 시각 (epoch)
"""
import os, re, json, time, datetime as dt
import requests

KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()
CACHE = "screener_cache"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
S = requests.Session(); S.headers.update(UA)
MAX = int(os.environ.get("XCHECK_MAX", "700"))
ITEMS = [("매출액", "rev"), ("영업이익", "op"), ("당기순이익", "ni"), ("지배주주순이익", "ni_own")]


def load(name, default):
    try:
        with open(f"{CACHE}/{name}", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save(name, data):
    with open(f"{CACHE}/{name}", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


def num(s):
    s = str(s or "").replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def naver(code, kind):
    try:
        j = S.get(f"https://m.stock.naver.com/api/stock/{code}/finance/{kind}", timeout=20).json()
    except Exception:
        return None
    fi = (j or {}).get("financeInfo") or {}
    keys = [t["key"] for t in fi.get("trTitleList") or [] if t.get("isConsensus") == "N"]
    out = {}
    for row in fi.get("rowList") or []:
        for title, k in ITEMS:
            if row.get("title") == title:
                for key in keys:
                    v = num(((row.get("columns") or {}).get(key) or {}).get("value"))
                    if v is not None:
                        out.setdefault(key, {})[k] = v
    return out


FIN3 = {}


def fin3_annual(c):
    """전체 재무제표를 아직 받지 못한 회사: 주요 계정(fnlttMultiAcnt) 캐시의 연간 값 (사이트가 지금 쓰는 값)"""
    out = {}
    for y in sorted(FIN3, reverse=True):
        d = FIN3[y].get(c) or {}
        m = d.get("CFS") or d.get("OFS")
        if not m or (m.get("_cur") and m["_cur"] != "KRW"):
            continue
        for off, f in ((0, "th"), (1, "fr"), (2, "bf")):
            for k3, k in (("sales", "rev"), ("op", "op"), ("ni", "ni")):
                v = (m.get(k3) or {}).get(f)
                if v is not None:
                    out.setdefault(f"{y - off}12", {}).setdefault(k, v)
    return out


def dart_values(c, stmt):
    """연간 {YYYY12: {...}}, 분기 {YYYYMM: {...}} (원)"""
    rep = lambda y, rc: (((stmt.get((y, rc)) or {}).get(c) or {}).get("a") or {})
    ann, q = {}, {}
    for (y, rc) in sorted((k for k in stmt if k[1] == "11011"), reverse=True):
        for k, v in rep(y, rc).items():
            for off in (0, 1, 2):
                if v[off] is not None:
                    ann.setdefault(f"{y - off}12", {}).setdefault(k, v[off])
    for y in sorted({y for (y, rc) in stmt}):
        r1, r2, r3, fa = rep(y, "11013"), rep(y, "11012"), rep(y, "11014"), rep(y, "11011")
        for mm, r in (("03", r1), ("06", r2), ("09", r3)):
            for k in ("rev", "op", "ni", "ni_own"):
                if r.get(k) and r[k][0] is not None:
                    q.setdefault(f"{y}{mm}", {})[k] = r[k][0]
        for k in ("rev", "op", "ni", "ni_own"):
            if fa.get(k) and fa[k][0] is not None and r3.get(k) and r3[k][3] is not None:
                q.setdefault(f"{y}12", {})[k] = fa[k][0] - r3[k][3]
    if not ann:
        ann = fin3_annual(c)
    return ann, q


def close(ours, theirs):
    a = ours / 1e8
    return abs(a - theirs) <= 1.0 or (theirs and abs(a - theirs) / abs(theirs) <= 0.005)


def main():
    corps = load("corps.json", {})
    info = load("company.json", {})
    stmt = {}
    for fn in os.listdir(CACHE):
        m = re.fullmatch(r"stmt_(\d{4})_(\d{5})\.json", fn)
        if m:
            stmt[(int(m.group(1)), m.group(2))] = load(fn, {})
    for fn in os.listdir(CACHE):
        m = re.fullmatch(r"fin3_(\d{4})_11011\.json", fn)
        if m:
            FIN3[int(m.group(1))] = load(fn, {})
    xc = load("xcheck.json", {})
    nw = load("news_latest.json", {})
    recent = set()
    for t, lst in (load("filings.json", {}) or {}).items():
        for d, no, nm, en, who in lst:
            if d >= (TODAY - dt.timedelta(days=3)).strftime("%Y%m%d") and re.search(r"(사업|반기|분기)보고서", nm):
                recent.add(t)
    old = (TODAY - dt.timedelta(days=7)).isoformat()
    todo = [(c, v["stock"]) for c, v in corps.items() if v.get("stock") and (v["stock"] in recent or (xc.get(v["stock"]) or {}).get("checked", "") < old)]
    todo.sort(key=lambda x: (x[1] not in recent, (xc.get(x[1]) or {}).get("checked", "")))
    todo = todo[:MAX]
    print(f"교차 검증 대상 {len(todo)}종목 (최근 정기보고서 {len(recent)}종목 포함)")
    bad_n = 0
    for i, (c, t) in enumerate(todo):
        ann, q = dart_values(c, stmt)
        dec = (info.get(c) or {}).get("acc") in ("12", None, "")
        rec = {"checked": TODAY.isoformat(), "n": 0, "bad": []}
        for kind, ours in (("annual", ann), ("quarter", q)):
            if kind == "quarter" and not dec:
                continue
            nv = naver(t, kind)
            time.sleep(0.15)
            if nv is None:
                rec["err"] = 1
                continue
            for key, vals in nv.items():
                for k, v in vals.items():
                    o = (ours.get(key) or {}).get(k)
                    if o is None:
                        continue
                    rec["n"] += 1
                    if not close(o, v):
                        rec["bad"].append([key, k, round(o / 1e8, 1), v])
        try:
            j = S.get(f"https://m.stock.naver.com/api/news/stock/{t}", params={"pageSize": 1, "page": 1}, timeout=15).json()
            it = (j[0].get("items") or [None])[0] if j else None
            if it and it.get("datetime"):
                d = dt.datetime.strptime(it["datetime"], "%Y%m%d%H%M").replace(tzinfo=KST)
                nw[t] = int(d.timestamp())
        except Exception:
            pass
        time.sleep(0.1)
        xc[t] = rec
        bad_n += bool(rec["bad"])
        if i % 100 == 99:
            save("xcheck.json", xc); save("news_latest.json", nw)
            print(f"  {i + 1}종목, 불일치 {bad_n}종목")
    save("xcheck.json", xc); save("news_latest.json", nw)
    tot = sum(v.get("n", 0) for v in xc.values())
    bad = sum(len(v.get("bad", [])) for v in xc.values())
    print(f"누적: {len(xc)}종목, 비교 {tot}건, 불일치 {bad}건 ({bad / tot * 100 if tot else 0:.2f}%)")


if __name__ == "__main__":
    main()
