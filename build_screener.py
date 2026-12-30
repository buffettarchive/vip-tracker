"""
build_screener.py - Korean Stocks 스크리너 데이터 (docs/screener.json)

finviz.com 스크리너를 그대로 옮긴 영문 스크리너용 데이터. 매일 장 마감 뒤 GitHub Actions가 실행.

데이터 출처 (모두 공시 또는 시세 원값, 추정치 없음)
  - 상장사 목록, 영문명      : DART 고유번호 목록 (corpCode.xml)
  - 시장, 업종(KSIC)          : DART 기업개황 (company.json)      한 달에 한 번 갱신
  - 재무                      : DART 다중회사 주요계정 (fnlttMultiAcnt), 연결 우선 없으면 별도
                                 연간 = 최근 사업보고서, 최근 = 가장 최근 분기, 반기보고서
  - 발행주식수, 자기주식       : DART 주식의 총수 현황 (stockTotqySttus)   최근 보고서 기준
  - 주당 현금배당금            : DART 배당에 관한 사항 (alotMatter)        최근 사업보고서 기준
  - 최대주주 등 지분율         : DART 최대주주 현황 (hyslrSttus)            최근 보고서 기준
  - 주가, 거래량               : Yahoo Finance 일봉 1년치 (chart API)
  - 내부자 매수, 운용사 지분, 자사주: 이 사이트가 모은 insider.json, data.json, archive.json, buyback.json

계산 기준 (화면에도 같은 설명을 둠)
  - 시가총액 = 종가 x 보통주 발행주식총수 (자기주식 포함, 한국거래소 방식)
  - P/E, P/S = 시가총액 / 최근 사업연도 당기순이익, 매출액 (지배주주 몫으로 나누지 않은 연결 당기순이익)
  - P/B = 시가총액 / 최근 분기말 자본총계
  - 최근 4분기 합산(TTM)은 4분기 단독 실적이 공시되지 않아 만들지 않음

DART 호출은 보고서 기간별로 캐시(screener_cache/)에 남겨, 새 보고서가 나온 회사만 다시 부른다.
"""

import stmtlib
import os, io, re, sys, json, time, math, zipfile, datetime as dt
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

DART_KEY = os.environ.get("DART_API_KEY", "")
DART = "https://opendart.fss.or.kr/api"
CACHE_DIR = "screener_cache"
OUT = "docs/screener.json"
KST = dt.timezone(dt.timedelta(hours=9))
EST = {}
TODAY = dt.datetime.now(KST).date()
# price 모드: DART는 부르지 않고 캐시된 재무, 배당, 지분만 써서 시세와 시세 연동 지표(시총, PER, PBR, 배당수익률, 기술지표)만 새로 계산
PRICE_ONLY = os.environ.get("SCREENER_MODE", "full") == "price"
DART_BUDGET = 0 if PRICE_ONLY else int(os.environ.get("DART_BUDGET", "9000"))   # 한 번 실행에 쓰는 DART 호출 상한 (하루 한도 2만 건을 다른 수집과 나눠 씀)
YF_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

T0 = time.time()
DART_MINUTES = float(os.environ.get("DART_MINUTES", "70"))    # DART 단계에 쓰는 최대 시간. 넘으면 캐시를 남기고 다음 실행에서 이어서
S = requests.Session()
S.headers.update({"User-Agent": YF_UA})
_calls = 0


def log(*a):
    print("[screener]", *a, flush=True)


def earn_date(lst):
    """Finviz Earnings 칸: 최근 실적 발표일(YYYYMMDD). 공시 목록은 최신순.
    회사 자신의 영업(잠정)실적 공정공시를 우선하고(자회사 실적, 기재정정과 첨부정정 공시 제외), 그 뒤에 나온 정기보고서(분기, 반기, 사업보고서 원본)가
    45일 넘게 더 최근이면 새 분기 실적은 정기보고서로 처음 공개된 것이므로 그 제출일."""
    prov = rep = None
    for d, no, nm, en, who in lst:
        s = nm.replace(" ", "")
        if s.startswith("[") and not s.startswith("[첨부추가]"):
            continue
        if prov is None and "잠정)실적" in s and "자회사" not in s:
            prov = d
        if rep is None and re.match(r"(분기|반기|사업)보고서\(\d{4}\.\d{2}\)$", s):
            rep = d
    if prov and rep:
        gap = (dt.date(int(rep[:4]), int(rep[4:6]), int(rep[6:8])) - dt.date(int(prov[:4]), int(prov[4:6]), int(prov[6:8]))).days
        return rep if gap > 45 else prov
    return prov or rep


def load(name, default):
    p = os.path.join(CACHE_DIR, name)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return default


def save(name, obj):
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(os.path.join(CACHE_DIR, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


def dart(endpoint, **params):
    """DART 호출. 정상이면 응답, 데이터 없음(013)이면 {}, 한도 초과나 통신 실패면 None (None은 캐시하지 않음)"""
    global _calls
    if _calls >= DART_BUDGET or (time.time() - T0) / 60 > DART_MINUTES:
        return None
    if _calls and _calls % 500 == 0:
        log(f"DART 호출 {_calls}건, {(time.time() - T0) / 60:.0f}분 경과")
    params["crtfc_key"] = DART_KEY
    for i in range(4):
        try:
            _calls += 1
            time.sleep(0.1)
            j = S.get(f"{DART}/{endpoint}", params=params, timeout=60).json()
            st = j.get("status")
            if st == "000":
                return j
            if st == "013":
                return {}
            if st == "020":
                log("DART 호출 한도 초과, 이번 실행에서 중단")
                globals()["_calls"] = DART_BUDGET
                return None
            log(f"DART {endpoint} status={st} {j.get('message')}")
            return None
        except Exception as e:
            if i == 3:
                log(f"DART {endpoint} 실패: {type(e).__name__}")
            time.sleep(3 * (i + 1))
    return None


def num(v):
    if v is None:
        return None
    s = str(v).replace(",", "").strip()
    if s in ("", "-"):
        return None
    neg = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    try:
        x = float(s)
    except ValueError:
        return None
    return -x if neg else x


# ── 보고서 기간 ────────────────────────────────────────────────
def periods():
    """(최근 사업연도, [최근 보고서 후보 (연도, 보고서코드, 이름)]) 새 것부터"""
    y = TODAY.year
    fy = y - 1 if TODAY >= dt.date(y, 4, 5) else y - 2
    cands = []
    if TODAY >= dt.date(y, 11, 20): cands.append((y, "11014", f"Q3 {y}"))
    if TODAY >= dt.date(y, 8, 20): cands.append((y, "11012", f"H1 {y}"))
    if TODAY >= dt.date(y, 5, 20): cands.append((y, "11013", f"Q1 {y}"))
    cands.append((fy, "11011", f"FY{fy}"))
    return fy, cands


# ── 업종: KSIC 대분류(2자리) → Finviz 섹터와 영문 업종명 ─────────────
KSIC = {
    "01": ("Consumer Defensive", "Agriculture"), "02": ("Basic Materials", "Forestry"), "03": ("Consumer Defensive", "Fishing"),
    "05": ("Energy", "Coal Mining"), "06": ("Energy", "Oil & Gas Extraction"), "07": ("Basic Materials", "Metal Ore Mining"),
    "08": ("Basic Materials", "Non-Metallic Mineral Mining"),
    "10": ("Consumer Defensive", "Food Products"), "11": ("Consumer Defensive", "Beverages"), "12": ("Consumer Defensive", "Tobacco"),
    "13": ("Consumer Cyclical", "Textiles"), "14": ("Consumer Cyclical", "Apparel"), "15": ("Consumer Cyclical", "Leather & Footwear"),
    "16": ("Basic Materials", "Wood Products"), "17": ("Basic Materials", "Pulp & Paper"), "18": ("Industrials", "Printing"),
    "19": ("Energy", "Oil Refining"), "20": ("Basic Materials", "Chemicals"), "21": ("Healthcare", "Pharmaceuticals"),
    "22": ("Basic Materials", "Rubber & Plastics"), "23": ("Basic Materials", "Building Materials"), "24": ("Basic Materials", "Steel & Metals"),
    "25": ("Industrials", "Metal Fabrication"), "26": ("Technology", "Electronic Components"), "27": ("Technology", "Scientific & Technical Instruments"),
    "28": ("Industrials", "Electrical Equipment"), "29": ("Industrials", "Industrial Machinery"), "30": ("Consumer Cyclical", "Auto Parts"),
    "31": ("Industrials", "Transport Equipment"), "32": ("Consumer Cyclical", "Furnishings"), "33": ("Consumer Cyclical", "Other Manufacturing"),
    "35": ("Utilities", "Utilities"), "36": ("Utilities", "Water Utilities"), "37": ("Industrials", "Waste Management"),
    "38": ("Industrials", "Waste Management"), "39": ("Industrials", "Waste Management"),
    "41": ("Industrials", "Engineering & Construction"), "42": ("Industrials", "Engineering & Construction"),
    "45": ("Consumer Cyclical", "Auto Dealerships"), "46": ("Industrials", "Wholesale Distribution"), "47": ("Consumer Cyclical", "Retail"),
    "49": ("Industrials", "Land Transport"), "50": ("Industrials", "Marine Shipping"), "51": ("Industrials", "Airlines"),
    "52": ("Industrials", "Logistics"), "55": ("Consumer Cyclical", "Lodging"), "56": ("Consumer Cyclical", "Restaurants"),
    "58": ("Communication Services", "Publishing"), "59": ("Communication Services", "Entertainment"),
    "60": ("Communication Services", "Broadcasting"), "61": ("Communication Services", "Telecom Services"),
    "62": ("Technology", "IT Services"), "63": ("Communication Services", "Internet Content & Information"),
    "64": ("Financial", "Financial Services"), "65": ("Financial", "Insurance"), "66": ("Financial", "Capital Markets"),
    "68": ("Real Estate", "Real Estate"), "70": ("Healthcare", "Research & Development"), "71": ("Industrials", "Consulting Services"),
    "72": ("Industrials", "Engineering Services"), "73": ("Industrials", "Specialty Business Services"),
    "74": ("Industrials", "Facility Services"), "75": ("Industrials", "Business Support Services"), "76": ("Industrials", "Rental & Leasing"),
    "85": ("Consumer Defensive", "Education"), "86": ("Healthcare", "Healthcare Services"), "87": ("Healthcare", "Social Services"),
    "90": ("Consumer Cyclical", "Arts & Entertainment"), "91": ("Consumer Cyclical", "Leisure & Gaming"),
    "94": ("Industrials", "Associations"), "95": ("Consumer Cyclical", "Repair Services"), "96": ("Consumer Cyclical", "Personal Services"),
}
# 3자리 이상으로 더 정확히 갈리는 업종
KSIC_FINE = [
    ("2611", ("Technology", "Semiconductors")), ("2612", ("Technology", "Semiconductors")), ("261", ("Technology", "Semiconductors")),
    ("263", ("Technology", "Computer Hardware")), ("264", ("Technology", "Communication Equipment")),
    ("265", ("Technology", "Consumer Electronics")), ("2042", ("Consumer Defensive", "Household & Personal Products")),
    ("271", ("Healthcare", "Medical Devices")), ("301", ("Consumer Cyclical", "Auto Manufacturers")),
    ("311", ("Industrials", "Shipbuilding")), ("313", ("Industrials", "Aerospace & Defense")), ("282", ("Industrials", "Batteries")),
    ("582", ("Technology", "Software")), ("64992", ("Industrials", "Conglomerates")), ("641", ("Financial", "Banks")),
    ("6420", ("Financial", "Financial Holding Companies")), ("701", ("Healthcare", "Biotechnology")),
]


def sector_of(code, name):
    if "기업인수목적" in (name or "") or "스팩" in (name or ""):
        return ("Financial", "Shell Companies (SPAC)")
    c = str(code or "")
    for pre, v in KSIC_FINE:
        if c.startswith(pre):
            return v
    return KSIC.get(c[:2], ("Industrials", "Other"))


# ── 업종: 네이버 증권 업종(WICS 기반 79개) → Finviz 11개 섹터와 영문 업종명. 네이버 분류가 없거나 기타면 KSIC로 ──
UPJONG = {
    "반도체와반도체장비": ("Technology", "Semiconductors & Equipment"), "디스플레이장비및부품": ("Technology", "Display Equipment & Components"),
    "디스플레이패널": ("Technology", "Display Panels"), "전자장비와기기": ("Technology", "Electronic Equipment & Instruments"),
    "핸드셋": ("Technology", "Handsets & Components"), "통신장비": ("Technology", "Communication Equipment"),
    "컴퓨터와주변기기": ("Technology", "Computer Hardware"), "전자제품": ("Technology", "Consumer Electronics"),
    "사무용전자제품": ("Technology", "Office Electronics"), "소프트웨어": ("Technology", "Software"), "IT서비스": ("Technology", "IT Services"),
    "양방향미디어와서비스": ("Communication Services", "Interactive Media & Services"), "게임엔터테인먼트": ("Communication Services", "Games"),
    "방송과엔터테인먼트": ("Communication Services", "Broadcasting & Entertainment"), "광고": ("Communication Services", "Advertising"),
    "출판": ("Communication Services", "Publishing"), "다각화된통신서비스": ("Communication Services", "Diversified Telecom Services"),
    "무선통신서비스": ("Communication Services", "Wireless Telecom Services"),
    "제약": ("Healthcare", "Pharmaceuticals"), "생물공학": ("Healthcare", "Biotechnology"),
    "건강관리장비와용품": ("Healthcare", "Medical Equipment & Supplies"), "건강관리업체및서비스": ("Healthcare", "Health Care Providers & Services"),
    "건강관리기술": ("Healthcare", "Health Care Technology"), "생명과학도구및서비스": ("Healthcare", "Life Sciences Tools & Services"),
    "화학": ("Basic Materials", "Chemicals"), "철강": ("Basic Materials", "Steel"), "비철금속": ("Basic Materials", "Non-Ferrous Metals"),
    "종이와목재": ("Basic Materials", "Paper & Forest Products"), "포장재": ("Basic Materials", "Packaging & Containers"),
    "건축자재": ("Basic Materials", "Construction Materials"),
    "건설": ("Industrials", "Construction & Engineering"), "건축제품": ("Industrials", "Building Products"), "기계": ("Industrials", "Machinery"),
    "조선": ("Industrials", "Shipbuilding"), "우주항공과국방": ("Industrials", "Aerospace & Defense"), "전기장비": ("Industrials", "Electrical Equipment"),
    "전기제품": ("Industrials", "Electrical Products & Batteries"), "복합기업": ("Industrials", "Conglomerates"),
    "무역회사와판매업체": ("Industrials", "Trading Companies & Distributors"), "상업서비스와공급품": ("Industrials", "Commercial Services & Supplies"),
    "문구류": ("Industrials", "Office Supplies"), "항공화물운송과물류": ("Industrials", "Air Freight & Logistics"), "항공사": ("Industrials", "Airlines"),
    "해운사": ("Industrials", "Marine Shipping"), "도로와철도운송": ("Industrials", "Road & Rail"), "운송인프라": ("Industrials", "Transportation Infrastructure"),
    "자동차": ("Consumer Cyclical", "Auto Manufacturers"), "자동차부품": ("Consumer Cyclical", "Auto Parts"),
    "섬유,의류,신발,호화품": ("Consumer Cyclical", "Textiles, Apparel & Luxury Goods"), "가구": ("Consumer Cyclical", "Furnishings"),
    "가정용기기와용품": ("Consumer Cyclical", "Household Appliances"), "레저용장비와제품": ("Consumer Cyclical", "Leisure Products"),
    "호텔,레스토랑,레저": ("Consumer Cyclical", "Hotels, Restaurants & Leisure"), "다각화된소비자서비스": ("Consumer Cyclical", "Diversified Consumer Services"),
    "백화점과일반상점": ("Consumer Cyclical", "Department Stores"), "전문소매": ("Consumer Cyclical", "Specialty Retail"),
    "인터넷과카탈로그소매": ("Consumer Cyclical", "Internet Retail"), "판매업체": ("Consumer Cyclical", "Distributors"),
    "식품": ("Consumer Defensive", "Packaged Foods"), "음료": ("Consumer Defensive", "Beverages"), "담배": ("Consumer Defensive", "Tobacco"),
    "화장품": ("Consumer Defensive", "Personal Products"), "가정용품": ("Consumer Defensive", "Household Products"),
    "식품과기본식료품소매": ("Consumer Defensive", "Food & Staples Retailing"), "교육서비스": ("Consumer Defensive", "Education Services"),
    "은행": ("Financial", "Banks"), "증권": ("Financial", "Capital Markets"), "생명보험": ("Financial", "Life Insurance"),
    "손해보험": ("Financial", "Property & Casualty Insurance"), "카드": ("Financial", "Credit Services"), "기타금융": ("Financial", "Diversified Financials"),
    "창업투자": ("Financial", "Venture Capital"), "부동산": ("Real Estate", "Real Estate"),
    "석유와가스": ("Energy", "Oil & Gas"), "에너지장비및서비스": ("Energy", "Energy Equipment & Services"),
    "전기유틸리티": ("Utilities", "Electric Utilities"), "가스유틸리티": ("Utilities", "Gas Utilities"), "복합유틸리티": ("Utilities", "Multi-Utilities"),
}
UPJ = {}


def classify(ticker, ksic, name):
    """(섹터, 업종 영문, 업종 한글). 네이버 업종이 우선"""
    if "기업인수목적" in (name or "") or "스팩" in (name or ""):
        return ("Financial", "Shell Companies (SPAC)", "스팩")
    ko = (UPJ.get("names") or {}).get(str((UPJ.get("map") or {}).get(ticker, "")))
    if ko in UPJONG:
        return UPJONG[ko] + (ko,)
    sec, ind = sector_of(ksic, name)
    return sec, ind, None


# ── 1. 상장사 목록 ─────────────────────────────────────────────
def corp_list():
    """상장 종목코드가 있는 회사. DART에 닿지 않으면 지난번 목록을 씀"""
    if PRICE_ONLY:
        cached = load("corps.json", {})
        if cached:
            return cached
    r = None
    for i in range(3):
        try:
            r = S.get(f"{DART}/corpCode.xml", params={"crtfc_key": DART_KEY}, timeout=60)
            break
        except Exception as e:
            log(f"고유번호 목록 실패 {i + 1}/3: {type(e).__name__}")
            time.sleep(10)
    if r is None:
        cached = load("corps.json", {})
        if not cached:
            sys.exit("DART 고유번호 목록을 받지 못했고 캐시도 없음")
        log(f"지난번 고유번호 목록 사용 {len(cached)}곳")
        return cached
    z = zipfile.ZipFile(io.BytesIO(r.content))
    root = ET.fromstring(z.read(z.namelist()[0]))
    out = {}
    for el in root.iter("list"):
        sc = (el.findtext("stock_code") or "").strip()
        if sc:
            out[(el.findtext("corp_code") or "").strip()] = {
                "stock": sc, "ko": (el.findtext("corp_name") or "").strip(), "en": (el.findtext("corp_eng_name") or "").strip()}
    log(f"상장 종목코드가 있는 회사 {len(out)}곳")
    save("corps.json", out)
    return out


def company_info(corps):
    """시장 구분과 업종. 30일마다 갱신"""
    info = load("company.json", {})
    stale = (TODAY - dt.timedelta(days=30)).isoformat()
    # ceo 항목이 없는 옛 캐시도 한 번 다시 받음 (종목 페이지 기업 정보: 대표이사, 설립일, 홈페이지)
    todo = [c for c in corps if c not in info or not info[c].get("cls") or info[c].get("at", "") < stale or "ceo" not in info[c]]
    if PRICE_ONLY:
        return info
    log(f"기업개황 조회 {len(todo)}곳")
    def one(c):
        j = dart("company.json", corp_code=c)
        if not j or not j.get("corp_cls"):
            return c, None
        return c, {"cls": j.get("corp_cls", ""), "ind": j.get("induty_code", ""), "en": (j.get("corp_name_eng") or "").strip(),
                   "acc": j.get("acc_mt", ""), "ceo": (j.get("ceo_nm") or "").strip(), "est": j.get("est_dt", ""),
                   "hm": (j.get("hm_url") or "").strip(), "at": TODAY.isoformat()}
    with ThreadPoolExecutor(2) as ex:
        for i, (c, v) in enumerate(ex.map(one, todo)):
            if v:
                info[c] = v
            if i % 300 == 299:
                save("company.json", info)
    save("company.json", info)
    return info


# ── 2. 재무 (다중회사 주요계정, 100곳씩) ─────────────────────────
ACC = {"sales": ("매출액", "수익(매출액)", "영업수익"), "op": ("영업이익",), "pbt": ("법인세차감전",), "ni": ("당기순이익",),
       "assets": ("자산총계",), "liab": ("부채총계",), "equity": ("자본총계",), "ca": ("유동자산",), "cl": ("유동부채",)}


def parse_multi(rows):
    """회사별로 {연결/별도: {항목: {th, fr, bf, th_add, fr_add}}}"""
    out = {}
    for r in rows:
        c, fs = r.get("corp_code"), r.get("fs_div")
        out.setdefault(c, {}).setdefault(fs, {}).setdefault("_cur", (r.get("currency") or "KRW").strip() or "KRW")
        nm = (r.get("account_nm") or "").replace(" ", "")
        for key, names in ACC.items():
            if any(nm.startswith(n.replace(" ", "")) for n in names):
                d = out.setdefault(c, {}).setdefault(fs, {})
                if key not in d:
                    d[key] = {"th": num(r.get("thstrm_amount")), "fr": num(r.get("frmtrm_amount")), "bf": num(r.get("bfefrmtrm_amount")),
                              "th_add": num(r.get("thstrm_add_amount")), "fr_add": num(r.get("frmtrm_add_amount"))}
                break
    return out


def financials(codes, year, rcode):
    """보고서 하나(연도, 보고서코드)의 주요계정. 이미 받은 회사는 캐시"""
    name = f"fin3_{year}_{rcode}.json"     # fin3: 통화 단위를 함께 저장 (달러로 보고하는 상장사를 걸러내기 위해)
    cache = load(name, {})
    todo = [] if PRICE_ONLY else [c for c in codes if c not in cache]
    for i in range(0, len(todo), 20):
        chunk = todo[i:i + 20]
        j = dart("fnlttMultiAcnt.json", corp_code=",".join(chunk), bsns_year=str(year), reprt_code=rcode)
        if j is None:
            if _calls >= DART_BUDGET or (time.time() - T0) / 60 > DART_MINUTES:
                break
            continue
        got = parse_multi(j.get("list", []) or [])
        for c in chunk:
            cache[c] = got.get(c, {})     # 빈 dict = 아직 제출 전, 다음 실행에서 다시 보지 않도록 날짜를 남김
            if not got.get(c):
                cache[c] = {"_empty": TODAY.isoformat()}
    if PRICE_ONLY:
        return cache
    # 제출 전이라 비어 있던 회사는 3일 지나면 다시 조회
    for c, v in list(cache.items()):
        if v.get("_empty") and v["_empty"] < (TODAY - dt.timedelta(days=3)).isoformat():
            del cache[c]
    save(name, cache)
    return cache


def pick_fs(d):
    """연결 우선, 없으면 별도. 원화가 아닌 통화(미국 달러 등)로 보고한 재무는 쓰지 않음"""
    if not d or d.get("_empty"):
        return None, None
    for fs in ("CFS", "OFS"):
        v = d.get(fs)
        if v and len(v) > 1:
            if v.get("_cur", "KRW") != "KRW":
                return None, None
            return v, fs
    return None, None


# ── 3. 회사별 조회 (발행주식수, 배당, 최대주주) ─────────────────────
def per_company(endpoint, name, codes, year, rcode, parse):
    fname = f"{name}_{year}_{rcode}.json"
    cache = load(fname, {})
    todo = [] if PRICE_ONLY else [c for c in codes if c not in cache]
    if todo:
        log(f"{endpoint} {year} {rcode}: 조회 {len(todo)}곳")
    def one(c):
        j = dart(endpoint, corp_code=c, bsns_year=str(year), reprt_code=rcode)
        if j is None:
            return c, None
        return c, parse(j.get("list", []) or [])
    with ThreadPoolExecutor(2) as ex:
        for i, (c, v) in enumerate(ex.map(one, todo)):
            if v is not None:
                cache[c] = v
            if i % 300 == 299:
                save(fname, cache)
    save(fname, cache)
    return cache


def parse_shares(rows):
    """주식의 총수: 보통주 행. 구분 이름이 보통주식, 보통주(미래에셋증권), 의결권 있는 주식 등으로 다르게 적힌 회사가 있어
    (KCC, 두산, 미래에셋증권 등 약 200곳, DART 응답으로 확인) 공백과 줄바꿈을 빼고 찾음. 없으면 합계 행"""
    for want in ("보통", "의결권있는", "합계"):          # KCC처럼 보통주 대신 의결권 있는 주식으로 적는 회사도 있음 (합계는 우선주 포함)
        for r in rows:
            if want in re.sub(r"\s+", "", r.get("se") or "") and num(r.get("istc_totqy")):
                return {"issued": num(r.get("istc_totqy")), "treasury": num(r.get("tesstk_co")), "float": num(r.get("distb_stock_co"))}
    return {}


def parse_div(rows):
    for r in rows:
        se = (r.get("se") or "").replace(" ", "")
        if se.startswith("주당현금배당금") and (r.get("stock_knd") or "").strip() in ("보통주", ""):
            return {"dps": num(r.get("thstrm")), "dps_prev": num(r.get("frmtrm"))}
    return {"dps": None}


def parse_holder(rows):
    # 주식 종류가 보통주로 적히지 않고 의결권 있는 주식 등으로 적힌 회사도 있음
    common = lambda r: any(k in (r.get("stock_knd") or "") for k in ("보통", "의결권")) or not (r.get("stock_knd") or "").strip()
    tot = None
    for r in rows:
        if (r.get("nm") or "").strip() in ("계", "합계") and common(r):
            tot = num(r.get("trmend_posesn_stock_qota_rt"))
    people = [r for r in rows if common(r) and (r.get("nm") or "").strip() not in ("계", "합계", "")]
    if tot is None:
        s = [num(r.get("trmend_posesn_stock_qota_rt")) for r in people]
        s = [x for x in s if x is not None]
        tot = round(sum(s), 2) if s else None
    # 최대주주 본인 (특수관계인 합계 지분은 pct). 관계를 최대주주로 적은 회사도 있고, 없으면 지분이 가장 큰 주주
    me = [r for r in people if any(k in (r.get("relate") or "") for k in ("본인", "최대주주"))]
    if not me and people:
        me = sorted(people, key=lambda r: -(num(r.get("trmend_posesn_stock_qota_rt")) or 0))[:1]
    name = (me[0].get("nm") or "").strip() if me else None
    return {"pct": tot, "name": name, "v": 2}


def parse_div2(rows):
    """배당: 주당 현금배당금, 현금배당수익률, 현금배당성향 (당기, 전기, 전전기)"""
    out = {}
    for r in rows:
        se = (r.get("se") or "").replace(" ", "")
        knd = (r.get("stock_knd") or "").strip()
        key = None
        if se.startswith("주당현금배당금") and knd in ("보통주", ""):
            key = "dps"
        elif "현금배당수익률" in se and knd in ("보통주", ""):
            key = "yld"
        elif "현금배당성향" in se:
            key = "pay"
        if key and key not in out:
            out[key] = [num(r.get("thstrm")), num(r.get("frmtrm")), num(r.get("lwfr"))]
    return out


# 전체 재무제표에서 증권사 실적표에 필요한 항목 (계정 ID 우선, 없으면 계정명)
FULL = {
    "inv": ("BS", ("ifrs-full_Inventories",), ("재고자산",)),
    "cap": ("BS", ("ifrs-full_IssuedCapital",), ("자본금",)),
    "csur": ("BS", ("dart_CapitalSurplus", "ifrs-full_SharePremium"), ("자본잉여금",)),
    "re": ("BS", ("ifrs-full_RetainedEarnings",), ("이익잉여금", "이익잉여금(결손금)")),
    "eq_own": ("BS", ("ifrs-full_EquityAttributableToOwnersOfParent",), ("지배기업의소유주에게귀속되는자본", "지배기업소유주지분", "지배기업의소유지분")),
    "eq": ("BS", ("ifrs-full_Equity",), ("자본총계",)),
    "ni_own": ("IS", ("ifrs-full_ProfitLossAttributableToOwnersOfParent",), ("지배기업의소유주에게귀속되는당기순이익", "지배기업소유주지분", "지배기업의소유주지분")),
    "ni": ("IS", ("ifrs-full_ProfitLoss",), ("당기순이익", "당기순이익(손실)", "분기순이익", "반기순이익")),
    "eps": ("IS", ("ifrs-full_BasicEarningsLossPerShare",), ("기본주당이익", "기본주당순이익", "기본주당이익(손실)", "기본주당순이익(손실)")),
}


def parse_full(rows):
    out = {}
    for key, (sj, ids, names) in FULL.items():
        cand = [r for r in rows if (r.get("sj_div") in (sj, "CIS") if sj == "IS" else r.get("sj_div") == sj)]
        hit = next((r for r in cand if (r.get("account_id") or "") in ids), None)
        if hit is None:
            hit = next((r for r in cand if (r.get("account_nm") or "").replace(" ", "") in names), None)
        if hit is not None:
            out[key] = {"th": num(hit.get("thstrm_amount")), "th_add": num(hit.get("thstrm_add_amount")), "fr": num(hit.get("frmtrm_amount")),
                        "fr_q": num(hit.get("frmtrm_q_amount")), "fr_add": num(hit.get("frmtrm_add_amount")), "bf": num(hit.get("bfefrmtrm_amount"))}
    return out


def full_statements(codes, year, rcode, fsmap):
    """회사별 전체 재무제표(fnlttSinglAcntAll) 1건씩. 한 번 받으면 다시 부르지 않음"""
    fname = f"full_{year}_{rcode}.json"
    cache = load(fname, {})
    todo = [] if PRICE_ONLY else [c for c in codes if c not in cache and fsmap.get(c)]
    if not todo:
        return cache
    log(f"fnlttSinglAcntAll {year} {rcode}: 조회 {len(todo)}곳")
    def one(c):
        fs = fsmap[c]
        j = dart("fnlttSinglAcntAll.json", corp_code=c, bsns_year=str(year), reprt_code=rcode, fs_div=fs)
        if j is None:
            return c, None
        if not j.get("list") and fs == "CFS":
            fs = "OFS"
            j = dart("fnlttSinglAcntAll.json", corp_code=c, bsns_year=str(year), reprt_code=rcode, fs_div=fs)
            if j is None:
                return c, None
        d = parse_full(j.get("list", []) or [])
        d["_fs"] = fs
        return c, d
    with ThreadPoolExecutor(2) as ex:
        for i, (c, v) in enumerate(ex.map(one, todo)):
            if v is not None:
                cache[c] = v
            if i % 300 == 299:
                save(fname, cache)
    save(fname, cache)
    return cache


# ── 4. 시세 (Yahoo 일봉 1년) ─────────────────────────────────────
YF_STATS = {"ok": 0, "429": 0, "404": 0, "err": 0}
YF_DEADLINE = [None]


def yahoo(sym):
    hosts = ("query1", "query2")
    for i in range(4):
        if YF_DEADLINE[0] and time.time() > YF_DEADLINE[0]:
            return None
        url = f"https://{hosts[i % 2]}.finance.yahoo.com/v8/finance/chart/{sym}"
        try:
            r = S.get(url, params={"range": "1y", "interval": "1d", "includePrePost": "false"}, timeout=20)
            if r.status_code == 404:
                YF_STATS["404"] += 1
                return None
            if r.status_code == 429:
                YF_STATS["429"] += 1
                time.sleep(2 * (i + 1)); continue
            j = r.json()["chart"]["result"][0]
            q = j["indicators"]["quote"][0]
            raw = list(zip(j["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"]))
            # 장 마감 뒤에도 Yahoo 마지막 일봉의 종가가 비어 있는 일이 있음(12/24 대부분 종목). 그 봉의 날짜가 meta 현재가 시각과 같으면 현재가로 채움
            m_ = j.get("meta") or {}
            if raw and raw[-1][4] is None and m_.get("regularMarketPrice") and m_.get("regularMarketTime"):
                kd = lambda ts: dt.datetime.fromtimestamp(ts, KST).date()
                if kd(raw[-1][0]) == kd(m_["regularMarketTime"]):
                    t_, o_, h_, l_, _, v_ = raw[-1]
                    raw[-1] = (t_, o_ or m_.get("regularMarketOpen"), h_ or m_.get("regularMarketDayHigh"), l_ or m_.get("regularMarketDayLow"),
                               m_["regularMarketPrice"], v_ if v_ is not None else m_.get("regularMarketVolume"))
            rows = [(t, o, h, l, c, v) for t, o, h, l, c, v in raw if c]
            YF_STATS["ok"] += 1
            return rows
        except Exception:
            YF_STATS["err"] += 1
            time.sleep(1.5 * (i + 1))
    return None


def naver_integ(code):
    """네이버 증권 통합 정보 (naver_stock.json에 아직 없는 신규 상장 종목용): 시가총액(억 원 반올림), 전일(거래소 기준가).
    전일 값은 오늘 장이 열린 뒤에만 오늘 세션의 기준가이므로 td는 장중, 장 마감 뒤에만 오늘 날짜로 둔다"""
    try:
        j = S.get(f"https://m.stock.naver.com/api/stock/{code}/integration", timeout=15).json()
    except Exception:
        return None
    ti = {x.get("code"): x.get("value") for x in (j or {}).get("totalInfos") or []}
    def won(v):
        m = re.fullmatch(r"(?:([\d.]+)조)?(?:([\d.]+)억)?", str(v or "").replace(",", "").replace(" ", ""))
        return float(m.group(1) or 0) * 1e12 + float(m.group(2) or 0) * 1e8 if m and (m.group(1) or m.group(2)) else None
    def num(v):
        try:
            return float(str(v).replace(",", "").replace("원", ""))
        except Exception:
            return None
    now = dt.datetime.now(KST)
    out = {"mv": won(ti.get("marketValue")), "lc": num(ti.get("lastClosePrice"))}
    if now.weekday() < 5 and now.hour >= 9:
        out["td"] = now.strftime("%Y%m%d")
    return out if out["mv"] or out["lc"] else None


NAVER_FIRST = {}


def naver_first(code):
    """네이버 월봉 전체 기간의 첫 거래일 (Yahoo 월봉에 없는 종목의 상장일 보충). 실패하면 None"""
    if code in NAVER_FIRST:
        return NAVER_FIRST[code]
    out = None
    try:
        j = S.get(f"https://api.stock.naver.com/chart/domestic/item/{code}/month",
                  params={"startDateTime": "198001010000", "endDateTime": dt.datetime.now(KST).strftime("%Y%m%d") + "2359"}, timeout=20).json()
        ds = sorted(x["localDate"] for x in (j or []) if x.get("localDate"))
        if ds:
            out = f"{ds[0][:4]}-{ds[0][4:6]}-{ds[0][6:8]}"
            # 월봉 날짜는 달의 첫 거래일이 아닐 수 있음: 그 달 일봉에서 첫 거래일
            jd = S.get(f"https://api.stock.naver.com/chart/domestic/item/{code}/day",
                       params={"startDateTime": ds[0][:6] + "010000", "endDateTime": ds[0][:6] + "312359"}, timeout=20).json()
            dd = sorted(x["localDate"] for x in (jd or []) if x.get("localDate"))
            if dd and dd[0][:6] == ds[0][:6]:
                out = f"{dd[0][:4]}-{dd[0][4:6]}-{dd[0][6:8]}"
    except Exception:
        out = None
    NAVER_FIRST[code] = out
    return out


def naver_daily(code):
    """네이버 증권 일봉 1년 (Yahoo 시세가 멈춘 종목 대체). Yahoo와 같은 (시각, 시가, 고가, 저가, 종가, 거래량) 형식, 시각은 KST 09:00"""
    end = dt.datetime.now(KST)
    try:
        j = S.get(f"https://api.stock.naver.com/chart/domestic/item/{code}/day",
                  params={"startDateTime": (end - dt.timedelta(days=372)).strftime("%Y%m%d") + "0000", "endDateTime": end.strftime("%Y%m%d") + "2359"}, timeout=20).json()
    except Exception:
        return None
    rows = []
    for x in j or []:
        try:
            d = dt.datetime.strptime(x["localDate"], "%Y%m%d").replace(hour=9, tzinfo=KST)
            rows.append((int(d.timestamp()), x["openPrice"], x["highPrice"], x["lowPrice"], x["closePrice"], x.get("accumulatedTradingVolume") or 0))
        except Exception:
            continue
    return rows if len(rows) >= 2 else None


def stale(rows):
    """Yahoo 일봉이 멈춘 경우: 마지막 종가가 비었거나, 최근 5개 봉이 거래량 0에 같은 종가 (신규 상장 종목에서 몇 주씩 이어진 사례 확인)"""
    if not rows or len(rows) < 5:
        return True                      # 상장 첫 주이거나 Yahoo가 봉을 거의 주지 않음
    last = rows[-5:]
    if len(last) == 5 and all(not (r[5] or 0) for r in last) and len({r[4] for r in last}) == 1:
        return True
    # 마지막 봉만 채워지고 그 앞이 멈춘 경우(476040: 12/24만 거래량, 그 앞 몇 주는 같은 가격에 거래량 0)
    prev = rows[-6:-1]
    return len(prev) == 5 and sum(1 for r in prev if not (r[5] or 0)) >= 4 and len({r[4] for r in prev}) <= 2


# DART 주식 총수 공시가 없는 회사(리츠 등)의 상장주식수. 네이버, 다음, FnGuide가 같은 값을 보일 때만 적음 (확인일)
# 네이버 시가총액과 2.5배 넘게 어긋나면 아래 점검에서 다시 네이버 기준으로 바뀜
SHARES_FIX = {
    "094800": 92834331,   # 맵스리얼티 2026-12-25 네이버, 다음 listedShareCount, FnGuide
}


def bad_bars(rows):
    """Yahoo 마지막 봉이 깨진 경우 (094800 12/24: 시가, 고가, 저가, 거래량은 네이버와 같은데 종가만 11,731.53)
    1) 원화 종가가 정수가 아님 2) 종가가 그 봉의 고가, 저가 밖 3) 직전 종가 대비 가격제한폭 30%를 넘는 등락 (신규 상장 첫 주는 제외)"""
    if not rows or len(rows) < 2:
        return False
    for _, o, h, l, c, v in rows[-60:]:   # 최근 60개 봉 (이동평균, 52주 고저에 쓰이는 구간의 깨진 봉)
        if c is None:
            continue
        if abs(c - round(c)) > 0.01 or (h and l and not (l * 0.999 <= c <= h * 1.001)):
            return True
    c, pc = rows[-1][4], rows[-2][4]
    if c is None:
        return False
    return bool(len(rows) > 5 and pc and abs(c / pc - 1) > 0.305)


def candle(rows):
    """마지막 봉의 캔들 모양 (Finviz Candlestick 필터와 같은 이름)"""
    if len(rows) < 3:
        return None
    _, o, h, l, c, _ = rows[-1]
    _, o1, h1, l1, c1, _ = rows[-2]
    if not all((o, h, l, c, o1, c1)):
        return None
    rng = h - l
    if rng <= 0:
        return None
    body, up, lo = abs(c - o), h - max(o, c), min(o, c) - l
    trend_dn = rows[-1][4] < rows[-6][4] if len(rows) > 6 else False
    if c > o and c1 < o1 and c >= o1 and o <= c1 and body > abs(c1 - o1):
        return "eng_bull"
    if c < o and c1 > o1 and o >= c1 and c <= o1 and body > abs(c1 - o1):
        return "eng_bear"
    if body <= rng * 0.1:
        if lo >= rng * 0.7:
            return "doji_dragon"
        if up >= rng * 0.7:
            return "doji_grave"
        return "doji"
    if body >= rng * 0.95:
        return "maru_white" if c > o else "maru_black"
    if lo >= body * 2 and up <= rng * 0.1:
        return "hammer" if trend_dn else "hanging"
    if up >= body * 2 and lo <= rng * 0.1:
        return "inv_hammer"
    if body <= rng * 0.3 and up >= rng * 0.25 and lo >= rng * 0.25:
        return "spin_white" if c > o else "spin_black"
    if lo >= rng * 0.6:
        return "long_lower"
    if up >= rng * 0.6:
        return "long_upper"
    return None


def pattern(rows, n=60):
    """최근 60거래일 고점선과 저점선 기울기로 본 차트 패턴 (Finviz Pattern 필터의 이름을 따름, 자동 판별이라 참고용)"""
    if len(rows) < n:
        return None
    seg = rows[-n:]
    hi = [(r[2] or r[4]) for r in seg]
    lo = [(r[3] or r[4]) for r in seg]
    c = seg[-1][4]
    # 고점과 저점: 앞뒤 3일 중 가장 높은(낮은) 날
    peaks = [i for i in range(3, n - 3) if hi[i] == max(hi[i - 3:i + 4])]
    troughs = [i for i in range(3, n - 3) if lo[i] == min(lo[i - 3:i + 4])]
    def fit(idx, vals):
        """고점(저점)들을 지나는 직선: 하루 기울기(평균 대비 %)와 직선에서 벗어난 정도(평균 대비 %)"""
        if len(idx) < 3:
            return None, None
        mx = sum(idx) / len(idx); my = sum(vals[i] for i in idx) / len(idx)
        var = sum((i - mx) ** 2 for i in idx)
        b = sum((i - mx) * (vals[i] - my) for i in idx) / var if var else 0
        res = (sum((vals[i] - (my + b * (i - mx))) ** 2 for i in idx) / len(idx)) ** 0.5
        return b / my * 100, res / my * 100
    su, eu = fit(peaks, hi)
    sl, el = fit(troughs, lo)
    # 이중, 다중 천장과 바닥, 헤드앤숄더 (고점끼리 2% 안, 사이 골이 5% 이상)
    top = sorted(peaks, key=lambda i: -hi[i])
    if len(top) >= 3:
        a, b2, d = sorted(top[:3])
        if hi[b2] > max(hi[a], hi[d]) * 1.03 and abs(hi[a] / hi[d] - 1) < 0.05 and c < hi[d]:
            return "hs"
    bot = sorted(troughs, key=lambda i: lo[i])
    if len(bot) >= 3:
        a, b2, d = sorted(bot[:3])
        if lo[b2] < min(lo[a], lo[d]) * 0.97 and abs(lo[a] / lo[d] - 1) < 0.05 and c > lo[d]:
            return "hs_inv"
    def spaced(idx):
        out = []
        for i in idx:
            if not out or i - out[-1] >= 8:
                out.append(i)
        return out
    near_t = spaced([i for i in peaks if hi[i] >= max(hi) * 0.985])
    if len(near_t) >= 2 and near_t[-1] - near_t[0] >= 10 and min(lo[near_t[0]:near_t[-1] + 1]) < max(hi) * 0.93 and c < max(hi) * 0.97:
        return "mtop" if len(near_t) >= 3 else "dtop"
    near_b = spaced([i for i in troughs if lo[i] <= min(lo) * 1.015])
    if len(near_b) >= 2 and near_b[-1] - near_b[0] >= 10 and max(hi[near_b[0]:near_b[-1] + 1]) > min(lo) * 1.07 and c > min(lo) * 1.03:
        return "mbot" if len(near_b) >= 3 else "dbot"
    # 추세선 패턴은 고점, 저점이 각각 3번 이상 선에 닿고 선에서 2% 넘게 벗어나지 않을 때만
    flat = 0.05
    # 수평 지지, 저항: 고점선이나 저점선 한쪽만 수평으로 잘 맞을 때
    up_ok, lo_ok = su is not None and eu <= 2, sl is not None and el <= 2
    if (up_ok and abs(su) < flat and not lo_ok) or (lo_ok and abs(sl) < flat and not up_ok):
        return "hsr"
    if not (up_ok and lo_ok):
        return None
    if abs(su) < flat and abs(sl) < flat:
        return "channel"                  # 가로 채널: 고점선과 저점선이 모두 수평
    if su > flat and sl > flat:
        return "chup" if 0.6 < su / sl < 1.6 else ("wedgeup" if su < sl else "chup")
    if su < -flat and sl < -flat:
        return "chdn" if 0.6 < su / sl < 1.6 else ("wedgedn" if su > sl else "chdn")
    if abs(su) < flat and sl > flat:
        return "triasc"
    if su < -flat and abs(sl) < flat:
        return "tridesc"
    if su < -flat and sl > flat:
        return "wedge"
    if su > flat and abs(sl) < flat:
        return "tlres" if c < hi[-1] else "tlsup"
    if abs(su) < flat and sl < -flat:
        return "tlsup"
    return None


def technicals(rows, bench=None):
    if not rows or len(rows) < 2:
        return {}
    closes = [r[4] for r in rows]
    c, p = closes[-1], closes[-2]
    t, o, h, l, _, v = rows[-1]
    v = v or 0
    # Yahoo 마지막 일봉은 종가(현재가)가 고가, 저가보다 늦게 갱신되는 일이 있어(가격이 고가 위나 저가 아래로 나오는 4종목 확인) 범위를 넓혀 맞춤
    h = max(x for x in (h, c, o) if x is not None) if h is not None else c
    l = min(x for x in (l, c, o) if x is not None) if l is not None else c
    rows = rows[:-1] + [(t, o, h, l, c, v)]
    if sum((r[5] or 0) for r in rows[-10:]) == 0:
        return {"halted": True}
    out = {"price": c, "chg": (c / p - 1) * 100, "vol": v or 0, "open_chg": (c / o - 1) * 100 if o else None,
           "gap": (o / p - 1) * 100 if o else None,
           # 종목 페이지 시세표용: 전일 종가, 당일 시가, 고가, 저가, 52주 최고가와 최저가 (원)
           "prev": p, "open": o, "high": h, "low": l, "first": dt.datetime.fromtimestamp(rows[0][0], KST).date().isoformat(),
           "lastd": dt.datetime.fromtimestamp(t, KST).strftime("%Y%m%d"),
           "h52": max((r[2] or r[4]) for r in rows[-252:]), "l52": min((r[3] or r[4]) for r in rows[-252:])}
    # 거래정지 뒤 재개한 날: 직전 봉이 거래량 0(정지 기간)이고 등락이 가격제한폭(30%)을 넘으면, 한국거래소가 재개 기준가를
    # 새로 정한 것이라(감자, 병합, 정지 해제 평가 등) 정지 전 종가 대비 변동률은 실제 하루 등락이 아님. 기준가를 알 수 없어 비움
    if len(rows) >= 2 and not (rows[-2][5] or 0) and abs(out["chg"]) > 30.5:
        out.update({"chg": None, "gap": None, "prev": None, "resumed": True})
    def perf(n):
        return (c / closes[-1 - n] - 1) * 100 if len(closes) > n else None
    out.update({"pw": perf(5), "pm": perf(21), "pq": perf(63), "ph": perf(126), "py": (c / closes[0] - 1) * 100 if len(closes) > 240 else None})
    y0 = dt.datetime.fromtimestamp(t, KST).year
    prev_year = [r[4] for r in rows if dt.datetime.fromtimestamp(r[0], KST).year < y0]
    out["pytd"] = (c / prev_year[-1] - 1) * 100 if prev_year else None
    vols = [r[5] or 0 for r in rows[-63:]]
    out["avgvol"] = sum(vols) / len(vols) if vols else None
    out["relvol"] = (v / out["avgvol"]) if out["avgvol"] else None
    for n, k in ((20, "sma20"), (50, "sma50"), (200, "sma200")):
        out[k] = (c / (sum(closes[-n:]) / n) - 1) * 100 if len(closes) >= n else None
    hi, lo = max(r[2] or r[4] for r in rows), min(r[3] or r[4] for r in rows)
    out["hi52"], out["lo52"] = (c / hi - 1) * 100, (c / lo - 1) * 100
    # RSI 14 (Wilder)
    if len(closes) > 15:
        g = [max(closes[i] - closes[i - 1], 0) for i in range(1, len(closes))]
        d = [max(closes[i - 1] - closes[i], 0) for i in range(1, len(closes))]
        ag, ad = sum(g[:14]) / 14, sum(d[:14]) / 14
        for i in range(14, len(g)):
            ag, ad = (ag * 13 + g[i]) / 14, (ad * 13 + d[i]) / 14
        out["rsi"] = None if (ag == 0 and ad == 0) else 100 if ad == 0 else 100 - 100 / (1 + ag / ad)
    # ATR 14, 변동성 (하루 고저 폭의 평균, %)
    trs = []
    for i in range(1, len(rows)):
        hh, ll, pc = rows[i][2] or rows[i][4], rows[i][3] or rows[i][4], rows[i - 1][4]
        trs.append(max(hh - ll, abs(hh - pc), abs(ll - pc)))
    out["atr"] = sum(trs[-14:]) / min(14, len(trs)) if trs else None
    rng = [((r[2] or r[4]) - (r[3] or r[4])) / r[4] * 100 for r in rows]
    out["volw"], out["volm"] = sum(rng[-5:]) / len(rng[-5:]), sum(rng[-21:]) / len(rng[-21:])
    # Finviz 기술적 필터용: 20일, 50일 고저 대비, 이동평균끼리의 위치와 오늘 교차, ATR(가격 대비 %), 캔들, 차트 패턴
    def rel_hi(n):
        hh = max((r[2] or r[4]) for r in rows[-n:]); return (c / hh - 1) * 100
    def rel_lo(n):
        ll = min((r[3] or r[4]) for r in rows[-n:]); return (c / ll - 1) * 100
    out["hi20"], out["lo20"], out["hi50"], out["lo50"] = rel_hi(20), rel_lo(20), rel_hi(50), rel_lo(50)
    def sma_at(n, end):
        seg = closes[end - n:end] if end >= n else None
        return sum(seg) / n if seg else None
    L = len(closes)
    s = {n: (sma_at(n, L), sma_at(n, L - 1)) for n in (20, 50, 200)}
    def rel(a, b):
        return (a / b - 1) * 100 if (a and b) else None
    out["s20_50"], out["s20_200"], out["s50_200"] = rel(s[20][0], s[50][0]), rel(s[20][0], s[200][0]), rel(s[50][0], s[200][0])
    def cross(a_now, b_now, a_prev, b_prev):
        if None in (a_now, b_now, a_prev, b_prev):
            return 0
        return 1 if (a_prev <= b_prev and a_now > b_now) else -1 if (a_prev >= b_prev and a_now < b_now) else 0
    for n in (20, 50, 200):
        out[f"x{n}"] = cross(c, s[n][0], p, s[n][1])          # 가격이 이동평균을 오늘 돌파(1) 또는 이탈(-1)
    out["x20_50"] = cross(s[20][0], s[50][0], s[20][1], s[50][1])
    out["x20_200"] = cross(s[20][0], s[200][0], s[20][1], s[200][1])
    out["x50_200"] = cross(s[50][0], s[200][0], s[50][1], s[200][1])
    out["atrp"] = out["atr"] / c * 100 if (out.get("atr") and c) else None
    out["cdl"] = candle(rows)
    out["pat"] = pattern(rows)
    # 베타: 최근 1년 일간 수익률, 같은 시장 지수 대비
    if bench and len(rows) > 120:
        bm = {dt.datetime.fromtimestamp(r[0], KST).date(): r[4] for r in bench}
        pts = [(dt.datetime.fromtimestamp(r[0], KST).date(), r[4]) for r in rows]
        pairs = [(pts[i][1] / pts[i - 1][1] - 1, bm[pts[i][0]] / bm[pts[i - 1][0]] - 1)
                 for i in range(1, len(pts)) if pts[i][0] in bm and pts[i - 1][0] in bm]
        if len(pairs) > 100:
            mx, my = sum(p[1] for p in pairs) / len(pairs), sum(p[0] for p in pairs) / len(pairs)
            cov = sum((p[1] - mx) * (p[0] - my) for p in pairs)
            var = sum((p[1] - mx) ** 2 for p in pairs)
            out["beta"] = cov / var if var else None
    return out


# ── 5. 이 사이트의 공시 신호 ───────────────────────────────────────
def site_signals():
    """회사 고유번호(corp_code)별 내부자 매수, 운용사 보유, 자사주 신호"""
    def rj(p):
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    def day(v):
        v = str(v or "")[:10].replace("-", "")
        return f"{v[:4]}-{v[4:6]}-{v[6:8]}" if len(v) >= 8 else ""
    d30, d90 = (TODAY - dt.timedelta(days=30)).isoformat(), (TODAY - dt.timedelta(days=90)).isoformat()
    sig = {}
    new = lambda: {"i30": set(), "i90": set(), "sh90": 0}
    for x in (rj("docs/insider.json").get("disclosures") or []):
        c, d = x.get("corp_code"), day(x.get("rcept_dt"))
        if not c or d < d90:
            continue
        s = sig.setdefault(c, new())
        s["i90"].add(x.get("repror"))
        s["sh90"] += num(x.get("irds_cnt")) or 0
        if d >= d30:
            s["i30"].add(x.get("repror"))
    latest = {}
    for src in ("docs/archive.json", "docs/data.json"):
        for x in (rj(src).get("disclosures") or []):
            k = (x.get("corp_code"), x.get("firm"))
            if k[0] and (k not in latest or x.get("rcept_no", "") > latest[k].get("rcept_no", "")):
                latest[k] = x
    for (c, firm), x in latest.items():
        st = num(x.get("stkrt"))
        if st and st >= 5:      # 5% 밑으로 내려간 보고는 그 뒤 보유량을 알 수 없으므로 제외
            sig.setdefault(c, new()).setdefault("funds", []).append([firm, st])
    for x in (rj("docs/buyback.json").get("entries") or []):
        c, d = x.get("corp_code"), day(x.get("rcept_dt"))
        if not c or d < d90 or "신탁" in (x.get("report_nm") or ""):
            continue
        s = sig.setdefault(c, new())
        if x.get("type") == "취득":
            if "무상" in (x.get("acq_method") or ""):
                continue       # 무상수증은 돈을 들인 매입이 아님
            amt = num(x.get("amount_common")) or 0
            if 1e7 <= amt < 1e15:     # 원문 숫자가 붙어 들어가거나 잘린 비정상 금액은 제외
                s["bb90"] = s.get("bb90", 0) + amt
        elif x.get("type") == "소각":
            s["cx90"] = 1
    return sig


# ── 조립 ─────────────────────────────────────────────────────────
MCLOSE, FULLA, DIV2, CONS, EARN, NEWS = {}, {}, {}, {}, {}, {}
CONTR = {}   # 공급계약 공시 (fetch_contracts.py): 종목 -> (90일 건수, 90일 금액 합, 90일 최대 매출액 대비 %, 최근 공시일)
FIELDS = ["t", "name", "ko", "x", "sec", "ind", "indk", "mcap", "mcap_usd", "price", "chg", "vol", "avgvol", "relvol",
          "pe", "ps", "pb", "dy", "roe", "roa", "om", "nm", "cur", "le", "sg", "nig", "sg3", "sg_ytd", "opg_ytd",
          "sales", "op", "ni", "eq", "fs",
          "shs", "tsy", "hold", "i30", "i90", "ish90", "funds", "bb90", "cx90",
          "pw", "pm", "pq", "ph", "py", "pytd", "volw", "volm", "beta", "atr", "sma20", "sma50", "sma200", "hi52", "lo52", "rsi", "gap", "open_chg",
          "prev", "open", "high", "low", "h52", "l52",
          "hi20", "lo20", "hi50", "lo50", "s20_50", "s20_200", "s50_200", "x20", "x50", "x200", "x20_50", "x20_200", "x50_200",
          "atrp", "cdl", "pat", "p3y", "p5y", "eps", "epsg", "sq", "oq", "nq", "dg1", "dg2", "pay", "qr", "flt", "tgt", "rec", "nan", "ed", "nw", "anu", "and", "is30", "fpe", "epsny", "peg", "fr", "fr20", "ftr", "itr", "athp", "atlp", "ipo", "kw", "th", "epsrev",
          "pc", "pfcf", "evebitda", "evsales", "roic", "gm", "de", "ltde", "s3", "s5", "eps3", "eps5", "epsq", "stt", "epst", "ct90", "ctv90", "ctp90", "ctd"]


# 영문 회사명: 사이트 번역 사전(i18n_en.json)의 이름을 먼저 쓰고, 없으면 DART 영문명을 build_i18n.py와 같은 방식으로 다듬음
# 붙여 써도 회사 형태가 분명한 것(Co.,Ltd, Corporation, Incorporation, Corp., Inc., Ltd.)은 바로 떼고, 짧은 CO, CORP, INC, LTD는
# 앞에 띄어쓰기, 쉼표, 마침표가 있을 때만 뗌 (KANGNAM JEVISCO가 Jevis로, KOREA ZINC INC가 Korea Z로 잘리던 문제)
LEGAL_SUFFIX = re.compile(r"(?:[\s,]*(?:CO\s*[.,]\s*[.,]?\s*LTD\.?|CO\.\s*LTD\.?|INCORPORATION|CORPORATION|CORP\.|INC\.|LTD\.|LIMITED)|[\s,.]+(?:CO\.?|CORP|INC|LTD))\s*$", re.I)


def tidy_latin(name):
    if name.upper() == name and re.search(r"[A-Z]{4,}", name):
        # &나 마침표로 붙은 단어는 조각마다 (INVESTMENT&SECURITIES -> Investment&Securities, E&A, G.F., J.ESTINA -> J.Estina)
        def part(p):
            return p if p.isalpha() and (len(p) <= 3 or (len(p) <= 5 and not re.search(r"[AEIOUY]", p))) else p.capitalize()
        return " ".join("".join(part(x) for x in re.split(r"([&.])", w)) for w in name.split())
    return name


# DART 영문명을 그대로 쓰면 틀리는 경우 (회사가 쓰는 영문 표기)
NAME_FIX = {"005710": "Daewon San Up", "089590": "Jeju Air", "000270": "Kia", "352820": "HYBE", "009150": "Samsung Electro-Mechanics", "003670": "POSCO Future M",
            "011780": "Kumho Petrochemical", "043150": "Vatech", "024110": "Industrial Bank of Korea", "051490": "Nara Mold & Die"}


def tidy_company(eng):
    e = re.sub(r"\s+", " ", (eng or "").replace("\u00a0", " ")).strip()
    for _ in range(2):
        e = LEGAL_SUFFIX.sub("", e.strip(" ;")).strip(" ,.;")
    return tidy_latin(e)


def en_name(cached, dart):
    """dart는 고유번호 목록(corps.json, 매일 갱신)의 영문명. 기업개황 캐시(company.json)는 상호 변경이 늦게 반영됨. 사이트 사전 이름이 우선. 단 DART 영문명과 겹치는 단어가 하나도 없으면 상호 변경으로 보고 DART 이름
    (온길 넥스트가 옛 이름 Joyworks&, DK센텔리안이 DongKookPharmaceutical로 남아 있던 문제)"""
    if not cached or not dart:
        return cached or dart
    w = lambda x: {t.lower().strip("&.,") for t in re.split(r"[\s&]+", x) if t}
    if not (w(cached) & w(dart)) and cached.replace(" ", "").lower() != dart.replace(" ", "").lower() and not dart.replace(" ", "").lower().startswith(cached.replace(" ", "").lower()):
        return dart
    return cached


def english_names():
    try:
        with open("docs/i18n_en.json", encoding="utf-8") as f:
            return json.load(f).get("corp", {}) or {}
    except Exception:
        return {}


def rnd(v, n=2):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    return round(v, n)


def deep(codes, fy, cands):
    """종목 페이지 실적표를 증권사 표처럼 채우는 데이터. 하루 호출 한도 안에서 여러 날에 걸쳐 쌓이고, 한 번 받은 것은 다시 부르지 않음
    순서: 배당 3개년, 최대주주 누락분, 전체 재무제표(연간, 올해 분기, 지난해 분기), 보고서별 주식 수"""
    per_company("alotMatter.json", "div2", codes, fy, "11011", parse_div2)
    hy, hrc = next(((y, rc) for y, rc, _ in cands), (fy, "11011"))
    hold = load(f"holder_{hy}_{hrc}.json", {})
    miss = [c for c, v in hold.items() if (not v or v.get("pct") is None or not v.get("name")) and (v or {}).get("v") != 2]
    if miss:
        for c in miss:
            hold.pop(c, None)
        save(f"holder_{hy}_{hrc}.json", hold)
        per_company("hyslrSttus.json", "holder", codes, hy, hrc, parse_holder)
    reports = [(fy, "11011")] + [(y, rc) for y, rc, _ in cands if rc != "11011"] + [(fy, rc) for rc in ("11014", "11012", "11013")]
    for y, rc in reports:
        multi = load(f"fin3_{y}_{rc}.json", {})
        fsmap = {}
        for c in codes:
            m = multi.get(c) or {}
            if m.get("_empty"):
                continue
            fsmap[c] = "CFS" if m.get("CFS") else ("OFS" if m.get("OFS") else None)
        full_statements(codes, y, rc, fsmap)
    for y, rc in reports + [(fy - 1, "11011"), (fy - 2, "11011")]:
        per_company("stockTotqySttus.json", "shares", codes, y, rc, parse_shares)


def month_closes(syms):
    """월말 종가 5년 (증권사 실적표의 연말, 분기말 PER, PBR, 시가배당률 계산용)"""
    out = {}
    def one(item):
        c, sym = item
        for i in range(3):
            try:
                r = S.get(f"https://query{1 + i % 2}.finance.yahoo.com/v8/finance/chart/{sym}", params={"range": "6y", "interval": "1mo"}, timeout=20)   # 5년 수익률(p5y)에 60개월 전 월말 종가가 필요해 6년
                if r.status_code == 404:
                    return c, None
                j = r.json()["chart"]["result"][0]
                cl = j["indicators"]["quote"][0]["close"]
                m = {}
                for t, v in zip(j["timestamp"], cl):
                    if v:
                        m[dt.datetime.fromtimestamp(t, KST).strftime("%Y-%m")] = round(v, 2)
                return c, m
            except Exception:
                time.sleep(1.5 * (i + 1))
        return c, None
    with ThreadPoolExecutor(6) as ex:
        for c, m in ex.map(one, syms.items()):
            if m:
                out[c] = m
    return out


HIST, GSRC, SELLERS, KW, NAV, ALLT, THEMES = {}, [], {}, {}, {}, {}, {}


def group_history(bench):
    """Groups 화면의 Charts 보기: 섹터와 업종별 1년 누적 성과(시가총액 가중 일간 수익률을 이어 붙임)와 거래량.
    하루 등락이 ±35%를 넘는 값은 액면분할 등 수정 전 시세로 보고 그날은 그 종목을 뺌. 출력 docs/groups_hist.json"""
    if not bench:
        return
    days = [dt.datetime.fromtimestamp(r[0], KST).date().isoformat() for r in bench]
    idx = {d: i for i, d in enumerate(days)}
    n = len(days)
    acc = {}
    for c, sec, ind, mcap in GSRC:
        rows = HIST.get(c)
        if not rows or not mcap:
            continue
        cl, vo = [None] * n, [0] * n
        for t, close, v in rows:
            i = idx.get(dt.datetime.fromtimestamp(t, KST).date().isoformat())
            if i is not None:
                cl[i], vo[i] = close, v or 0
        for key in ("sec:" + (sec or "Other"), "ind:" + (ind or "Other")):
            a = acc.setdefault(key, {"w": [0.0] * n, "r": [0.0] * n, "v": [0] * n})
            for i in range(n):
                a["v"][i] += vo[i]
                if i and cl[i] and cl[i - 1]:
                    r = cl[i] / cl[i - 1] - 1
                    if abs(r) <= 0.35:
                        a["w"][i] += mcap
                        a["r"][i] += mcap * r
    out = {}
    for key, a in acc.items():
        lvl, p = 1.0, [0.0]
        for i in range(1, n):
            if a["w"][i]:
                lvl *= 1 + a["r"][i] / a["w"][i]
            p.append(round((lvl - 1) * 100, 2))
        out[key] = {"p": p, "v": a["v"]}
    with open("docs/groups_hist.json", "w", encoding="utf-8") as f:
        json.dump({"d": days, "g": out}, f, ensure_ascii=False, separators=(",", ":"))
    log(f"업종 성과 시계열 {len(out)}개 그룹, {n}일")


def main():
    if not DART_KEY:
        sys.exit("DART_API_KEY 없음")
    fy, cands = periods()
    corps = corp_list()
    info = company_info(list(corps))
    listed = {c: v for c, v in corps.items() if info.get(c, {}).get("cls") in ("Y", "K")}
    codes = sorted(listed)
    log(f"코스피, 코스닥 상장사 {len(codes)}곳 / 사업연도 FY{fy} / 최근 보고서 후보 {[x[2] for x in cands]}")

    annual = financials(codes, fy, "11011")
    recent = {}   # 회사별 가장 최근 보고서의 재무
    recent_label = {}
    for y, rc, label in cands:
        if rc == "11011":
            src = annual
        else:
            # 더 최근 보고서가 이미 있는 회사는 옛 보고서를 부르지 않음 (다중회사 API는 한 번에 10초 넘게 걸림)
            need = [c for c in codes if c not in recent]
            if not need:
                continue
            src = financials(need, y, rc)
        for c in codes:
            if c not in recent and pick_fs(src.get(c))[0]:
                recent[c], recent_label[c] = src[c], (y, rc, label)
    # 최근 보고서 기준 발행주식수, 최대주주 (그 보고서를 낸 회사만)
    by_period = {}
    for c, (y, rc, label) in recent_label.items():
        by_period.setdefault((y, rc), []).append(c)
    shares, holder = {}, {}
    order = [(y, rc) for y, rc, _ in cands]
    for (y, rc), cs in by_period.items():
        shares.update({c: v for c, v in per_company("stockTotqySttus.json", "shares", cs, y, rc, parse_shares).items() if v.get("issued")})
    # 최근 보고서에 주식 총수가 비어 있으면 그 앞 보고서(반기, 사업보고서)에서 가져옴
    for y, rc in order:
        miss = [c for c in recent_label if c not in shares and order.index((y, rc)) > order.index(recent_label[c][:2])]
        if miss:
            shares.update({c: v for c, v in per_company("stockTotqySttus.json", "shares", miss, y, rc, parse_shares).items() if v.get("issued")})
    divs = per_company("alotMatter.json", "div", codes, fy, "11011", parse_div)
    for (y, rc), cs in by_period.items():
        holder.update(per_company("hyslrSttus.json", "holder", cs, y, rc, parse_holder))
    # 종목 페이지의 분기 실적표용: 올해 1분기, 반기 보고서도 전 종목 캐시 (한 번 받으면 다시 부르지 않음, 남은 시간 안에서만)
    for y, rc, label in cands:
        if rc in ("11013", "11012") and not PRICE_ONLY:
            financials(codes, y, rc)
    # 지난해 같은 분기 보고서 (분기 재무상태표: 부채비율, 유동비율, 자본총계를 지난해 분기 칸에도 채움)
    if not PRICE_ONLY:
        for rc in ("11014", "11012", "11013"):
            financials(codes, fy, rc)
        deep(codes, fy, cands)
    log(f"DART 호출 {_calls}건")

    # 시세
    try:
        with open("docs/market.json", encoding="utf-8") as f:
            fx = (json.load(f).get("quotes", {}).get("USD/KRW") or {}).get("price")
    except Exception:
        fx = None
    YF_DEADLINE[0] = time.time() + float(os.environ.get("YAHOO_MINUTES", "35")) * 60
    bench = {"Y": yahoo("^KS11"), "K": yahoo("^KQ11")}
    asof = dt.datetime.fromtimestamp(bench["Y"][-1][0], KST).date().isoformat() if bench.get("Y") else None
    log(f"지수 시세 {'있음' if bench['Y'] else '없음'}, {YF_STATS}")
    syms = {c: listed[c]["stock"] + (".KS" if info[c]["cls"] == "Y" else ".KQ") for c in codes}
    if not PRICE_ONLY:
        mc = month_closes(syms)
        if len(mc) > len(codes) * 0.8:
            save("mclose.json", mc)
        log(f"월말 종가 {len(mc)}곳")
    tech = {}
    t0 = time.time()
    def with_naver(c, rows):
        bad = bad_bars(rows)
        if stale(rows) or bad:
            nrows = naver_daily(listed[c]["stock"])
            if nrows and (not rows or len(nrows) >= 2 and not (len(nrows) >= 5 and stale(nrows))):
                if bad and bad_bars(nrows):
                    # 네이버 봉도 이상하면(30% 넘는 등락 등) 이번에는 시세를 쓰지 않고 직전 공개 행을 유지
                    log(f"시세 이상 {listed[c]['ko']} {listed[c]['stock']}: Yahoo {rows[-1][4]}, 네이버 {nrows[-1][4]}, 직전 행 유지")
                    return None
                YF_STATS["naver"] = YF_STATS.get("naver", 0) + 1
                if bad:
                    YF_STATS["bad"] = YF_STATS.get("bad", 0) + 1
                    log(f"Yahoo 봉 이상 {listed[c]['ko']} {listed[c]['stock']}: 종가 {rows[-1][4]} (고가 {rows[-1][2]}, 저가 {rows[-1][3]}) -> 네이버 일봉 {nrows[-1][4]}")
                return nrows
            if bad and rows and sum((r[5] or 0) for r in rows[-10:]) == 0:
                return rows                      # 거래정지 종목: 시세 계산에서 정지로 처리되므로 그대로 (Yahoo 수정주가 소수점)
            if bad:
                log(f"Yahoo 봉 이상 {listed[c]['ko']} {listed[c]['stock']}: 네이버 일봉 없음, 직전 행 유지")
                return None
        return rows
    with ThreadPoolExecutor(6) as ex:
        futs = {ex.submit(yahoo, s): c for c, s in syms.items()}
        for f in as_completed(futs):
            c = futs[f]
            rows = with_naver(c, f.result())
            if rows:
                tech[c] = technicals(rows, bench.get(info[c]["cls"]))
                HIST[c] = [(t, cl, v) for t, o, h, l, cl, v in rows]
            if len(tech) % 400 == 1:
                log(f"시세 진행 {len(tech)}곳, {YF_STATS}, {time.time() - t0:.0f}초")
    # 한 번 실패한 종목(신규 상장 등에서 Yahoo가 가끔 404, 오류)은 한 번 더: 실패하면 그 종목이 스크리너에서 빠지므로
    miss = [c for c in syms if c not in tech]
    if miss:
        time.sleep(3)
        for c in miss:
            rows = with_naver(c, yahoo(syms[c]))
            if rows:
                tech[c] = technicals(rows, bench.get(info[c]["cls"]))
                HIST[c] = [(t, cl, v) for t, o, h, l, cl, v in rows]
        log(f"시세 재시도 {len(miss)}곳 중 {sum(1 for c in miss if c in tech)}곳 성공")
    log(f"시세 {len(tech)}/{len(codes)}곳, {YF_STATS}, {time.time() - t0:.0f}초")

    sig = site_signals()
    EN = english_names()
    global MCLOSE, FULLA, DIV2, CONS, EARN, NEWS, CONTR
    MCLOSE = load("mclose.json", {}) or {}
    CONS = load("consensus_summary.json", {}) or {}
    UPJ.update(load("upjong.json", {}) or {})
    try:
        d30 = (TODAY - dt.timedelta(days=30)).isoformat()
        for r in (json.load(open("docs/insider_all.json", encoding="utf-8")).get("rows") or []):
            if r[7] == "Sale" and r[1] >= d30:
                SELLERS.setdefault(r[2], set()).add(r[4])
    except Exception:
        pass
    NEWS = load("news_latest.json", {}) or {}
    EST.update(load("est_hist.json", {}) or {})
    stmtlib.stmt_load(CACHE_DIR)
    stmtlib.load_rates(CACHE_DIR)
    EARN = {}
    for t, lst in (load("filings.json", {}) or {}).items():
        d = earn_date(lst)
        if d:
            EARN[t] = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
    # 공급계약 공시: 최근 90일 체결(해지된 것, 자회사 대신 공시한 것 제외) 건수, 금액 합, 최대 매출액 대비 %, 가장 최근 체결 공시일
    CONTR.clear()
    cut = (TODAY - dt.timedelta(days=90)).isoformat()
    for t, L in ((load("contracts.json", {}) or {}).get("by") or {}).items():
        r90 = [c for c in L if c.get("d", "") >= cut and not c.get("cancel") and not c.get("sub")]
        last = max((c["d"] for c in L if not c.get("sub")), default=None)
        if r90 or last:
            CONTR[t] = (len(r90) or None, sum(c.get("amt") or 0 for c in r90) or None, max((c["pct"] for c in r90 if c.get("pct") is not None), default=None), last)
    # 공시가 많은 회사는 filings.json(종목별 최근 60건)에서 실적 공시가 밀려남: 89일 전체를 훑는 실적 일정(calendar.json)의 분기 실적으로 보완
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "calendar.json"), encoding="utf-8") as f:
            for r in json.load(f).get("earnings") or []:
                if r[1] not in EARN and str(r[2]).startswith("Q"):
                    EARN[r[1]] = r[0]
    except Exception:
        pass
    # 공시 키워드 (최근 7일): Finviz News Keywords 자리에 DART 공시 종류
    KWS = [("earnings", r"잠정\)?실적|영업\(잠정\)|매출액또는손익구조"), ("dividend", r"배당"), ("buyback", r"자기주식|자사주"), ("cancel", r"소각"),
           ("ma", r"합병|분할|영업양수|영업양도|자산양수|자산양도|타법인주식및출자증권취득|공개매수"), ("contract", r"단일판매|공급계약"),
           ("raise", r"유상증자"), ("cb", r"전환사채|신주인수권부사채|교환사채"), ("control", r"최대주주변경|최대주주등소유주식변동"),
           ("lawsuit", r"소송"), ("meeting", r"주주총회"), ("halt", r"거래정지|매매거래정지|관리종목|불성실공시")]
    d7 = (TODAY - dt.timedelta(days=7)).strftime("%Y%m%d")
    for t, lst in (load("filings.json", {}) or {}).items():
        ks = set()
        for d, no, nm, en, who in lst:
            if d >= d7:
                nm2 = nm.replace(" ", "")
                ks.update(k for k, pat in KWS if re.search(pat, nm2))
        if ks:
            KW[t] = sorted(ks)
    NAV.update(load("naver_stock.json", {}) or {})
    # 네이버 일일 수집에 아직 없는 종목(신규 상장): 통합 정보를 바로 받아 시가총액과 전일(기준가)을 채움 (DART 주식 총수가 아직 없는 종목의 주식 수 추정에 씀)
    new_ = [listed[c]["stock"] for c in codes if listed[c]["stock"] not in NAV and (tech.get(c) or {}).get("price")]
    for st_ in new_[:60]:
        j = naver_integ(st_)
        if j:
            NAV[st_] = j
    if new_:
        log(f"네이버 통합 정보 바로 받음 {len(new_[:60])}곳: {', '.join(new_[:10])}")
    ALLT.update(load("alltime.json", {}) or {})
    ten = load("theme_en.json", {}) or {}
    pub = {}
    for no, v in (load("themes.json", {}) or {}).items():
        for t in v.get("t") or []:
            THEMES.setdefault(t, []).append(no)
        e = ten.get(no) or [None, None]
        pub[no] = [v.get("name"), e[0], e[1]]
    if pub:
        with open("docs/themes.json", "w", encoding="utf-8") as f:     # 테마 이름 (한글, 영문, 큰 분류)
            json.dump(pub, f, ensure_ascii=False, separators=(",", ":"))
    FULLA = load(f"full_{fy}_11011.json", {}) or {}
    DIV2 = load(f"div2_{fy}_11011.json", {}) or {}
    out_rows, suspect = [], 0
    eps_fix = [0]       # 4분기 합 EPS 부호가 같은 기간 순이익과 달라 바꾼 종목 수
    shs_fix = [0]       # 거래소 상장주식수로 바꾼 종목 수
    for c in codes:
        tc = tech.get(c)
        if not tc or not tc.get("price"):
            continue      # 시세가 없거나 최근 10거래일 거래량이 0이면 거래정지로 보고 뺌 (정지 종목은 Yahoo 시세가 틀어지는 경우가 있음)
        v, ifo = listed[c], info[c]
        sec, ind, indk = classify(v["stock"], ifo.get("ind"), v["ko"])
        a, afs = pick_fs(annual.get(c))
        r, rfs = pick_fs(recent.get(c))
        g = lambda d, k, f="th": (d or {}).get(k, {}).get(f) if d else None
        sh = shares.get(c) or {}
        if not sh.get("issued") and v["stock"] in SHARES_FIX:
            sh = dict(sh, issued=SHARES_FIX[v["stock"]])
        issued = sh.get("issued")
        price = tc["price"]
        # 등락률은 네이버, 한국거래소처럼 기준가(전일) 대비: 배당락, 권리락 등으로 기준가가 전일 종가와 다르면 네이버 전일 값을 씀
        # (094800 12/24: 전일 종가 7,240, 기준가 7,100, 공식 등락 0.00%). 네이버 값이 같은 거래일이고 전일 종가의 15% 안일 때만
        nvd = NAV.get(v["stock"]) or {}
        lc = nvd.get("lc")
        if lc and tc.get("prev") and nvd.get("td") == tc.get("lastd") and lc != tc["prev"] and 0.85 <= lc / tc["prev"] <= 1.15:
            tc = dict(tc, prev=lc, chg=(price / lc - 1) * 100, gap=((tc["open"] / lc - 1) * 100 if tc.get("open") else tc.get("gap")))
        # DART 주식 총수 점검: 네이버 시가총액(억 원 반올림)과 2.5배 넘게 어긋나면 단위 오기(천 주, 백만 주로 곱해 적은 회사, 공모 전 주식만 적힌 스팩)
        # 1,000이나 1,000,000으로 나눠 맞으면 그 값, 아니면 네이버 시가총액 / 현재가. DART 값이 없을 때도 같은 추정으로 보충
        nvm = (NAV.get(v["stock"]) or {}).get("mv")
        if nvm and price:
            est = nvm / price
            if not issued or not (1 / 2.5 <= issued / est <= 2.5):
                fix = next((issued / f for f in (1e3, 1e6) if issued and 0.85 <= issued / f / est <= 1.15), None)
                if issued:
                    log(f"주식 수 보정 {v['ko']} {v['stock']}: DART {issued:,.0f} -> {(fix or est):,.0f} ({'단위' if fix else '네이버 시가총액'})")
                f_ = (sh.get("issued") / fix) if (fix and sh.get("issued")) else None
                issued = round(fix or est)
                tr_ = sh.get("treasury")
                sh = dict(sh, issued=issued, treasury=(tr_ / f_ if f_ and tr_ else (tr_ if tr_ is not None and tr_ < issued else None)))
        # 상장주식수: DART 분기, 사업보고서의 발행주식 총수는 보고서 기준일 뒤의 자사주 소각, 유상증자, 전환 상장을 모름
        # (삼성전자 소각 뒤 DART 59.20억 주 대 거래소 58.60억 주, 시가총액 1% 넘게 크게 나옴). 네이버 증권 시가총액 / 같은 응답의 현재가로
        # 거래소 상장주식수를 구해 0.3% 넘게 다르면 그 값. 시가총액이 억 원 단위로 반올림돼 있어 500억 원 이상 종목만 (반올림 오차 0.1% 이하)
        # 네이버 종가(mvc)가 이 행의 현재가나 전일 종가와 1% 안에서 같을 때만 (같은 날 시가총액이라는 확인). 무상증자, 유상증자, 소각이 반영된 거래소 주식 수
        shs_ratio = 1.0
        mvc = (NAV.get(v["stock"]) or {}).get("mvc")
        if nvm and mvc and nvm >= 5e10 and issued and any(x and abs(mvc / x - 1) <= 0.01 for x in (price, tc.get("prev"))):
            krx_n = round(nvm / mvc)
            if 1 / 2.5 <= issued / krx_n <= 2.5 and abs(issued / krx_n - 1) > 0.003:
                shs_fix[0] += 1
                shs_ratio = krx_n / issued
                tr_ = sh.get("treasury")
                sh = dict(sh, issued=krx_n, treasury=(tr_ if tr_ is not None and tr_ < krx_n else None))
                issued = krx_n
        mcap = price * issued if issued else None
        sales, op, ni = g(a, "sales"), g(a, "op"), g(a, "ni")
        eq, assets, liab = g(r, "equity"), g(r, "assets"), g(r, "liab")
        ca, cl = g(r, "ca"), g(r, "cl")
        def ratio(x, y):
            return x / y if (x is not None and y) else None
        def growth(x, y):
            return (x / y - 1) * 100 if (x is not None and y and y > 0) else None
        rl = recent_label.get(c)
        ytd_sales = ytd_op = None
        if r and rl and rl[1] != "11011":
            th = lambda k: g(r, k, "th_add") if g(r, k, "th_add") is not None else g(r, k, "th")
            fr = lambda k: g(r, k, "fr_add") if g(r, k, "fr_add") is not None else g(r, k, "fr")
            ytd_sales, ytd_op = growth(th("sales"), fr("sales")), growth(th("op"), fr("op"))
        s3 = g(a, "sales", "bf")
        dps = (divs.get(c) or {}).get("dps")
        sg = sig.get(c, {})
        row = {
            "t": v["stock"], "name": NAME_FIX.get(v["stock"]) or en_name(EN.get(c), tidy_company(v.get("en") or ifo.get("en"))) or v["ko"], "ko": v["ko"], "x": "KOSPI" if ifo["cls"] == "Y" else "KOSDAQ",
            "sec": sec, "ind": ind, "indk": indk, "mcap": mcap, "mcap_usd": mcap / fx if (mcap and fx) else None,
            "price": price, "chg": tc.get("chg"), "vol": tc.get("vol"), "avgvol": tc.get("avgvol"), "relvol": tc.get("relvol"),
            "pe": ratio(mcap, ni) if (ni and ni > 0) else None, "ps": ratio(mcap, sales) if (sales and sales > 0) else None,
            "pb": ratio(mcap, eq) if (eq and eq > 0) else None, "dy": (dps / price * 100) if (dps and price and dps / price <= 0.25) else None,  # 25% 초과는 단위 오류나 분할 전 배당으로 보고 뺌
            # ROE, ROA: 같은 사업연도 순이익과 그해 말 자본, 자산 (기간을 섞지 않음)
            "roe": ratio(ni, g(a, "equity")) * 100 if (ni is not None and g(a, "equity") and g(a, "equity") > 0) else None,
            "roa": ratio(ni, g(a, "assets")) * 100 if (ni is not None and g(a, "assets")) else None,
            "om": ratio(op, sales) * 100 if (op is not None and sales and sales > 0) else None,
            "nm": ratio(ni, sales) * 100 if (ni is not None and sales and sales > 0) else None,
            "cur": ratio(ca, cl), "le": ratio(liab, eq) if (eq and eq > 0) else None,
            "sg": growth(sales, g(a, "sales", "fr")), "nig": growth(ni, g(a, "ni", "fr")),
            "sg3": ((sales / s3) ** 0.5 - 1) * 100 if (sales and s3 and s3 > 0 and sales > 0) else None,
            "sg_ytd": ytd_sales, "opg_ytd": ytd_op,
            "sales": sales, "op": op, "ni": ni, "eq": eq, "fs": afs or rfs,
            "shs": issued, "tsy": ratio(sh.get("treasury"), issued) * 100 if (sh.get("treasury") is not None and issued) else None,
            "hold": (holder.get(c) or {}).get("pct"),
            "i30": len(sg.get("i30", ())), "i90": len(sg.get("i90", ())), "ish90": sg.get("sh90", 0),
            "funds": sorted(sg.get("funds", []), key=lambda f: -f[1]), "bb90": sg.get("bb90", 0), "cx90": sg.get("cx90", 0),
        }
        for k in ("pw", "pm", "pq", "ph", "py", "pytd", "volw", "volm", "beta", "atr", "sma20", "sma50", "sma200", "hi52", "lo52", "rsi", "gap", "open_chg",
                  "prev", "open", "high", "low", "h52", "l52", "hi20", "lo20", "hi50", "lo50", "s20_50", "s20_200", "s50_200",
                  "x20", "x50", "x200", "x20_50", "x20_200", "x50_200", "atrp", "cdl", "pat"):
            row[k] = tc.get(k)
        # 3년, 5년 수익률: 월말 종가 (전체 실행 때 받은 mclose.json)
        mc = MCLOSE.get(c) or {}
        if mc:
            ks = sorted(mc)
            def back(nm):
                ym = (TODAY.year * 12 + TODAY.month - 1) - nm
                key = f"{ym // 12}-{ym % 12 + 1:02d}"
                return mc.get(key)
            b3, b5 = back(36), back(60)
            row["p3y"] = (price / b3 - 1) * 100 if b3 else None
            row["p5y"] = (price / b5 - 1) * 100 if b5 else None
            # 한 달에 85% 넘게 떨어지거나 6.7배 넘게 오른 월이 있으면 액면분할, 병합, 감자가 월말 종가에 반영되지 않은 것으로 보고 그 구간 수익률을 비움
            # (056730 2023-03 x0.11, 064520 2022-08 x0.02)
            vals = [(k, mc[k]) for k in ks if mc.get(k)]
            jumps = [vals[i][0] for i in range(1, len(vals)) if not (0.15 <= vals[i][1] / vals[i - 1][1] <= 6.67)]
            if jumps:
                ym3 = (lambda n: f"{((TODAY.year * 12 + TODAY.month - 1) - n) // 12}-{((TODAY.year * 12 + TODAY.month - 1) - n) % 12 + 1:02d}")
                if any(j > ym3(36) for j in jumps):
                    row["p3y"] = None
                if any(j > ym3(60) for j in jumps):
                    row["p5y"] = None
        else:
            row["p3y"] = row["p5y"] = None
        # 주당순이익과 증가율 (사업보고서 전체 재무제표의 기본주당이익)
        fa = FULLA.get(c) or {}
        e_th, e_fr = (fa.get("eps") or {}).get("th"), (fa.get("eps") or {}).get("fr")
        row["eps"] = e_th
        row["epsg"] = (e_th / e_fr - 1) * 100 if (e_th is not None and e_fr and e_fr > 0) else None
        # 최근 분기 실적의 전년 같은 분기 대비 증가율 (분기, 반기 보고서의 3개월 실적)
        row["sq"] = row["oq"] = row["nq"] = None
        if r and rl and rl[1] != "11011":
            row["sq"], row["oq"], row["nq"] = growth(g(r, "sales"), g(r, "sales", "fr")), growth(g(r, "op"), g(r, "op", "fr")), growth(g(r, "ni"), g(r, "ni", "fr"))
        # 배당 증가율 (1년, 2년 연평균)과 배당성향, 당좌비율, 유통주식 비율(최대주주 일가와 자사주를 뺀 비율)
        d2 = (DIV2.get(c) or {}).get("dps") or [None, None, None]
        row["dg1"] = (d2[0] / d2[1] - 1) * 100 if (d2[0] and d2[1]) else None
        row["dg2"] = ((d2[0] / d2[2]) ** 0.5 - 1) * 100 if (d2[0] and d2[2] and d2[2] > 0) else None
        row["pay"] = ((DIV2.get(c) or {}).get("pay") or [None])[0]
        inv = (fa.get("inv") or {}).get("th")
        aca, acl = g(a, "ca"), g(a, "cl")
        row["qr"] = (aca - inv) / acl if (aca is not None and inv is not None and acl) else None
        # 증권사 목표주가 평균, 투자의견 평균(1 Strong Buy ~ 5 Strong Sell), 의견 낸 증권사 수 (최근 90일), 최근 잠정실적 공시일
        cs = CONS.get(v["stock"]) or {}
        row["tgt"], row["rec"], row["nan"] = cs.get("tgt"), cs.get("rec"), cs.get("n")
        row["ed"] = EARN.get(v["stock"])
        ct = CONTR.get(v["stock"])
        row["ct90"], row["ctv90"], row["ctp90"], row["ctd"] = ct if ct else (None, None, None, None)
        row["nw"] = NEWS.get(v["stock"])
        # 최근 7일 증권사 상향(투자의견 상향 또는 같은 증권사 목표가 상향)과 하향. 값은 가장 큰 목표가 변화율, 의견 변경은 100
        d7 = (TODAY - dt.timedelta(days=7)).isoformat()
        ups, dns = [], []
        for h in cs.get("hist") or []:
            if (h.get("d") or "") < d7:
                continue
            p, pp = h.get("p"), h.get("pp")
            ch = (p / pp - 1) * 100 if p and pp else 0
            if h.get("act") == "up" or ch > 0.5:
                ups.append(100 if h.get("act") == "up" else ch)
            if h.get("act") == "down" or ch < -0.5:
                dns.append(100 if h.get("act") == "down" else -ch)
        row["anu"], row["and"] = (max(ups) if ups else None), (max(dns) if dns else None)
        row["is30"] = len(SELLERS.get(v["stock"], ())) or None     # 최근 30일 장내외 매도한 내부자 수 (insider_all.json)
        # 네이버 증권 컨센서스(시장 추정치, 직접 추정 아님): Forward P/E, 내년 EPS 성장률, PEG
        nv = NAV.get(v["stock"]) or {}
        eps_e, eps_a = nv.get("eps_e"), nv.get("eps_a")
        row["fpe"] = round(price / eps_e, 2) if price and eps_e and eps_e > 0 else None
        row["epsny"] = round((eps_e / eps_a - 1) * 100, 2) if eps_e is not None and eps_a and eps_a > 0 else None
        # PEG: 성장률 1% 미만이면 나눗셈이 폭발하므로(롯데렌탈 0.09%에서 185) 비움
        row["peg"] = round(row["pe"] / row["epsny"], 2) if row.get("pe") and 0 < row["pe"] <= 1000 and row["epsny"] and row["epsny"] >= 1 else None
        # EPS Revision: 같은 회계연도 컨센서스 EPS 추정치의 30일 변화 (est_hist.json, 25~40일 전 기록 중 가장 오래된 것과 비교)
        row["epsrev"] = None
        eh = EST.get(v["stock"]) or []
        if eh and eps_e is not None:
            cut_hi, cut_lo = (TODAY - dt.timedelta(days=25)).isoformat(), (TODAY - dt.timedelta(days=40)).isoformat()
            old = [x for x in eh if cut_lo <= x[0] <= cut_hi and x[1] == nv.get("fy_e") and x[2] and x[2] > 0]
            if old:
                row["epsrev"] = round((eps_e / old[0][2] - 1) * 100, 2)
        # 외국인 보유율과 20거래일 외국인, 기관 순매수 (시가총액 대비 %)
        row["fr"], row["fr20"] = nv.get("fr"), (round(nv["fr20"], 2) if nv.get("fr20") is not None else None)
        row["ftr"] = round(nv["f20"] * price / mcap * 100, 3) if nv.get("f20") is not None and price and mcap else None
        row["itr"] = round(nv["o20"] * price / mcap * 100, 3) if nv.get("o20") is not None and price and mcap else None
        if row.get("tgt") is None and nv.get("tgt"):
            row["tgt"] = nv["tgt"]
        # 목표주가가 현재가의 5배를 넘거나 5분의 1에 못 미치면 다른 종목 리포트가 섞인 매핑 오류로 보고 비움
        if row.get("tgt") and price and not (0.2 <= row["tgt"] / price <= 5):
            log(f"목표주가 이상치 {v['ko']} {v['stock']}: 목표 {row['tgt']} 현재가 {price}")
            row["tgt"] = None                   # 한경 컨센서스(최근 90일 리포트)에 없으면 네이버 컨센서스 평균 목표가 (투자의견과 같은 방식)
        if row.get("rec") is None and nv.get("rec"):
            row["rec"] = round(6 - nv["rec"], 2)     # 네이버는 5가 강력매수, Finviz식은 1이 강력매수
        # 사상 최고가, 최저가 대비, 첫 거래일 (야후 월봉 전체 기간)
        at = ALLT.get(v["stock"]) or {}
        row["athp"] = round((price / at["ath"] - 1) * 100, 2) if price and at.get("ath") else None
        row["atlp"] = round((price / at["atl"] - 1) * 100, 2) if price and at.get("atl") else None
        row["ipo"] = at.get("first")
        # 월봉 전체 기간 자료가 아직 없는 신규 상장: 일봉 첫 거래일 (1년 일봉 범위 안에서 시작한 경우만 상장일로 봄)
        if not row["ipo"] and tc.get("first") and tc["first"] > (TODAY - dt.timedelta(days=330)).isoformat():
            row["ipo"] = tc["first"]
        # 그래도 없으면 (정리매매, 오래 거래정지 뒤 재개, 상장 직후 Yahoo 누락) 네이버 월봉 전체 기간의 첫 달
        if not row["ipo"]:
            row["ipo"] = naver_first(v["stock"])
        row["kw"] = KW.get(v["stock"])
        row["th"] = THEMES.get(v["stock"])
        # 전체 재무제표(DART)로 계산하는 지표: P/C, P/FCF, EV/EBITDA, EV/Sales, ROIC, 매출총이익률, 차입금/자본, 성장률
        try:
            row.update(stmtlib.metrics(c, row.get("mcap"), lambda y, rc: (load(f"shares_{y}_{rc}.json", {}) or {}).get(c)))
        except Exception as e:
            pass
        hp, tp = row.get("hold"), row.get("tsy")
        row["flt"] = max(0.0, 100 - (hp or 0) - (tp or 0)) if hp is not None else None
        # 공시 원문의 주식수나 단위가 잘못 적힌 경우를 거름: 시가총액이 자본의 100배를 넘으면 시가총액과 배수를 비움
        if row["mcap"] and eq and eq > 0 and row["mcap"] / eq > 100:
            log(f"시가총액 의심 {v['ko']} {v['stock']}: 주가 {price} x 주식 {issued}, 자본 {eq}")
            for k in ("mcap", "mcap_usd", "pe", "ps", "pb", "peg", "evebitda", "evsales", "pc", "pfcf"):     # 시가총액으로 계산한 배수 모두 (PEG 1,055,663 문제)
                row[k] = None
            suspect += 1
        # Finviz와 같은 정의: EPS (ttm) = 최근 4개 분기 기본주당이익 합, P/E = 현재가 / EPS (ttm). EPS가 0 이하면 P/E 없음
        # (예전: P/E는 시가총액 / 연간 순이익, EPS는 연간 기본주당이익이라 같은 화면에서 0.96과 3.41처럼 어긋났음)
        et = row.pop("eps_ttm", None)
        nchk = row.pop("ni_ttm_chk", None)
        if et is not None:
            row["eps"] = et
        # 분기 보고서의 주당이익이 누적, 3개월 열을 섞어 적었거나 단위가 틀린 경우: 같은 4개 분기 순이익과 부호가 다르면
        # 4분기 합 EPS를 쓰지 않고 네이버 증권 EPS(부호가 순이익과 같을 때), 그것도 아니면 비움 (씨테크 -457원, 순이익 +139억 원 등).
        # 4분기 합 EPS가 없어 사업연도 EPS가 남은 경우도 같음 (팩커스 사업연도 502원, 최근 4분기 순이익 -26억 원)
        # 무상증자, 대규모 유상증자 등으로 주식 수가 15% 넘게 바뀌었으면 보고서 EPS는 옛 주식 수 기준: 네이버 증권 EPS(같은 부호)로
        ne0 = (nv or {}).get("eps")
        if abs(shs_ratio - 1) > 0.15 and ne0 and row.get("eps") and (ne0 > 0) == (row["eps"] > 0):
            row["eps"] = ne0
        et = row.get("eps")
        if nchk and et and (nchk > 0) != (et > 0):
            ne_ = (nv or {}).get("eps")
            row["eps"] = ne_ if (ne_ and (ne_ > 0) == (nchk > 0)) else None
            eps_fix[0] += 1
        if row.get("eps") is not None and row.get("mcap"):        # 시가총액 의심으로 배수를 비운 종목은 그대로 둠
            row["pe"] = round(price / row["eps"], 2) if (price and row["eps"] > 0) else None
        elif row.get("eps") is None:
            row["pe"] = None                                       # Finviz처럼 EPS가 없으면 P/E도 없음 (LG 등 25종목)
        # 네이버 증권(FnGuide 자료) EPS와 3배 넘게 어긋나면 분기 공시 누락, 상장 전 기간 포함 같은 계산 문제로 보고 네이버 EPS로
        # (에코프로비엠 TTM 6원 대 네이버 111원, 스팩 0096D0 0.2원 대 28원)
        ne = nv.get("eps")
        if ne and row.get("eps") and row["eps"] > 0 and ne > 0 and not (1 / 3 <= row["eps"] / ne <= 3) and row.get("mcap"):
            row["eps"] = ne
            row["pe"] = round(price / ne, 2)
        elif ne and row.get("eps") and row["eps"] < 0 and ne < 0 and not (1 / 3 <= row["eps"] / ne <= 3):
            row["eps"] = ne                                        # 적자 쪽도 같은 기준 (효성화학 -159,710원 대 네이버 -2,860원)
        if not row.get("pe"):
            row["peg"] = None
        elif row.get("epsny") and row["epsny"] >= 1 and row["pe"] <= 1000:
            row["peg"] = round(row["pe"] / row["epsny"], 2)
        # 최근 보고서 기준일 뒤에 상장한 회사(신규 스팩 등)는 자본이 공모 전 금액이라 P/B가 수십 배로 나옴: 상장 뒤 보고서가 나올 때까지 비움
        lab = recent_label.get(c)
        if lab and row.get("ipo") and row.get("pb"):
            end = f"{lab[0]}-" + {"11013": "03-31", "11012": "06-30", "11014": "09-30", "11011": "12-31"}.get(lab[1], "12-31")
            if row["ipo"] > end:
                row["pb"] = None
        out_rows.append([rnd(row[k]) if isinstance(row.get(k), float) else row.get(k) for k in FIELDS])   # metrics는 값이 없는 항목을 빼고 돌려줌
        GSRC.append((c, row["sec"], row["ind"], row.get("mcap")))

    # Yahoo가 일시적으로 시세를 주지 않은 종목(신규 상장 종목에서 404가 잦음)은 직전 공개본의 행을 그대로 둠 (스크리너와 지도에서 빠지지 않게)
    try:
        with open(OUT, encoding="utf-8") as f:
            prev_doc = json.load(f)
        if prev_doc["meta"].get("fields") == FIELDS and (prev_doc["meta"].get("asof") or "") >= (TODAY - dt.timedelta(days=5)).isoformat():
            have = {r_[0] for r_ in out_rows}
            want = {listed[c]["stock"] for c in codes if c not in tech}
            ic = FIELDS.index("chg")
            kept = [list(r_) for r_ in prev_doc["rows"] if r_[0] in want and r_[0] not in have
                    and not (r_[ic] is not None and abs(r_[ic]) > 30.5)]   # 직전 행 자체가 이상치면 유지하지 않음
            ii = FIELDS.index("ipo")
            for r_ in kept:                      # 상장일은 시세와 따로 받으므로 유지 행에도 최신 값
                r_[ii] = r_[ii] or (ALLT.get(r_[0]) or {}).get("first") or naver_first(r_[0])
            out_rows.extend(kept)
            if kept:
                log(f"시세를 받지 못한 {len(want)}곳 중 {len(kept)}곳은 직전 공개본 행 유지: {', '.join(r_[0] for r_ in kept)}")
    except Exception as e:
        log(f"직전 공개본 확인 실패: {e}")
    # 최근 보고서 이름 (가장 많은 회사가 쓰는 것)
    cnt = {}
    for c, (y, rc, label) in recent_label.items():
        cnt[label] = cnt.get(label, 0) + 1
    now = dt.datetime.now(KST)
    # 장중(평일 9시~15시 30분)에 만든 데이터면 종가가 아니라 그 시각의 시세임을 표시
    intraday = now.weekday() < 5 and dt.time(9, 0) <= now.time() < dt.time(15, 40) and asof == now.date().isoformat()
    meta = {"updated": now.isoformat(timespec="minutes"), "fy": fy, "asof": asof, "intraday": intraday,
            "recent": max(cnt, key=cnt.get) if cnt else None, "fx": fx, "count": len(out_rows), "fields": FIELDS}
    os.makedirs("docs", exist_ok=True)
    # 새벽 전체 갱신 때 Yahoo 일봉이 하루~사흘 늦게 오는 일이 잦아(12/19, 12/22, 12/23 확인) 이미 공개한 시세보다
    # 오래된 시세로 덮어쓰지 않음. DART 캐시는 위에서 이미 저장했으므로 다음 시세 갱신(price) 때 함께 반영됨
    try:
        with open(OUT, encoding="utf-8") as f:
            old_asof = json.load(f).get("meta", {}).get("asof")
    except Exception:
        old_asof = None
    if not PRICE_ONLY and asof and old_asof and asof < old_asof:
        log(f"시세 기준일 {asof}이 공개된 {old_asof}보다 오래되어 {OUT}과 업종 시계열을 그대로 둠 (캐시만 갱신)")
        return
    try:
        group_history(bench.get("Y"))
    except Exception as e:
        log(f"업종 성과 시계열 실패: {e}")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "rows": out_rows}, f, ensure_ascii=False, separators=(",", ":"))
    log(f"저장 {OUT}: {len(out_rows)}종목, DART 호출 {_calls}건")
    log(f"EPS 부호 보정 {eps_fix[0]}종목 (4분기 합 EPS와 같은 기간 순이익 부호 불일치)")
    log(f"상장주식수 보정 {shs_fix[0]}종목 (DART 발행주식 총수와 거래소 상장주식수 0.3% 넘게 차이)")
    try:
        import collib
        collib.write_cols("docs/screener.c.json", meta, out_rows)
    except Exception as e:
        log(f"screener.c.json 실패: {e}")
    # 홈 화면용 가벼운 자료 (screener.json의 일부 칸만: 시장 통계, 신호 표, 지도, 신규 상장, 실적 발표)
    try:
        HOME_F = ["t", "name", "ko", "x", "sec", "ind", "mcap", "price", "chg", "vol", "relvol", "hi52", "lo52", "high", "low", "sma50", "sma200",
                  "rsi", "volw", "pat", "i30", "is30", "anu", "and", "nw", "ipo", "mcap_usd", "pw"]       # mcap_usd, pw: 실적, 배당 일정 화면
        ix = [FIELDS.index(k) for k in HOME_F]
        with open("docs/home.json", "w", encoding="utf-8") as f:
            json.dump({"meta": {**meta, "fields": HOME_F}, "rows": [[rr[i] for i in ix] for rr in out_rows]}, f, ensure_ascii=False, separators=(",", ":"))
    except Exception as e:
        log(f"home.json 실패: {e}")
    # 확인용 표본
    for t in ("005930", "000660", "035420", "204620"):
        for rr in out_rows:
            if rr[0] == t:
                log("표본", json.dumps(dict(zip(FIELDS, rr)), ensure_ascii=False)[:900])


if __name__ == "__main__":
    main()
