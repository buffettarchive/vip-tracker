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
    # 기술적 지표는 여기서 계산하고 일봉은 저장하지 않음 (원자료 파일 크기)
    sys.path.insert(0, ".")
    from build_screener import technicals
    bench = (raw.get("069500") or {}).get("rows")
    for c, d in raw.items():
        rs = d.pop("rows", None) or []
        t = technicals(rs, bench) if rs else {}
        if rs:
            ym = dt.datetime.fromtimestamp(rs[-1][0], KST).strftime("%Y%m")
            prev = [r[4] for r in rs if dt.datetime.fromtimestamp(r[0], KST).strftime("%Y%m") < ym]
            t["pmtd"] = (rs[-1][4] / prev[-1] - 1) * 100 if prev else None
            t["n"] = len(rs)
        d["tech"] = {} if t.get("halted") else t
    ok_y = sum(1 for d in raw.values() if d.get("tech"))
    ok_a = sum(1 for d in raw.values() if d.get("listed"))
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


MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def tr(s, D):
    """사전으로 영문화. 숫자 단위(년, 월, 일, 호)는 규칙으로, 나머지는 긴 표현부터 바꿈. 한글이 남으면 None"""
    if not s:
        return None
    if s in D.get("exact", {}):
        return D["exact"][s]
    out = s.replace("·", "-")
    out = re.sub(r"(\d+)\s*월", lambda m: " " + MON[int(m.group(1)) - 1] + " " if 1 <= int(m.group(1)) <= 12 else m.group(0), out)
    out = re.sub(r"(\d+)\s*년", r"\1Y ", out)
    out = re.sub(r"(\d+)\s*일", r"\1D ", out)
    out = re.sub(r"(\d+)\s*호", r" No.\1 ", out)
    out = re.sub(r"(\d+)\s*개(?!월)", r"\1 ", out)
    out = re.sub(r"(\d+)\s*대(?=[가-힣])", r" Top \1 ", out)
    for k in sorted(D.get("words", {}), key=len, reverse=True):
        if k in out:
            out = out.replace(k, " " + D["words"][k] + " ")
    out = re.sub(r"\s+", " ", out).strip()
    out = re.sub(r"\(\s+", "(", out); out = re.sub(r"\s+\)", ")", out)
    return None if HANGUL.search(out) else out


def yclean(n):
    """Yahoo 영문명에서 운용사 머리말을 걷어냄 (사전으로 못 바꾼 이름의 대체용)"""
    if not n:
        return None
    n = re.sub(r"^.*?Management\s*-\s*", "", n)
    n = re.sub(r"^(Samsung|Mirae Asset|KB|Korea Investment|Hanwha|Shinhan|Kiwoom|NH-Amundi|Hana)\s+(?=[A-Z]{3,})", "", n)
    n = re.sub(r"\bEtf\b", "ETF", n)
    return n.strip() or None


SECT_EN = {"IT": "Technology", "INDUSTRIALS": "Industrials", "FINANCIALS": "Financial", "HEALTHCARE": "Healthcare", "CONSUMER_DISCRETIONARY": "Consumer Cyclical",
           "CONSUMER_STAPLES": "Consumer Defensive", "COMMUNICATION": "Communication Services", "UTILITIES": "Utilities", "REAL_ESTATE": "Real Estate",
           "MATERIALS": "Basic Materials", "ENERGY": "Energy"}
REGION_EN = {"KR": "South Korea", "US": "United States", "CN": "China", "JP": "Japan", "HK": "Hong Kong", "IN": "India", "VN": "Vietnam", "TW": "Taiwan", "MISC": "Global"}


def classify(ko, tab, lev, ctry):
    """Finviz Single Category처럼: 자산 - 세부 분류 (네이버 ETF 분류 탭과 이름으로 정함)"""
    has = lambda *ws: any(w in ko for w in ws)
    bondish = has("채", "금리", "CD", "KOFR", "머니마켓", "단기자금", "통안")
    if lev is not None and (lev < 0 or abs(lev) > 1):
        asset = "Bonds" if bondish else "Currency" if has("달러", "엔선물") else "Commodities" if has("원유", "골드", "금선물", "은선물") else "Equity"
        return asset, f"{asset} - Leveraged / Inverse"
    if tab == 5:
        sub = "Gold" if has("금", "골드") else "Silver" if has("은") else "Oil" if has("원유") else "Copper" if has("구리") else "Agriculture" if has("농산물") else "Broad"
        return "Commodities", f"Commodities & Metals - {sub}"
    if tab == 6:
        sub = ("Money Market" if has("CD", "KOFR", "머니마켓", "단기자금", "초단기", "금리") else "US Bonds" if has("미국") else
               "Government" if has("국고채", "국채", "국공채", "통안") else "Corporate and Financial" if has("회사채", "크레딧", "금융채", "은행채", "특수채", "전단채") else
               "Aggregate" if has("종합채권") else "Other")
        return "Bonds", f"Bonds - {sub}"
    if tab == 7:
        if has("CD", "KOFR", "머니마켓", "단기자금", "초단기", "금리"):
            return "Bonds", "Bonds - Money Market"
        if has("TDF", "TRF", "자산배분", "혼합"):
            return "Multi-Asset", "Target Date / Multi-Asset"
        if has("달러", "엔화", "엔선물"):
            return "Currency", "Currency"
        if has("커버드콜", "인컴", "프리미엄"):
            return "Equity", "Income - Covered Call"
        return "Other", "Other"
    if has("커버드콜"):
        return "Equity", "Income - Covered Call"
    if has("채권혼합", "미국채혼합", "국채혼합"):
        return "Multi-Asset", "Target Date / Multi-Asset"
    if tab == 4:
        reg = {"US": "US Equities", "CN": "China Equities", "JP": "Japan Equities"}.get(ctry, "Global Equities")
        return "Equity", f"{reg} - {'Broad Market & Size' if has('S&P500', 'S&P 500', '나스닥100', '나스닥 100', '토탈', '다우존스30', 'MSCI', '니케이', 'CSI300') else 'Sector / Theme'}"
    if tab == 1:
        return "Equity", "Korea Equities - Broad Market & Size"
    return "Equity", "Korea Equities - Sector / Theme"


def deepl_fill(R, D):
    """사전으로 못 바꾼 이름과 지수명만 DeepL로 한 번 번역해 사전(exact)에 저장 (DEEPL_API_KEY가 있을 때)"""
    key = os.environ.get("DEEPL_API_KEY", "")
    if not key:
        return
    todo = set()
    for d in R["etfs"].values():
        for s in (d["ko"], d.get("idx")):
            if s and not tr(s, D):
                todo.add(s)
    todo = sorted(todo)[:300]
    if not todo:
        return
    host = "https://api-free.deepl.com" if key.endswith(":fx") else "https://api.deepl.com"
    for i in range(0, len(todo), 50):
        chunk = todo[i:i + 50]
        try:
            r = S.post(host + "/v2/translate", headers={"Authorization": "DeepL-Auth-Key " + key},
                       data=[("text", t) for t in chunk] + [("source_lang", "KO"), ("target_lang", "EN-US")], timeout=30)
            if r.status_code != 200:
                log("DeepL", r.status_code); return
            for t, x in zip(chunk, r.json().get("translations", [])):
                if x.get("text") and not HANGUL.search(x["text"]):
                    D.setdefault("exact", {})[t] = x["text"].replace("·", "-")
        except Exception as e:
            log("DeepL 오류", e); return
    json.dump(D, open(EN, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    log(f"DeepL 사전 보강, 누적 {len(D.get('exact', {}))}개")


def build():
    R = json.load(open(RAW, encoding="utf-8"))
    D = json.load(open(EN, encoding="utf-8")) if os.path.exists(EN) else {}
    deepl_fill(R, D)
    try:
        fx = (json.load(open("docs/market.json", encoding="utf-8")).get("quotes", {}).get("USD/KRW") or {}).get("price")
    except Exception:
        fx = None
    fields = ["t", "name", "ko", "cat", "tag", "tagk", "tab", "asset", "region", "sect", "iss", "issk", "idx", "idxk", "ipo", "aum", "aum_usd", "fee", "te", "dev", "lev", "act", "tax",
              "dy", "nav", "price", "chg", "vol", "amt", "avgvol", "relvol",
              "f1m", "f3m", "fytd", "f1y", "f1w", "r1y", "r3y", "r5y", "r10y", "rytd",
              "pw", "pm", "pmtd", "pq", "ph", "pytd", "py", "p3y", "p5y", "p10y", "volw", "volm", "beta", "atrp", "sma20", "sma50", "sma200", "hi52", "lo52", "rsi", "open_chg", "gap",
              "hi20", "lo20", "hi50", "lo50", "s20_50", "s20_200", "s50_200", "x20", "x50", "x200", "x20_50", "x20_200", "x50_200", "cdl", "pat", "athp", "atlp"]
    rows, missing = [], set()
    for code, d in R["etfs"].items():
        x = d["list"]
        tech = d.get("tech") or {}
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
        name_en = tr(d["ko"], D)
        if not name_en:
            missing.add(("name", d["ko"]))
            name_en = yclean(d.get("yname"))
        idx_en = tr(d.get("idx"), D)
        if d.get("idx") and not idx_en:
            missing.add(("idx", d["idx"]))
        if th[1] in ("정방향", "종합주식") and x.get("etfTabCode") not in (1, 2, 4):
            th = [th[0], None]          # 채권, 금리형에 붙은 주식용 분류는 버림
        if th[1] == "정방향":
            th = [th[0], None]
        tag_en = (D.get("issuer", {}).get(th[1] or "") or tr(th[1], D)) if th[1] else None
        if th[1] and not tag_en:
            missing.add(("tag", th[1]))
        asset_t, cat_en = classify(d["ko"], x.get("etfTabCode"), lev, ctry[0] if ctry[1] else None)
        sect_en = SECT_EN.get(sect[0]) if sect[1] >= 50 else ("Diversified" if asset_t == "Equity" and sect[1] else None)
        iss_en = D.get("issuer", {}).get(d.get("iss") or "")
        if d.get("iss") and not iss_en:
            missing.add(("issuer", d["iss"]))
        lst = d.get("listed") or ""
        pmtd = tech.get("pmtd")
        o = {
            "t": code, "name": name_en, "ko": d["ko"], "cat": cat_en, "tag": tag_en, "tagk": th[1], "tab": TAB_EN.get(x.get("etfTabCode")),
            "asset": asset_t, "region": REGION_EN.get(ctry[0]) if ctry[1] else None, "sect": sect_en,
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
