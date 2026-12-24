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


def wise(code):
    """WiseReport ETF 화면(네이버 증권 기업정보 제공처)에 박혀 있는 자료: 영문명, ETF 유형, 상장주식수, 외국인 비율, 설정일, LP, CU당 구성종목"""
    t = ""
    for i in range(3):
        try:
            r = S.get(f"https://navercomp.wisereport.co.kr/v2/ETF/index.aspx?cmp_cd={code}", timeout=30)
            if r.status_code == 200:
                t = r.text
                break
        except Exception:
            time.sleep(2 * (i + 1))
    if not t:
        return None
    out, dec = {}, json.JSONDecoder()
    for m in re.finditer(r"var\s+(summary_data|status_data|product_summary_data|CU_data)\s*=\s*", t):
        try:
            out[m.group(1)] = dec.raw_decode(t[m.end():])[0]
        except Exception:
            pass
    sm, st, ps, cu = out.get("summary_data") or {}, out.get("status_data") or {}, out.get("product_summary_data") or {}, out.get("CU_data") or {}
    num = lambda v: float(str(v).replace(",", "")) if v not in (None, "", "-") else None
    g = cu.get("grid_data") or []
    return {"eng": sm.get("CMP_ENG"), "typ": sm.get("ETF_TYP_SVC_NM"), "url": sm.get("URL"), "shs": num(st.get("LIST_STK_CNT")), "frg": num(st.get("FRG_RT")),
            "first": ps.get("FIRST_SETTLE_DT"), "lp": len([x for x in (ps.get("LP_NM_KOR") or "").split(",") if x.strip()]) or None,
            "cu_dt": (g[0].get("TRD_DT") if g else None), "ncu": len(g),
            "cu": [[x.get("STK_NM_KOR"), x.get("AGMT_STK_CNT"), x.get("ETF_WEIGHT")] for x in g[:25]],
            # 국내 상장 종목 보유 비중 전체 (종목 페이지 Held by와 스크리너 Held By 필터용, 비중이 공시된 것만)
            "cuw": [[x.get("STK_NM_KOR"), x.get("ETF_WEIGHT")] for x in g[25:] if x.get("ETF_WEIGHT")]}


def one(x):
    code = x["itemcode"]
    a = get(f"https://m.stock.naver.com/api/stock/{code}/etfAnalysis") or {}
    g = get(f"https://m.stock.naver.com/api/stock/{code}/integration") or {}
    rows, yname = yahoo(code)
    w = wise(code)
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
        "rows": rows, "wise": w,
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


def deepl(texts, bucket, D):
    """DeepL 번역을 사전(D[bucket])에 저장 (DEEPL_API_KEY가 있을 때). 월 한도 90%를 넘으면 하지 않음"""
    key = os.environ.get("DEEPL_API_KEY", "")
    if not key or not texts:
        return 0
    host = "https://api-free.deepl.com" if key.endswith(":fx") else "https://api.deepl.com"
    hd = {"Authorization": "DeepL-Auth-Key " + key}
    try:
        u = S.get(host + "/v2/usage", headers=hd, timeout=15).json()
        if u.get("character_limit") and u.get("character_count", 0) + sum(map(len, texts)) > u["character_limit"] * 0.9:
            log("DeepL 월 한도 90% 도달, 건너뜀"); return 0
    except Exception:
        pass
    n = 0
    for i in range(0, len(texts), 50):
        chunk = texts[i:i + 50]
        try:
            r = S.post(host + "/v2/translate", headers=hd, data=[("text", t) for t in chunk] + [("source_lang", "KO"), ("target_lang", "EN-US")], timeout=60)
            if r.status_code != 200:
                log("DeepL", r.status_code); break
            for t, x in zip(chunk, r.json().get("translations", [])):
                if x.get("text") and (bucket == "summary" or not HANGUL.search(x["text"])):
                    D.setdefault(bucket, {})[t] = x["text"].replace("·", ", ").replace("\u201c", "").replace("\u201d", "").replace('"', "")
                    n += 1
        except Exception as e:
            log("DeepL 오류", e); break
    return n


def deepl_fill(R, D):
    """사전으로 못 바꾼 이름과 지수명, ETF 설명(순자산 큰 순서로 한 번에 150개), 구성종목 이름을 DeepL로 번역해 사전에 저장"""
    etfs = sorted(R["etfs"].values(), key=lambda d: -(d.get("aum") or 0))
    names = sorted({s for d in etfs for s in (d["ko"], d.get("idx")) if s and not tr(s, D)})[:300]
    summ = [d["summary"].strip() for d in etfs if d.get("summary") and d["summary"].strip() not in D.get("summary", {})][:150]
    hold = sorted({h[0] for d in etfs for h in ((d.get("wise") or {}).get("cu") or [])[:10] if h[0] and HANGUL.search(h[0]) and not re.search(r"\d", h[0]) and h[0] not in D.get("hold", {}) and not hold_rule(h[0], KO_EN)})[:400]
    n = deepl(names, "exact", D) + deepl(summ, "summary", D) + deepl(hold, "hold", D)
    if n:
        json.dump(D, open(EN, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        log(f"DeepL 사전 보강 {n}개")


KO_TICK = {}     # 한글 종목명 → 종목코드 (구성종목을 주식 페이지로 잇는 데 씀)
KO_EN = {}       # 한글 종목명 → 영문명
BROKER_EN = {"미래에셋증권": "Mirae Asset Securities", "키움증권": "Kiwoom Securities", "메리츠증권": "Meritz Securities", "하나금융투자": "Hana Securities", "하나증권": "Hana Securities",
             "한국투자증권": "Korea Investment & Securities", "NH투자증권": "NH Investment & Securities", "KB증권": "KB Securities", "삼성증권": "Samsung Securities",
             "유안타증권": "Yuanta Securities", "한화투자증권": "Hanwha Investment & Securities", "대신증권": "Daishin Securities", "현대차증권": "Hyundai Motor Securities",
             "신한투자증권": "Shinhan Securities", "신한금융투자": "Shinhan Securities", "교보증권": "Kyobo Securities", "IBK투자증권": "IBK Securities", "SK증권": "SK Securities",
             "DB금융투자": "DB Securities", "DB증권": "DB Securities", "BNK투자증권": "BNK Securities", "iM증권": "iM Securities", "하이투자증권": "iM Securities", "LS증권": "LS Securities"}
BANK_EN = {"농협은행": "NongHyup Bank", "국민은행": "Kookmin Bank", "신한은행": "Shinhan Bank", "우리은행": "Woori Bank", "하나은행": "Hana Bank", "기업은행": "IBK", "중소기업은행": "IBK",
           "한국산업은행": "Korea Development Bank", "산업은행": "Korea Development Bank", "수협은행": "Suhyup Bank", "부산은행": "Busan Bank", "대구은행": "iM Bank", "한국수출입은행": "Korea Eximbank"}
HOLD_FIXED = {"원화현금": "KRW Cash", "원화예금": "KRW Deposits", "현금": "Cash", "설정현금액": "Creation Cash", "미국달러": "US Dollar", "달러": "US Dollar", "예금": "Deposits"}


LETTER = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", ["에이", "비", "씨", "디", "이", "에프", "지", "에이치", "아이", "제이", "케이", "엘", "엠", "엔", "오", "피", "큐", "알", "에스", "티", "유", "브이", "더블유", "엑스", "와이", "지"]))
ALIAS = {"현대차": "현대자동차", "삼성화재": "삼성화재해상보험", "한국전력": "한국전력공사", "LG엔솔": "LG에너지솔루션"}
EN_TICK = {}     # 영문명(대문자, 기호 제거) → 종목코드


def tick_of(nm):
    """ETF 구성종목 이름 → 국내 상장 종목코드. 한글명, 별칭, 영문명, 로마자 약칭의 한글 읽기(SK→에스케이), 유일한 앞부분 일치 순"""
    if not nm:
        return None
    k = re.sub(r"\s+", "", nm)
    if k in KO_TICK:
        return KO_TICK[k]
    if ALIAS.get(k) in KO_TICK:
        return KO_TICK[ALIAS[k]]
    e = re.sub(r"[^A-Z0-9&]", "", nm.upper())
    if e and not HANGUL.search(nm) and e in EN_TICK:
        return EN_TICK[e]
    m = re.match(r"^([A-Z&]+)(.*)$", k)
    if m:
        kk = "".join(LETTER.get(c, "앤" if c == "&" else c) for c in m.group(1)) + m.group(2)
        if kk in KO_TICK:
            return KO_TICK[kk]
    if len(k) >= 3 and HANGUL.search(k):
        starts = [t for n, t in KO_TICK.items() if n.startswith(k)]
        if len(starts) == 1:
            return starts[0]
    return None


def hold_rule(nm, names):
    """ETF 구성종목 이름 영문화 (규칙). names: 한글 종목명(공백 제거) → 영문명. 못 바꾸면 None"""
    if not nm:
        return None
    k = re.sub(r"\s+", "", nm)
    if nm in HOLD_FIXED:
        return HOLD_FIXED[nm]
    if k in names:
        return names[k]
    if k.endswith("우") and k[:-1] in names:
        return names[k[:-1]] + " (Pref)"
    alias = {"현대차": "현대자동차", "삼성화재": "삼성화재해상보험", "한국전력": "한국전력공사", "LG엔솔": "LG에너지솔루션"}
    if k in alias and alias[k] in names:
        return names[alias[k]]
    starts = [v for kk, v in names.items() if kk.startswith(k) and len(k) >= 3]
    if len(starts) == 1:
        return starts[0]
    m = re.fullmatch(r"스왑\((.+)\)", k)
    if m:
        return "Swap (" + BROKER_EN.get(m.group(1), m.group(1)) + ")" if not HANGUL.search(BROKER_EN.get(m.group(1), "가")) else None
    m = re.fullmatch(r"(.+)\(CD\)", k)
    if m and m.group(1) in BANK_EN:
        return BANK_EN[m.group(1)] + " CD"
    ym = lambda y, mo: MON[int(mo) - 1] + " " + (y if len(y) == 4 else "20" + y)
    m = re.fullmatch(r"(미달러|달러|엔|유로|코스피200|코스닥150|코스피|10년국채|3년국채|국채)?선물(\d{2,4})년(\d{2})월물", k)
    if m:
        base = {"미달러": "USD", "달러": "USD", "엔": "JPY", "유로": "EUR", "코스피200": "KOSPI 200", "코스닥150": "KOSDAQ 150", "코스피": "KOSPI", "10년국채": "10Y KTB", "3년국채": "3Y KTB", "국채": "KTB"}.get(m.group(1) or "", "")
        return (base + " " if base else "") + "Futures " + ym(m.group(2), m.group(3))
    m = re.fullmatch(r"(.+?)(?:선물|F)(\d{4})(\d{2})?\(?\d*\)?", k)
    if m:
        under = names.get(m.group(1)) or ({"코스피200": "KOSPI 200", "코스닥150": "KOSDAQ 150"}.get(m.group(1)))
        if under:
            d = m.group(2) + (m.group(3) or "")
            return under + " Futures " + (ym(d[:4], d[4:6]) if len(d) == 6 else ym(d[:2], d[2:4]))
    m = re.fullmatch(r"(물가연동)?국고채권?(\d{5})-(\d{2})(\d{2})(\(.*\))?", k)
    if m:
        return ("Inflation-linked " if m.group(1) else "") + f"KTB {int(m.group(2)) / 1000:.3f}% " + ym(m.group(3), m.group(4))
    m = re.fullmatch(r"(?:통안|통화안정증권)(\d{5})-(\d{2})(\d{2})-\d+", k)
    if m:
        return f"MSB {int(m.group(1)) / 1000:.3f}% " + ym(m.group(2), m.group(3))
    m = re.fullmatch(r"금(99\.99)?_?1Kg", k, re.I)
    if m:
        return "Gold 99.99% 1kg"
    return None if HANGUL.search(nm) else nm


def build():
    try:
        scr = json.load(open("docs/screener.json", encoding="utf-8"))
        fl = scr["meta"]["fields"]
        for r in scr["rows"]:
            KO_TICK[re.sub(r"\s+", "", r[fl.index("ko")])] = r[fl.index("t")]
            KO_EN[re.sub(r"\s+", "", r[fl.index("ko")])] = r[fl.index("name")]
            EN_TICK[re.sub(r"[^A-Z0-9&]", "", (r[fl.index("name")] or "").upper())] = r[fl.index("t")]
    except Exception:
        pass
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
              "hi20", "lo20", "hi50", "lo50", "s20_50", "s20_200", "s50_200", "x20", "x50", "x200", "x20_50", "x20_200", "x50_200", "cdl", "pat", "athp", "atlp",
              "prev", "open", "high", "low", "h52", "l52", "atr", "shs", "frg", "nh", "typ", "lp", "eng"]
    rows, missing = [], set()
    for code, d in R["etfs"].items():
        x = d["list"]
        tech = d.get("tech") or {}
        price = x.get("nowVal") or tech.get("price")
        # 장 시작 전에는 네이버 목록의 등락률과 거래량이 0으로 나옴: 이때는 직전 거래일 값(일봉)을 씀
        if not x.get("quant") and tech.get("vol"):
            x = dict(x, changeRate=tech.get("chg"), quant=tech.get("vol"), amonut=None)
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
        w = d.get("wise") or {}
        o.update({"shs": w.get("shs"), "frg": w.get("frg"), "nh": w.get("ncu") or None, "lp": w.get("lp"),
                  "typ": tr(w.get("typ"), D) if w.get("typ") else None, "eng": w.get("eng") if w.get("eng") and not HANGUL.search(w["eng"]) else None})
        for k in ("prev", "open", "high", "low", "h52", "l52", "atr", "pw", "pm", "pq", "ph", "pytd", "py", "volw", "volm", "beta", "atrp", "sma20", "sma50", "sma200", "hi52", "lo52", "rsi", "open_chg", "gap", "avgvol", "relvol",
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
        # 현재가는 네이버, 고가, 저가, 52주 고저는 Yahoo 일봉이라 시차로 범위를 벗어나는 일이 있어 현재가를 포함하도록 맞춤 (0260F0 등 19건)
        if price:
            for hk, lk in (("high", "low"), ("h52", "l52")):
                if o.get(hk) is not None and price > o[hk]:
                    o[hk] = price
                if o.get(lk) is not None and price < o[lk]:
                    o[lk] = price
        # 괴리율이 30%를 넘으면 거래정지, 상장폐지 진행 같은 비정상 상태(ACE 러시아 +17,429%)라 표시하지 않음
        if o.get("dev") is not None and abs(o["dev"]) > 30:
            o["dev"] = None
        rows.append([round(o[f], 4) if isinstance(o[f], float) else o[f] for f in fields])
    rows.sort(key=lambda r: -(r[fields.index("aum")] or 0))
    # ETF별 국내 상장 종목 보유 비중: {ETF: [[종목코드, 비중%], ...]}
    hold = {}
    alias = {"현대차": "현대자동차", "삼성화재": "삼성화재해상보험", "한국전력": "한국전력공사"}
    for code, d in R["etfs"].items():
        w = d.get("wise") or {}
        pairs = [(h[0], h[2]) for h in (w.get("cu") or [])] + [tuple(h) for h in (w.get("cuw") or [])]
        out = {}
        for nm, wt in pairs:
            if not nm or not wt:
                continue
            t = tick_of(nm)
            if t and t not in out:
                out[t] = round(float(wt), 2)
        if out:
            hold[code] = sorted(out.items(), key=lambda kv: -kv[1])
    json.dump(hold, open("screener_cache/etf_hold.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    # 종목별로 뒤집기: {종목: [[ETF, 비중%], ...]} (최대 40개) + ETF 이름
    inv = {}
    for e, lst in hold.items():
        for t, wt in lst:
            inv.setdefault(t, []).append([e, wt])
    names = {r[0]: r[fields.index("name")] or r[fields.index("ko")] for r in rows}
    aum = {r[0]: r[fields.index("aum")] or 0 for r in rows}
    # 지수 구성 종목: 지수를 그대로 따르는 대표 ETF의 구성종목 (KODEX 200, KODEX 코스닥150, KODEX KRX300)
    idx = {lab: sorted(t for t, _ in hold.get(e, [])) for lab, e in (("KOSPI 200", "069500"), ("KOSDAQ 150", "229200"), ("KRX 300", "292190"))}
    json.dump({"idx": idx, "idx_src": {"KOSPI 200": "069500", "KOSDAQ 150": "229200", "KRX 300": "292190"},
               "etfs": {e: [names.get(e), round(aum.get(e, 0) / 1e9)] for e in hold},
               "by": {t: sorted(v, key=lambda x: -(x[1] * aum.get(x[0], 0)))[:40] for t, v in inv.items()}},   # 보유 금액(비중 x 순자산) 큰 순
              open("docs/heldby.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    meta = {"fields": fields, "asof": R["asof"], "fx": fx, "n": len(rows)}
    json.dump({"meta": meta, "rows": rows}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    log(f"docs/etf.json {len(rows)}개, 사전에 없는 표기 {len(missing)}개")
    if missing:
        json.dump(sorted(missing), open("screener_cache/etf_missing.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    if "--build" not in sys.argv:
        fetch()
    build()
