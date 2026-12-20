#!/usr/bin/env python3
"""
fetch_etf.py - 국내 상장 ETF 스크리너 자료 (docs/etf.json)

[자료]
  1. 네이버 ETF 목록 (finance.naver.com/api/sise/etfItemList.nhn): 전 종목 시세, NAV, 시가총액, 분류 탭
  2. 네이버 모바일 etfAnalysis: 상장일, 운용사, 기초지수, 순자산, 총보수, 추적오차, 괴리율, 레버리지 배수,
     기간 수익률, 기간 누적 순유입, 자산, 국가, 섹터 비중
  3. 네이버 모바일 integration: 배당수익률(TTM)
  4. Yahoo 일봉 1년: 기술적 지표 (주식 스크리너와 같은 계산, build_screener.technicals)

[출력] screener_cache/etf_raw.json (원자료), docs/etf.json (화면용)
영문 표기는 screener_cache/etf_en.json 사전으로 바꾸고, 사전에 없는 한글이 남으면 영문판에서는 비워 둡니다.
  python fetch_etf.py --build   원자료만으로 docs/etf.json 다시 만들기 (네트워크 없음)
"""
import json, os, re, sys, time, datetime as dt
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

KST = dt.timezone(dt.timedelta(hours=9))
RAW = "screener_cache/etf_raw.json"
EN = "screener_cache/etf_en.json"
OUT = "docs/etf.json"
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def log(*a):
    print(dt.datetime.now(KST).strftime("%H:%M:%S"), *a, flush=True)


def get(url, **kw):
    for i in range(3):
        try:
            r = S.get(url, timeout=20, **kw)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 404:
                return None
        except Exception:
            pass
        time.sleep(1.5 * (i + 1))
    return None


def won(s):
    """'2조 5,685억' 또는 '-986억' → 원"""
    if s is None:
        return None
    s = str(s).replace(",", "").replace(" ", "")
    if not s or s == "-":
        return None
    neg = s.startswith("-")
    s = s.lstrip("+-")
    v = 0.0
    m = re.search(r"([\d.]+)조", s)
    if m:
        v += float(m.group(1)) * 1e12
    m = re.search(r"([\d.]+)억", s)
    if m:
        v += float(m.group(1)) * 1e8
    m = re.search(r"([\d.]+)만", s)
    if m and "억" not in s and "조" not in s:
        v += float(m.group(1)) * 1e4
    if not re.search(r"[조억만]", s):
        try:
            v = float(s)
        except ValueError:
            return None
    return -v if neg else v


def yahoo(code):
    for i in range(4):
        try:
            r = S.get(f"https://query{1 + i % 2}.finance.yahoo.com/v8/finance/chart/{code}.KS",
                      params={"range": "1y", "interval": "1d", "includePrePost": "false"}, timeout=20)
            if r.status_code == 404:
                return None, None
            if r.status_code == 429:
                time.sleep(2 * (i + 1)); continue
            j = r.json()["chart"]["result"][0]
            q = j["indicators"]["quote"][0]
            rows = [(t, o, h, l, c, v) for t, o, h, l, c, v in zip(j["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"]) if c]
            m = j.get("meta") or {}
            return rows, (m.get("longName") or m.get("shortName"))
        except Exception:
            time.sleep(1.5 * (i + 1))
    return None, None


def one(x):
    code = x["itemcode"]
    a = get(f"https://m.stock.naver.com/api/stock/{code}/etfAnalysis") or {}
    g = get(f"https://m.stock.naver.com/api/stock/{code}/integration") or {}
    rows, yname = yahoo(code)
    perf = {p["periodTypeCode"]: p["value"] for p in (a.get("returnPerformanceList") or []) if p.get("value") is not None}
    navp = {p["periodTypeCode"]: p["value"] for p in (a.get("navPerformanceList") or []) if p.get("value") is not None}
    fl = a.get("cumulativeNetInflowList") or {}
    sign = -1 if a.get("etfChaseEarningRateSymbol") == "-" else 1
    dev = a.get("deviationRate")
    return code, {
        "ko": x["itemname"], "tab": x["etfTabCode"], "list": x,
        "yname": yname,
        "listed": a.get("listedDate"), "iss": a.get("issuerName"), "idx": a.get("etfBaseIndex"),
        "summary": a.get("etfSummary"),
        "aum": won(a.get("totalNav")), "mval": won(a.get("marketValue")),
        "fee": a.get("totalFee"), "te": a.get("chaseErrorRate"),
        "dev": (-dev if a.get("deviationSign") == "-" else dev) if dev is not None else None,
        "lev": sign * a["etfChaseEarningRate"] if a.get("etfChaseEarningRate") is not None else None,
        "tax": a.get("taxationTypeCode"),
        "theme": [(a.get("themeReturns") or {}).get("themeLargeCodeDesc"), (a.get("themeReturns") or {}).get("themeMiddleCodeDesc")],
        "perf": perf, "navperf": navp, "perf_asof": a.get("returnPerformanceReferenceDate"),
        "flows": {k.replace("cumulativeNetInflow", ""): won(v) for k, v in fl.items() if k.startswith("cumulativeNetInflow")},
        "flows_asof": fl.get("referenceDate"),
        "asset": {p["detailTypeCode"]: p["weight"] for p in (a.get("assetPortfolioList") or [])},
        "country": {p["detailTypeCode"]: p["weight"] for p in (a.get("countryPortfolioList") or [])},
        "sector": {p["detailTypeCode"]: p["weight"] for p in (a.get("sectorPortfolioList") or [])},
        "dy": (g.get("etfKeyIndicator") or {}).get("dividendYieldTtm"),
        "rows": rows,
    }


def fetch():
    j = get("https://finance.naver.com/api/sise/etfItemList.nhn", params={"etfType": "0", "targetColumn": "market_sum", "sortOrder": "desc"})
    L = (j or {}).get("result", {}).get("etfItemList") or []
    if len(L) < 500:
        log(f"ETF 목록 {len(L)}개, 너무 적어 중단"); sys.exit(1)
    log(f"ETF 목록 {len(L)}개")
    raw, t0 = {}, time.time()
    with ThreadPoolExecutor(6) as ex:
        futs = [ex.submit(one, x) for x in L]
        for f in as_completed(futs):
            try:
                c, d = f.result()
                raw[c] = d
            except Exception as e:
                log("오류", e)
            if len(raw) % 200 == 0:
                log(f"진행 {len(raw)}/{len(L)}, {time.time() - t0:.0f}초")
    ok_a = sum(1 for d in raw.values() if d.get("listed"))
    ok_y = sum(1 for d in raw.values() if d.get("rows"))
    log(f"분석 {ok_a}/{len(raw)}, 일봉 {ok_y}/{len(raw)}")
    if ok_a < len(L) * 0.7:
        log("분석 자료가 너무 적어 저장하지 않음"); sys.exit(1)
    os.makedirs("screener_cache", exist_ok=True)
    json.dump({"asof": dt.datetime.now(KST).isoformat(timespec="minutes"), "etfs": raw}, open(RAW, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


# ── 화면용 자료 ────────────────────────────────────────────────
TAB_EN = {1: "Korea Market Index", 2: "Korea Sector and Theme", 3: "Korea Leveraged and Inverse", 4: "Overseas Equity", 5: "Commodities", 6: "Bonds", 7: "Other"}
ASSET_EN = {"EQUITY": "Equity", "BOND": "Bonds", "DERIVATIVES": "Derivatives", "CASH": "Cash", "OTHERS": "Other", "COMMODITY": "Commodities", "REITS": "Real Estate"}
TAX_EN = {"1": "Tax exempt", "2": "Dividend income tax"}
HANGUL = re.compile(r"[가-힣]")


def tr(s, D):
    """사전으로 영문화. 긴 표현부터 바꾸고, 한글이 남으면 None"""
    if not s:
        return None
    if s in D.get("exact", {}):
        return D["exact"][s]
    out = s
    for k in sorted(D.get("words", {}), key=len, reverse=True):
        if k in out:
            out = out.replace(k, " " + D["words"][k] + " ")
    out = re.sub(r"\s+", " ", out).strip()
    out = re.sub(r"\(\s+", "(", out); out = re.sub(r"\s+\)", ")", out)
    return None if HANGUL.search(out) else out


def build():
    sys.path.insert(0, ".")
    from build_screener import technicals
    R = json.load(open(RAW, encoding="utf-8"))
    D = json.load(open(EN, encoding="utf-8")) if os.path.exists(EN) else {}
    try:
        fx = (json.load(open("docs/market.json", encoding="utf-8")).get("quotes", {}).get("USD/KRW") or {}).get("price")
    except Exception:
        fx = None
    bench = None
    k200 = R["etfs"].get("069500", {}).get("rows")
    if k200:
        bench = k200
    fields = ["t", "name", "ko", "cat", "catk", "tab", "asset", "region", "sect", "iss", "issk", "idx", "idxk", "ipo", "aum", "aum_usd", "fee", "te", "dev", "lev", "act", "tax",
              "dy", "nav", "price", "chg", "vol", "amt", "avgvol", "relvol",
              "f1m", "f3m", "fytd", "f1y", "f1w", "r1y", "r3y", "r5y", "r10y", "rytd",
              "pw", "pm", "pmtd", "pq", "ph", "pytd", "py", "p3y", "p5y", "p10y", "volw", "volm", "beta", "atrp", "sma20", "sma50", "sma200", "hi52", "lo52", "rsi", "open_chg", "gap",
              "hi20", "lo20", "hi50", "lo50", "s20_50", "s20_200", "s50_200", "x20", "x50", "x200", "x20_50", "x20_200", "x50_200", "cdl", "pat", "athp", "atlp"]
    rows, missing = [], set()
    for code, d in R["etfs"].items():
        x = d["list"]
        tech = technicals(d.get("rows") or [], bench) if d.get("rows") else {}
        if tech.get("halted"):
            tech = {}
        price = x.get("nowVal") or tech.get("price")
        pf = d.get("perf") or {}
        # 수익률: 네이버 기간 수익률 (3년 이상은 연환산). 기간 누적 수익률은 연환산 값에서 바로 계산
        cum = lambda r, n: ((1 + r / 100) ** n - 1) * 100 if r is not None else None
        aum = d.get("aum") or (x.get("marketSum") * 1e8 if x.get("marketSum") else None)
        fl = d.get("flows") or {}
        pct = lambda v: v / aum * 100 if (v is not None and aum) else None
        th = d.get("theme") or [None, None]
        asset = max((d.get("asset") or {}).items(), key=lambda kv: kv[1], default=(None, 0))
        ctry = max((d.get("country") or {}).items(), key=lambda kv: kv[1], default=(None, 0))
        sect = max((d.get("sector") or {}).items(), key=lambda kv: kv[1], default=(None, 0))
        lev = d.get("lev")
        name_en = tr(d["ko"], D) or None
        if not name_en:
            missing.add(("name", d["ko"]))
        idx_en = tr(d.get("idx"), D)
        if d.get("idx") and not idx_en:
            missing.add(("idx", d["idx"]))
        cat_en = D.get("cat", {}).get(th[1] or "") if th[1] else None
        if th[1] and not cat_en:
            missing.add(("cat", th[1]))
        iss_en = D.get("issuer", {}).get(d.get("iss") or "")
        if d.get("iss") and not iss_en:
            missing.add(("issuer", d["iss"]))
        lst = d.get("listed") or ""
        # 이번 달 수익률(MTD): 지난달 마지막 종가 대비
        pmtd = None
        rs = d.get("rows") or []
        if rs:
            ym = dt.datetime.fromtimestamp(rs[-1][0], KST).strftime("%Y%m")
            prev = [r[4] for r in rs if dt.datetime.fromtimestamp(r[0], KST).strftime("%Y%m") < ym]
            if prev:
                pmtd = (rs[-1][4] / prev[-1] - 1) * 100
        o = {
            "t": code, "name": name_en, "ko": d["ko"], "cat": cat_en, "catk": th[1], "tab": TAB_EN.get(x.get("etfTabCode")),
            "asset": ASSET_EN.get(asset[0]) if asset[1] else None, "region": ctry[0] if ctry[1] else None, "sect": sect[0] if sect[1] else None,
            "iss": iss_en, "issk": d.get("iss"), "idx": idx_en, "idxk": d.get("idx"),
            "ipo": f"{lst[:4]}-{lst[4:6]}-{lst[6:8]}" if len(lst) == 8 else None,
            "aum": aum, "aum_usd": aum / fx if (aum and fx) else None,
            "fee": d.get("fee"), "te": d.get("te"), "dev": d.get("dev"), "lev": lev,
            "act": 1 if "액티브" in d["ko"] else 0, "tax": TAX_EN.get(d.get("tax") or ""),
            "dy": d.get("dy"), "nav": x.get("nav"), "price": price, "chg": x.get("changeRate") if x.get("changeRate") is not None else tech.get("chg"),
            "vol": x.get("quant"), "amt": x.get("amonut") * 1e6 if x.get("amonut") is not None else None,
            "f1w": pct(fl.get("1w")), "f1m": pct(fl.get("1m")), "f3m": pct(fl.get("3m")), "fytd": pct(fl.get("Ytd")), "f1y": pct(fl.get("1y")),
            "r1y": pf.get("Y1"), "r3y": pf.get("Y3"), "r5y": pf.get("Y5"), "r10y": pf.get("Y10"), "rytd": pf.get("YTD"),
            "pmtd": pmtd, "p3y": cum(pf.get("Y3"), 3), "p5y": cum(pf.get("Y5"), 5), "p10y": cum(pf.get("Y10"), 10),
        }
        for k in ("pw", "pm", "pq", "ph", "pytd", "py", "volw", "volm", "beta", "atrp", "sma20", "sma50", "sma200", "hi52", "lo52", "rsi", "open_chg", "gap", "avgvol", "relvol",
                  "hi20", "lo20", "hi50", "lo50", "s20_50", "s20_200", "s50_200", "x20", "x50", "x200", "x20_50", "x20_200", "x50_200", "cdl", "pat"):
            o[k] = tech.get(k)
        # 1년 수익률은 네이버 값(분배금 포함 여부가 같은 기준)이 있으면 그것을 씀
        if pf.get("M1") is not None and o["pm"] is None:
            o["pm"] = pf.get("M1")
        if o["py"] is None:
            o["py"] = pf.get("Y1")
        if o["pytd"] is None:
            o["pytd"] = pf.get("YTD")
        o["athp"] = o["atlp"] = None
        rows.append([round(o[f], 4) if isinstance(o[f], float) else o[f] for f in fields])
    rows.sort(key=lambda r: -(r[fields.index("aum")] or 0))
    meta = {"fields": fields, "asof": R["asof"], "fx": fx, "n": len(rows)}
    json.dump({"meta": meta, "rows": rows}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    log(f"docs/etf.json {len(rows)}개, 사전에 없는 표기 {len(missing)}개")
    if missing:
        json.dump(sorted(missing), open("screener_cache/etf_missing.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    if "--build" not in sys.argv:
        fetch()
    build()
