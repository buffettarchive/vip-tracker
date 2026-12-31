"""
build_stocks.py - 종목별 페이지 (docs/stock/<종목코드>/index.html) 와 시세 묶음 (docs/stock/q/<업종>.json)

구성은 네이버 증권 종목 메인을 따름: 종목명과 시세표, 차트, 오른쪽 투자정보, 기업실적분석(연간 3개년, 분기 6개),
내부자 매수, 5% 운용사 공시, 자사주, 동일업종비교.

- 페이지 본문에는 자주 바뀌지 않는 것만 넣음 (재무, 공시 목록, 회사 정보). 내용이 바뀐 페이지만 다시 씀
- 주가처럼 매시간 바뀌는 값은 업종별 시세 묶음(작은 JSON)에서 브라우저가 채움. 그래서 시세가 바뀌어도 2,500여 개 페이지를 다시 쓰지 않음
- 재무 수치는 DART 공시 그대로만 씀. 4분기처럼 따로 공시되지 않는 값은 만들지 않음

입력: docs/screener.json, screener_cache/*, docs/insider.json, docs/data.json, docs/archive.json, docs/buyback.json, docs/i18n_en.json
"""
import listslug
import os, re, json, html, datetime as dt
import glob
from build_i18n import roman_person, roman_entity
import stmtlib
from urllib.parse import quote
import peerlib
from build_shell import ADS_HEAD
import build_shell

SITE = "https://koreanstocks.net"
OUT_DIR = "docs/stock"
Q_DIR = "docs/stock/q"
CACHE = "screener_cache"
KST = dt.timezone(dt.timedelta(hours=9))
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MON3 = [m[:3] for m in MONTHS]

# 대시보드(docs/dashboard.html)와 같은 영문 표기
FIRM_EN = {"브이아이피자산운용": "VIP Asset Management", "얼라인파트너스자산운용": "Align Partners", "라이프자산운용": "Life Asset Management",
           "에셋플러스자산운용": "Asset Plus", "트러스톤자산운용": "Truston Asset Management", "피델리티": "Fidelity", "미리캐피탈": "Miri Capital",
           "Miri": "Miri Capital", "Dalton": "Dalton Investments", "Asset Value Investors": "Asset Value Investors", "Palliser": "Palliser Capital",
           "Flashlight": "Flashlight Capital Partners", "Terton": "Terton Capital", "Safkhet": "Safkhet Capital"}
ROLE_EN = [("대표이사 회장", "Chairman and CEO"), ("대표이사 사장", "President and CEO"), ("대표이사", "CEO"), ("부회장", "Vice Chairman"),
           ("회장", "Chairman"), ("사장", "President"), ("부사장", "Executive Vice President"), ("전무이사", "Senior Managing Director"),
           ("전무", "Senior Managing Director"), ("상무이사", "Managing Director"), ("상무대우", "Managing Director"), ("상무", "Managing Director"),
           ("사내이사", "Inside Director"), ("사외이사", "Independent Director"), ("기타비상무이사", "Non-Executive Director"),
           ("등기임원", "Registered Officer"), ("비등기임원", "Unregistered Officer"), ("이사", "Director")]
HOLDER_EN = {"10%이상주주": "10%+ shareholder", "사실상지배주주": "Controlling shareholder"}
KIND_EN = {"매수": "Added", "매수(신규)": "New stake", "매도": "Trimmed", "기타": "Other change"}
METHOD_EN = {"장내매수": "Open market", "장외매수": "Off market", "시간외매매": "After hours"}
FYE = {f"{i:02d}": MONTHS[i - 1] for i in range(1, 13)}

# 시세 묶음에 넣는 값 (stock.js가 이름으로 읽음)
QF = ["t", "name", "x", "price", "chg", "prev", "open", "high", "low", "vol", "avgvol", "mcap", "mcap_usd", "rank",
      "pe", "pb", "ps", "dy", "roe", "roa", "om", "nm", "cur", "le", "sg", "nig", "sg3", "sg_ytd", "opg_ytd",
      "sales", "op", "ni", "eq", "fs", "shs", "tsy", "hold", "i30", "i90", "ish90",
      "h52", "l52", "hi52", "lo52", "beta", "atr", "volw", "volm", "rsi", "relvol", "sma20", "sma50", "sma200", "gap", "open_chg",
      "pw", "pm", "pq", "ph", "py", "pytd", "p3y", "p5y", "eps", "epsg", "sq", "oq", "nq", "dg1", "pay", "qr", "flt", "tgt", "rec", "nan", "ed"]


CJ = {}
CONS, FILINGS = {}, {}
ORG_EN = {"키움증권":"Kiwoom Securities","미래에셋증권":"Mirae Asset Securities","삼성증권":"Samsung Securities","NH투자증권":"NH Investment & Securities","한국투자증권":"Korea Investment & Securities",
    "KB증권":"KB Securities","신한투자증권":"Shinhan Securities","하나증권":"Hana Securities","대신증권":"Daishin Securities","메리츠증권":"Meritz Securities","유안타증권":"Yuanta Securities Korea",
    "교보증권":"Kyobo Securities","하이투자증권":"Hi Investment & Securities","LS증권":"LS Securities","이베스트투자증권":"eBest Investment & Securities","유진투자증권":"Eugene Investment & Securities",
    "DB금융투자":"DB Financial Investment","DB증권":"DB Securities","IBK투자증권":"IBK Securities","한화투자증권":"Hanwha Investment & Securities","SK증권":"SK Securities","현대차증권":"Hyundai Motor Securities",
    "신영증권":"Shinyoung Securities","BNK투자증권":"BNK Securities","상상인증권":"Sangsangin Securities","부국증권":"Bookook Securities","다올투자증권":"Daol Investment & Securities",
    "케이프투자증권":"Cape Investment & Securities","iM증권":"iM Securities","한양증권":"Hanyang Securities","리딩투자증권":"Leading Investment & Securities","흥국증권":"Heungkuk Securities",
    "DS투자증권":"DS Investment & Securities","한국IR협의회":"Korea IR Service","나이스디앤비":"NICE D&B","한국기업데이터":"Korea Enterprise Data","IBK기업은행":"IBK","NH농협":"NH","NICE평가정보":"NICE Information Service"}
RATING_EN = {"매수":"Buy","적극매수":"Strong Buy","강력매수":"Strong Buy","중립":"Hold","보유":"Hold","매도":"Sell","비중확대":"Overweight","비중축소":"Underweight","시장수익률":"Market Perform","Trading Buy":"Trading Buy",
             "없음":"Not Rated","투자의견없음":"Not Rated","nr":"Not Rated","NR":"Not Rated","N/A":"Not Rated",
             "MarketPerform":"Market Perform","marketperform":"Market Perform","OutPerform":"Outperform","UnderPerform":"Underperform","StrongBuy":"Strong Buy"}


def filer_en(who):
    """공시 제출인 영문: 사람은 영문 이름 사전이나 로마자, 회사는 상장사 영문명, 그 밖은 원문"""
    who = (who or "").strip()
    if re.fullmatch(r"[가-힣]{2,4}", who):
        return EN.get("names", {}).get(who) or roman_person(who)
    k = re.sub(r"\s+|㈜|\(주\)|주식회사", "", who)
    return KO2EN.get(k) or {"유가증권시장본부": "KRX KOSPI Market Division", "코스닥시장본부": "KRX KOSDAQ Market Division"}.get(k) or who


def org_en(x):
    x = (x or "").strip()
    v = ORG_EN.get(x) or ORG_EN.get(x.replace(" ", "")) or ENTITY_EN.get(x)
    if v:
        return v
    # 사전에 없는 국내 기관은 로마자 (영어판에 한글을 내지 않음)
    return roman_entity(re.sub(r"\s+", "", x)) if re.search(r"[가-힣]", x) else x


def rating_en(x):
    x = (x or "").strip()
    return RATING_EN.get(x, x) or "-"


def load(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def write_if_changed(path, text):
    try:
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return False
    except FileNotFoundError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return True


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "other").lower()).strip("-") or "other"


def ymd(d):
    return str(d or "").replace("-", "")[:8]


def date_en(d):
    d = ymd(d)
    if len(d) != 8:
        return ""
    return f"{int(d[6:8])} {MON3[int(d[4:6]) - 1]} {d[:4]}"


def n0(x):
    try:
        return f"{float(str(x).replace(',', '')):,.0f}"
    except Exception:
        return ""


def pct(x):
    try:
        return f"{float(x):.2f}%"
    except Exception:
        return ""


def bn(x):
    """원 → 십억 원 (소수 1자리)"""
    return "" if x is None else f"{x / 1e9:,.1f}"


def krw_words(x):
    if x is None:
        return ""
    a = abs(x)
    if a >= 1e12:
        return f"KRW {x / 1e12:,.1f} trillion"
    if a >= 1e9:
        return f"KRW {x / 1e9:,.1f} billion"
    return f"KRW {x / 1e6:,.0f} million"


# ── 재무: DART 다중회사 주요계정 캐시 ─────────────────────────────
def pick(fin):
    """연결 우선, 없으면 별도. 원화가 아닌 재무(달러 보고 회사)는 쓰지 않음"""
    if not fin or fin.get("_empty"):
        return None, None
    for fs in ("CFS", "OFS"):
        d = fin.get(fs)
        if d and any(k in d for k in ("sales", "op", "ni", "equity")):
            if d.get("_cur") and d["_cur"] != "KRW":
                return None, None
            return d, fs
    return None, None


def report(c, year, rcode):
    """새 캐시(fin3, 통화 기록) 우선, 없으면 옛 캐시(fin)"""
    for pre in ("fin3", "fin"):
        d = FIN.get(f"{pre}_{year}_{rcode}", {}).get(c)
        if d and not d.get("_empty"):
            return d
    return None


RC = {1: "11013", 2: "11012", 3: "11014"}


def cache_json(name):
    if name not in CJ:
        CJ[name] = load(f"{CACHE}/{name}.json", {}) or {}
    return CJ[name]


def financial_table(c, fy, acc):
    """증권사(네이버 증권, FnGuide) 실적표 방식: 연간 3개년과 최근 6개 분기.
    4분기는 사업보고서 연간 값에서 3분기 누적을 빼서 구함(증권사 방식). 분기 ROE는 연환산, 분기 PER은 최근 4개 분기 EPS 합 기준"""
    a, afs = pick(report(c, fy, "11011"))
    if not a:
        return None
    dec = acc in ("12", None, "")
    def g(d, k, f):
        return ((d or {}).get(k) or {}).get(f)
    def side(raw):
        q = (raw or {}).get(afs) if raw else None
        return None if (q and q.get("_cur") and q["_cur"] != "KRW") else q
    full = lambda y, rc: cache_json(f"full_{y}_{rc}").get(c)
    shares = lambda y, rc: cache_json(f"shares_{y}_{rc}").get(c) or {}
    mc = cache_json("mclose").get(c) or {}
    div = cache_json(f"div2_{fy}_11011").get(c) or {}
    def sub(x, y):
        return x - y if (x is not None and y is not None) else None
    def nshares(sh):
        i, t = sh.get("issued"), sh.get("treasury") or 0
        return (i - t) if i else None

    # 연간
    cols = []
    fa = full(fy, "11011") or {}
    for k, (f, y) in enumerate((("bf", fy - 2), ("fr", fy - 1), ("th", fy))):
        d = {x: g(a, x, f) for x in ("sales", "op", "ni", "equity", "liab", "assets", "ca", "cl")}
        for x in ("inv", "cap", "csur", "re", "eq_own", "ni_own", "eps"):
            d[x] = g(fa, x, f)
        d["_full"] = bool(fa)
        # 기초 지배지분(평균 ROE용): 전년 말
        d["eq_own0"] = g(fa, "eq_own", {"th": "fr", "fr": "bf"}.get(f)) if f != "bf" else None
        d["eq0"] = g(a, "equity", {"th": "fr", "fr": "bf"}.get(f)) if f != "bf" else None
        d["shs"] = nshares(shares(y, "11011"))
        d["px"] = mc.get(f"{y}-12") if dec else None
        d["dps"], d["yld"], d["pay"] = [(div.get(x) or [None] * 3)[2 - k] for x in ("dps", "yld", "pay")]
        d["eps_ttm"] = d["eps"]
        cols.append({"label": f"FY{y}", "kind": "y", "d": d})

    # 분기: (연도, 분기) 최근 6개
    lab = (lambda y, q: f"Q{q} {y}") if dec else (lambda y, q: f"Q{q} FY{str(y)[2:]}")
    qd = {}
    for y in (fy, fy + 1):
        for q in (1, 2, 3):
            m = side(report(c, y, RC[q]))
            fl = full(y, RC[q]) or {}
            if not m or g(m, "sales", "th") is None:
                continue
            d = {x: g(m, x, "th") for x in ("sales", "op", "ni", "equity", "liab", "ca", "cl")}
            d["cum"] = {x: (g(m, x, "th_add") if q > 1 else g(m, x, "th")) for x in ("sales", "op", "ni")}
            d["cum_prev"] = {x: (g(m, x, "fr_add") if q > 1 else g(m, x, "fr")) for x in ("sales", "op", "ni")}
            for x in ("inv", "cap", "csur", "re", "eq_own", "ni_own", "eps"):
                d[x] = g(fl, x, "th")
            d["_full"] = bool(fl)
            for x in ("ni_own", "eps"):
                d["cum_" + x] = g(fl, x, "th_add") if q > 1 else g(fl, x, "th")
                d["cumprev_" + x] = g(fl, x, "fr_add") if q > 1 else g(fl, x, "fr_q") if g(fl, x, "fr_q") is not None else g(fl, x, "fr")
            d["shs"] = nshares(shares(y, RC[q]))
            qd[(y, q)] = d
    # 지난해 분기 보고서가 없으면 올해 보고서의 전년 동기(손익만)
    for q in (1, 2, 3):
        if (fy, q) not in qd and (fy + 1, q) in qd:
            m = side(report(c, fy + 1, RC[q])) or {}
            fl = full(fy + 1, RC[q]) or {}
            d = {x: g(m, x, "fr") for x in ("sales", "op", "ni")}
            d["eps"] = g(fl, "eps", "fr_q") if g(fl, "eps", "fr_q") is not None else g(fl, "eps", "fr")
            d["ni_own"] = g(fl, "ni_own", "fr_q") if g(fl, "ni_own", "fr_q") is not None else g(fl, "ni_own", "fr")
            d["cum"] = qd[(fy + 1, q)]["cum_prev"]
            d["cum_eps"] = qd[(fy + 1, q)].get("cumprev_eps")
            d["cum_ni_own"] = qd[(fy + 1, q)].get("cumprev_ni_own")
            qd[(fy, q)] = d
    # 4분기 = 연간 - 3분기 누적
    y3 = qd.get((fy, 3))
    if y3:
        ya = cols[2]["d"]
        d = {x: sub(ya.get(x), (y3.get("cum") or {}).get(x)) for x in ("sales", "op", "ni")}
        d["eps"] = sub(ya.get("eps"), y3.get("cum_eps"))
        d["ni_own"] = sub(ya.get("ni_own"), y3.get("cum_ni_own"))
        for x in ("equity", "liab", "ca", "cl", "inv", "cap", "csur", "re", "eq_own", "shs", "_full"):
            d[x] = ya.get(x)
        qd[(fy, 4)] = d
    order = [(fy, 1), (fy, 2), (fy, 3), (fy, 4), (fy + 1, 1), (fy + 1, 2), (fy + 1, 3)]
    have = [k for k in order if k in qd and qd[k].get("sales") is not None]
    last6 = have[-6:]
    eps_fy = {fy: cols[2]["d"].get("eps"), fy - 1: cols[1]["d"].get("eps")}
    prev_key = None
    for k in order:
        if k not in qd:
            prev_key = None
            continue
        d = qd[k]
        y, q = k
        # 기초 지배지분: 직전 분기 말 (1분기는 전년 말)
        if q == 1:
            d["eq_own0"] = cols[2]["d"].get("eq_own") if y == fy + 1 else cols[1]["d"].get("eq_own")
            d["eq0"] = cols[2]["d"].get("equity") if y == fy + 1 else cols[1]["d"].get("equity")
        elif prev_key and prev_key in qd:
            d["eq_own0"], d["eq0"] = qd[prev_key].get("eq_own"), qd[prev_key].get("equity")
        # 최근 4개 분기 EPS 합 = 직전 사업연도 EPS - 직전 연도 같은 기간 누적 + 올해 누적
        if q == 4:
            d["eps_ttm"] = eps_fy.get(y)
        else:
            cur, prev = d.get("cum_eps"), (qd.get((y, q)) or {}).get("cumprev_eps")
            if prev is None and y == fy + 1 and (fy, q) in qd:
                prev = qd[(fy, q)].get("cum_eps")
            d["eps_ttm"] = (eps_fy.get(y - 1) - prev + cur) if None not in (eps_fy.get(y - 1), prev, cur) else None
        d["px"] = mc.get(f"{y}-{3 * q:02d}") if dec else None
        d["annual"] = 4
        prev_key = k
    for k in last6:
        cols.append({"label": lab(*k), "kind": "q", "d": qd[k]})
    for col in cols:
        col["d"]["_fs"] = afs
        # 전체 재무제표를 받았는데 재고자산 계정이 없으면 재고가 없는 회사 (금융, 서비스업 등): 당좌비율 = 유동비율
        col["d"]["_noinv"] = col["d"].get("inv") is None and bool(col["d"].get("_full"))
    return {"cols": cols, "fs": afs, "fy": fy}


def ratio(x, y, mul=100):
    return x / y * mul if (x is not None and y) else None


def avg(a, b):
    return (a + b) / 2 if (a is not None and b is not None) else a


def metrics(d):
    """증권사 실적표 지표 (네이버 증권 기업실적분석 항목 순서)"""
    # 연결재무제표 회사는 지배주주 지분과 순이익으로만 (별도재무제표 회사는 전체가 곧 지배주주 몫)
    sep = d.get("_fs") == "OFS"
    eq_own = d.get("eq_own") if d.get("eq_own") is not None else (d.get("equity") if sep else None)
    eq_own0 = d.get("eq_own0") if d.get("eq_own0") is not None else (d.get("eq0") if sep else None)
    ni_own = d.get("ni_own") if d.get("ni_own") is not None else (d.get("ni") if sep else None)
    roe_base = avg(eq_own, eq_own0)
    roe = ratio(ni_own * d.get("annual", 1), roe_base) if (ni_own is not None and roe_base and roe_base > 0) else None
    bps = eq_own / d["shs"] if (eq_own is not None and d.get("shs")) else None
    eps = d.get("eps")
    px = d.get("px")
    ttm = d.get("eps_ttm")
    return {
        "sales": d.get("sales"), "op": d.get("op"), "ni": d.get("ni"), "ni_own": d.get("ni_own"),
        "om": ratio(d.get("op"), d.get("sales")) if (d.get("sales") or 0) > 0 else None,
        "nm": ratio(d.get("ni"), d.get("sales")) if (d.get("sales") or 0) > 0 else None,
        "roe": roe,
        "de": ratio(d.get("liab"), d.get("equity")) if (d.get("equity") or 0) > 0 else None,
        "qr": ratio(sub2(d.get("ca"), d.get("inv")), d.get("cl")) if (d.get("ca") is not None and (d.get("inv") is not None or d.get("_noinv"))) else None,
        "rr": ratio((d.get("csur") or 0) + (d.get("re") or 0), d.get("cap")) if (d.get("cap") and (d.get("csur") is not None or d.get("re") is not None)) else None,
        "eps": eps, "per": (px / ttm if (px and ttm and ttm > 0) else ("N/A" if (px and ttm is not None and ttm <= 0) else None)),
        "bps": bps, "pbr": (px / bps if (px and bps and bps > 0) else None),
        "dps": d.get("dps"), "yld": d.get("yld"), "pay": d.get("pay"),
    }


def sub2(x, y):
    return x - y if (x is not None and y is not None) else None


def fin_html(ft, *_):
    if not ft:
        return '<p class="empty">No annual financial statements yet.</p>'
    cols = ft["cols"]
    ny = sum(1 for c in cols if c["kind"] == "y")
    nq = len(cols) - ny
    M = [metrics(c["d"]) for c in cols]
    last_q = len(cols) - 1 if nq else None
    rows = [
        ("Revenue", "sales", "bn", "key"), ("Operating profit", "op", "bn", "key"), ("Net income", "ni", "bn", "key"),
        ("Net income to owners of the parent", "ni_own", "bn", ""),
        ("Operating margin (%)", "om", "p1", "grp"), ("Net margin (%)", "nm", "p1", ""), ("Return on equity (%)", "roe", "p1", ""),
        ("Debt to equity (%)", "de", "p1", "grp"), ("Quick ratio (%)", "qr", "p1", ""), ("Reserve ratio (%)", "rr", "p1", ""),
        ("EPS (KRW)", "eps", "won", "grp"), ("P/E (x)", "per", "x", ""), ("BPS (KRW)", "bps", "won", ""), ("P/B (x)", "pbr", "x", ""),
        ("Dividend per share (KRW)", "dps", "won", "grp"), ("Dividend yield (%)", "yld", "p2", ""), ("Payout ratio (%)", "pay", "p2", ""),
    ]
    def cls(i, extra=()):
        c = list(extra)
        if i == ny:
            c.append("sep")
        if i == last_q:
            c.append("last")
        return " ".join(c)
    def fmt(v, kind):
        if v is None:
            return ""
        if isinstance(v, str):
            return v
        return {"bn": lambda: bn(v), "p1": lambda: f"{v:,.1f}", "p2": lambda: f"{v:,.2f}", "won": lambda: f"{v:,.0f}", "x": lambda: f"{v:,.2f}"}[kind]()
    h = ['<div class="tw"><table class="fin"><thead><tr><th class="l" rowspan="2">KRW billion</th>',
         f'<th colspan="{ny}" class="grp">Annual</th>']
    if nq:
        h.append(f'<th colspan="{nq}" class="grp sep">Quarterly</th>')
    h.append("</tr><tr>")
    for i, c in enumerate(cols):
        h.append(f'<th class="{cls(i)}">{esc(c["label"])}</th>')
    h.append("</tr></thead><tbody>")
    for name, key, kind, tag in rows:
        vals = [m[key] for m in M]
        if all(v is None for v in vals):
            continue
        # 배당은 사업보고서에만 있으므로 분기 칸은 비움
        h.append(f'<tr class="{tag}"><th class="l" scope="row">{name}</th>')
        for i, v in enumerate(vals):
            q_div = key in ("dps", "yld", "pay") and cols[i]["kind"] == "q"
            txt = "" if q_div else (fmt(v, kind) or "-")
            neg = (not isinstance(v, str)) and v is not None and v < 0
            h.append(f'<td class="{cls(i, ["neg"] if neg else [])}">{txt}</td>')
        h.append("</tr>")
    h.append("</tbody></table></div>")
    return "".join(h)


def fin_chart_data(ft):
    """재무 차트용: 연간과 분기의 매출, 영업이익, 순이익 (원)"""
    if not ft:
        return None
    out = {"y": [], "q": []}
    for c in ft["cols"]:
        d = c["d"]
        if d.get("sales") is None:
            continue
        out[c["kind"]].append({"l": c["label"], "s": d.get("sales"), "o": d.get("op"), "n": d.get("ni")})
    return out if (out["y"] or out["q"]) else None


# ── 공시 목록 ───────────────────────────────────────────────────
METHOD_FV = {"장내매수": "Buy", "장외매수": "Buy, off market", "시간외매매": "Buy, after hours"}


def date_short(d):
    d = ymd(d)
    return f"{MON3[int(d[4:6]) - 1]} {d[6:8]} '{d[2:4]}" if len(d) == 8 else ""


def role_en(x):
    o = (x.get("ofcps") or "").strip()
    if o and o != "-":
        r = EN.get("roles", {}).get(o) or EN.get("roles", {}).get(" " + o)
        if r and r != "-":
            return r
        for k, v in ROLE_EN:
            if k in o:
                return v
    return HOLDER_EN.get(x.get("main_shrholdr"), "Major shareholder")


def person(s):
    return EN.get("names", {}).get(s) or s or ""


def dart(no):
    return f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={no}" if no and not re.fullmatch(r"0+", no) else ""


def link(no, label="Filing"):
    u = dart(no)
    return f'<a href="{u}" target="_blank" rel="noopener">{label}</a>' if u else ""


SHOW = 15


def tr(i):
    return ' class="more"' if i >= SHOW else ""


def more_btn(n, what):
    return f'<button type="button" class="showall" data-n="{n}" data-w="{what}">Show all {n} {what}</button>' if n > SHOW else ""


def insider_html(items):
    if not items:
        return '<p class="empty">No open market purchases by insiders on record.</p>'
    h = ['<div class="tw"><table class="lst cut"><thead><tr><th class="l">Date</th><th class="l">Insider</th><th class="l">Position</th>'
         '<th class="l">Type</th><th>Shares bought</th><th>Stake after</th><th class="l">Filing</th></tr></thead><tbody>']
    for i, x in enumerate(items[:200]):
        hold = pct(x.get("hold_rate")) if (float(x.get("hold_rate") or 0) > 0) else "-"
        h.append(f'<tr{tr(i)}><td class="l">{date_en(x["rcept_dt"])}</td><td class="l">{esc(person(x.get("repror")))}</td><td class="l">{esc(role_en(x))}</td>'
                 f'<td class="l">{METHOD_EN.get(x.get("method"), "")}</td><td>{n0(x.get("irds_cnt"))}</td><td>{hold}</td><td class="l">{link(x.get("rcept_no"))}</td></tr>')
    h.append("</tbody></table></div>")
    return "".join(h) + more_btn(min(len(items), 200), "purchases")


def fund_html(items):
    if not items:
        return '<p class="empty">None of the funds we track has filed a 5% stake report on this company.</p>'
    h = ['<div class="tw"><table class="lst cut"><thead><tr><th class="l">Date</th><th class="l">Fund</th><th class="l">Filing</th>'
         '<th>Stake before</th><th>Stake after</th><th class="l">Filing</th></tr></thead><tbody>']
    for i, x in enumerate(items[:200]):
        f = FIRM_EN.get(x.get("firm"), x.get("firm"))
        h.append(f'<tr{tr(i)}><td class="l">{date_en(x["rcept_dt"])}</td><td class="l">{esc(f)}</td><td class="l">{KIND_EN.get(x.get("kind"), "Stake report")}</td>'
                 f'<td>{pct(x.get("stkrt_prev")) or "-"}</td><td>{pct(x.get("stkrt")) or "-"}</td><td class="l">{link(x.get("rcept_no"))}</td></tr>')
    h.append("</tbody></table></div>")
    return "".join(h) + more_btn(min(len(items), 200), "filings")


def buyback_html(items):
    if not items:
        return '<p class="empty">No share buyback decisions on record.</p>'
    h = ['<div class="tw"><table class="lst cut"><thead><tr><th class="l">Date</th><th class="l">Decision</th><th>Common shares</th>'
         '<th>Amount (KRW billion)</th><th class="l">Purpose</th><th class="l">Filing</th></tr></thead><tbody>']
    for i, x in enumerate(items[:200]):
        kind = {"취득": "Buyback", "소각": "Cancellation"}.get(x.get("type"), "Treasury shares")
        why = EN.get("text", {}).get(x.get("acq_purpose") or "", "") if x.get("acq_purpose") else ""
        amt = bn(x.get("amount_common")) if x.get("amount_common") else "-"
        h.append(f'<tr{tr(i)}><td class="l">{date_en(x["rcept_dt"])}</td><td class="l">{kind}</td><td>{n0(x.get("shares_common")) or "-"}</td>'
                 f'<td>{amt}</td><td class="l why">{esc(why) or "-"}</td><td class="l">{link(x.get("rcept_no")) or ""}</td></tr>')
    h.append("</tbody></table></div>")
    return "".join(h) + more_btn(min(len(items), 200), "decisions")


# ── 페이지 틀: 스크리너 페이지의 머리말, 꼬리말을 그대로 가져와 절대 경로로 ───────────────
def shell():
    """머리말과 꼬리말: build_shell.py와 같은 Finviz식 틀 (페이지에 <base href="/">를 두므로 상대 주소 그대로)"""
    from build_shell import top, foot
    head = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1440" />
<link rel="icon" href="/favicon.ico" sizes="48x48" />
<meta name="theme-color" content="#353945" />
<meta property="og:type" content="website" />
<meta property="og:site_name" content="koreanstocks" />
<meta property="og:image" content="https://koreanstocks.net/og-image-v2.png" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta property="og:image:alt" content="koreanstocks: Korean stock screener, market map and quotes" />
<meta name="twitter:card" content="summary_large_image" />
<script async src="https://www.googletagmanager.com/gtag/js?id=G-6B17RZ2E78"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  (function(){ try { var m = location.search.match(/[?&]internal=([01])/); if (m) localStorage.setItem("ks_internal", m[1]); window.KS_INTERNAL = localStorage.getItem("ks_internal") === "1"; } catch(e){} })();
  gtag('js', new Date());
  gtag('config', 'G-6B17RZ2E78', window.KS_INTERNAL ? { traffic_type: 'internal' } : (navigator.webdriver || /HeadlessChrome|PhantomJS|Puppeteer|bot|crawl|spider|slurp|Lighthouse/i.test(navigator.userAgent) ? { traffic_type: 'bot' } : {}));
</script>
<base href="/" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&display=swap" />
<link rel="stylesheet" href="fv.css?v=8" />
"""
    header = top("stock", False, "__SELF__")
    return head, header, foot(False)


GOV = {}
XC = {}
HELDBY = {}
EXPCO = set()          # 수출 추적 화면(exports.html)에 있는 종목
CONTRACTS = {}         # 단일판매ㆍ공급계약 공시 (screener_cache/contracts.json, fetch_contracts.py): 종목 -> [계약, 최신순]


def krw_short(v):
    if v is None:
        return "-"
    a = abs(v)
    return f"₩{v / 1e12:,.2f}T" if a >= 1e12 else f"₩{v / 1e9:,.2f}B" if a >= 1e9 else f"₩{v / 1e6:,.0f}M"


HANGUL = re.compile("[\uac00-\ud7a3]")


def contracts_html(t, n=15):
    """공급계약 표: 공시 표의 값 그대로 (금액은 원화, 매출액 대비는 공시가 적은 비율). 기재정정으로 금액이 바뀌면 최초 금액을 hover로"""
    L = CONTRACTS.get(t) or []
    if not L:
        return ""
    today = dt.date.today().isoformat()
    rows = []
    for c in L[:n]:
        # 영어판에 한글을 그대로 내지 않음: 번역 전 계약명은 계약 구분(영문)으로, 상대방은 괄호 안 영문명이 있으면 그것, 없으면 -. 원문은 마우스오버로
        name = c.get("name") or ""
        # 계약명이 없는 공시는 비고 칸이 계약명으로 잡힘 (예: 삼성전자 2025-07-28 테슬라 계약): 계약 구분으로
        if not name or HANGUL.search(name) or (c.get("note") and c.get("name_ko") == c.get("note")) or len(name) > 120:
            name = c.get("type_en") or "Supply contract"
        cp = c.get("cp_en") or c.get("cp") or "-"
        if HANGUL.search(cp):
            m_ = re.search(r"\(([A-Za-z][^()가-힣]*)\)", cp)
            cp = m_.group(1).strip() if m_ else "-"
        if cp in ("-", "") and c.get("defer"):
            cp = f"Undisclosed until {date_short(c['defer'])}"
        if c.get("cancel"):
            st = f'<span class="dn">Cancelled {date_short(c["cancel"]["d"])}</span>'
        elif c.get("end") and c["end"] < today:
            st = "Ended"
        else:
            st = "In force"
        amt = krw_short(c.get("amt")) if c.get("amt") is not None else (f'<span title="Amount withheld in the filing until {date_short(c["defer"])}">Undisclosed</span>' if c.get("defer") else "Undisclosed")
        if c.get("amt0") and c.get("amt") and abs(c["amt0"] - c["amt"]) > 1:
            amt = f'<span title="Initially {krw_short(c["amt0"])}, revised {date_short(c.get("upd") or "")}">{amt}*</span>'
        pct_s = "-" if c.get("pct") is None else format(c["pct"], ",.2f") + "%"
        tip = esc(c.get("name_ko") or "") + (f" | {esc(c.get('cp') or '')}" if c.get("cp") else "")
        rows.append(f'<tr><td>{date_short(c["d"])}</td><td class="ell2" title="{tip}">{esc(name)}</td><td class="ell2">{esc(cp)}</td>'
                    f'<td class="r">{amt}</td><td class="r">{pct_s}</td>'
                    f'<td class="c">{date_short(c.get("start") or "") or "-"}</td><td class="c">{date_short(c.get("end") or "") or "-"}</td><td class="c">{st}</td>'
                    f'<td class="r">{link(c.get("rno_last") or c.get("rno"), date_short(c.get("upd") or c["d"]))}</td></tr>')
    return ('<div class="blk" id="contracts"><table class="st bd ins"><colgroup><col style="width:8%"><col style="width:24%"><col style="width:18%"><col style="width:9%"><col style="width:8%"><col style="width:8%"><col style="width:8%"><col style="width:9%"><col></colgroup>'
            '<thead><tr><th>Supply Contracts</th><th>Contract</th><th>Counterparty</th><th class="r">Amount</th>'
            '<th class="r">% of Sales</th><th class="c">Start</th><th class="c">End</th><th class="c">Status</th><th class="r">Filing</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table></div>")


EXPFIRM = {}
TOP20 = set()
TOP = set()            # 시가총액 상위 100 (제목과 설명문에 야후식 티커 005930.KS, 원화와 달러 가격)           # 기업별 수출 추정 (docs/exports_company.json): 종목 -> (요약, 월별 값)
BIZ = {}
BIZ_EN = {}
LIST_IND = {}   # 업종 -> /list/ 주소 (listslug.py). 종목 머리말 분류 줄이 스크리너 필터(robots 차단) 대신 색인되는 목록 페이지로 연결
LIST_SEC = {}
IDXSET = {}
LOGO = "https://ssl.pstatic.net/imgstock/fn/real/logo/stock/Stock{}.svg"
REL_EN = {"본인": "Self", "최대주주 본인": "Largest shareholder", "최대주주본인": "Largest shareholder", "배우자": "Spouse", "자녀": "Child", "자": "Child", "子": "Child",
          "부": "Father", "모": "Mother", "부친": "Father", "모친": "Mother", "형제": "Sibling", "형제자매": "Sibling", "친인척": "Relative", "특수관계인": "Related party",
          "최대주주의 특수관계인": "Related party", "계열회사": "Affiliate", "계열사": "Affiliate", "계열회사 임원": "Affiliate officer", "임원": "Officer",
          "등기임원": "Registered officer", "미등기임원": "Officer", "재단": "Foundation", "비영리법인": "Non-profit", "최대주주": "Largest shareholder",
          "최대주주의 임원": "Officer", "최대주주의 계열회사": "Affiliate", "자기주식": "Treasury shares", "손자": "Grandchild", "손녀": "Grandchild", "며느리": "Daughter-in-law",
          "사위": "Son-in-law", "처": "Spouse", "남편": "Spouse", "제수": "Relative", "조카": "Nephew or niece", "질녀": "Niece", "외손": "Grandchild", "기타": "Other"}
TITLE_EN = [("미등기임원", "Non-Registered Executive"), ("대표집행임원", "CEO"), ("대표 집행임원", "CEO"), ("집행임원", "Executive Officer"), ("상무보", "Director"),
            ("대표이사 회장", "Chairman and CEO"), ("대표이사 부회장", "Vice Chairman and CEO"), ("대표이사 사장", "President and CEO"), ("대표이사", "CEO"),
            ("명예회장", "Honorary Chairman"), ("부회장", "Vice Chairman"), ("회장", "Chairman"), ("부사장", "EVP"), ("사장", "President"), ("전무", "Senior Managing Director"),
            ("상무", "Managing Director"), ("위촉임원", "Contract Executive"), ("이사회 의장", "Board Chair"), ("사외이사", "Independent Director"), ("독립이사", "Independent Director"),
            ("기타비상무이사", "Non-Executive Director"), ("감사위원", "Audit Committee Member"), ("상근감사", "Statutory Auditor"), ("감사", "Statutory Auditor"),
            ("사내이사", "Executive Director"), ("이사", "Director"), ("고문", "Adviser"), ("연구소장", "Head of R&D"), ("공장장", "Plant Manager"),
            ("본부장", "Division Head"), ("부문장", "Division Head"), ("사업부장", "Division Head"), ("센터장", "Center Head"), ("실장", "Head"), ("그룹장", "Group Head"),
            ("팀장", "Team Head"), ("소장", "Head"), ("담당", "Head"), ("경영리더", "Executive"), ("임원", "Executive"), ("CEO", "CEO"), ("CFO", "CFO"), ("CTO", "CTO")]


# 관계 칸 영문화. 한 글자 키(자, 부, 모, 처)는 정확히 같을 때만 쓴다
# (부분 일치로 쓰면 특수관계자 -> Child, 모회사 -> Mother, 부사장 -> Father 같은 오역이 남)
REL_NONE = {"타인", "없음", "해당사항없음", "관계없음", "해당없음", "무", "무관", "해당무", "해당사항무", "비해당", "제3자"}
REL_EXACT = {"제": "Sibling", "매": "Sibling", "형": "Sibling", "동생": "Sibling", "누나": "Sibling", "오빠": "Sibling", "언니": "Sibling", "남동생": "Sibling", "여동생": "Sibling",
             "형수": "Sister-in-law", "제수": "Sister-in-law", "매부": "Brother-in-law", "매형": "Brother-in-law", "처남": "Brother-in-law", "처제": "Sister-in-law", "처형": "Sister-in-law",
             "숙부": "Uncle", "삼촌": "Uncle", "백부": "Uncle", "고모": "Aunt", "이모": "Aunt", "사촌": "Cousin", "자매": "Sibling", "부부": "Spouse",
             "본인": "Self", "법인": "Corporation", "주주": "Shareholder", "주요주주": "Major shareholder", "직원": "Employee", "임직원": "Employee",
             "직계비속": "Lineal descendant", "직계존속": "Lineal ascendant", "자사주": "Treasury shares", "자기주식": "Treasury shares", "모회사": "Parent company",
             "지배회사": "Parent company", "자회사": "Subsidiary", "종속회사": "Subsidiary", "공동보유자": "Joint holder", "출자자": "Investor", "출자법인": "Investor",
             "대표이사": "CEO", "사내이사": "Executive Director", "등기이사": "Director", "이사": "Director", "감사": "Statutory Auditor", "감사위원": "Audit Committee Member",
             "사외이사": "Independent Director", "독립이사": "Independent Director", "기타비상무이사": "Non-Executive Director",
             "남매": "Sibling", "누이": "Sibling", "가족": "Family", "녀": "Child", "딸": "Child", "아들": "Child", "자(子)": "Child", "손주": "Grandchild", "손": "Grandchild",
             "동서": "In-law", "장모": "In-law", "장인": "In-law", "자부": "Daughter-in-law", "질": "Nephew or niece", "외당질": "Relative", "대주주": "Major shareholder",
             "상무": "Managing Director", "상무이사": "Managing Director", "전무": "Senior Managing Director", "회장": "Chairman", "부사장": "EVP", "사장": "President",
             "상근감사": "Statutory Auditor", "미등기이사": "Officer", "미등기사내이사": "Officer", "관계기업": "Affiliate", "관계법인": "Affiliate", "비상장법인": "Corporation", "특수": "Related party", "매제": "Brother-in-law", "자(姉)": "Sibling", "부(父)": "Father", "동일인": "Self", "관계없음.": "None", "독립(사외)이사": "Independent Director", "지배주주": "Controlling shareholder", "대표자": "Representative", "대표": "Representative"}
REL_PART = [("형제의자녀", "Nephew or niece"), ("손자", "Grandchild"), ("손녀", "Grandchild"), ("출자한회사", "Investee officer"), ("사촌", "Cousin"), ("비등기", "Officer"), ("미등기", "Officer"), ("특수관계", "Related party"), ("특별관계", "Related party"), ("특관자", "Related party"), ("계열회사임원", "Affiliate officer"), ("자회사", "Subsidiary officer"),
            ("계열", "Affiliate"), ("관계회사", "Affiliate"), ("관계사", "Affiliate"), ("공동보유", "Joint holder"), ("출자", "Investee officer"),
            ("혈족", "Relative"), ("인척", "In-law"), ("친족", "Relative"), ("친인척", "Relative"), ("친척", "Relative"), ("배우자", "Spouse"), ("자녀", "Child"),
            ("손자", "Grandchild"), ("손녀", "Grandchild"), ("외손", "Grandchild"), ("며느리", "Daughter-in-law"), ("사위", "Son-in-law"), ("조카", "Nephew or niece"),
            ("부친", "Father"), ("모친", "Mother"), ("형제", "Sibling"), ("재단", "Foundation"), ("비영리", "Non-profit"),
            ("독립이사", "Independent Director"), ("사외이사", "Independent Director"), ("감사위원", "Audit Committee Member"), ("대표이사", "CEO"),
            ("미등기임원", "Officer"), ("등기임원", "Registered officer"), ("임원", "Officer"), ("임직원", "Employee"), ("직원", "Employee"), ("본인", "Self")]


def rel_en(x):
    raw = (x or "").strip()
    s = re.sub(r"\s+", "", raw)
    if not s:
        return "-"
    if s in REL_NONE or s.startswith("해당사항") or s.startswith("해당없"):
        return "None"
    if s in REL_EN:
        return REL_EN[s]
    if s in REL_EXACT:
        return REL_EXACT[s]
    m = re.fullmatch(r"최대주주의?(.+)", s)
    if m:
        t = re.sub(r"\(.*\)$", "", m.group(1))
        v = REL_EXACT.get(t) or REL_EN.get(t)
        if v and v not in ("Largest shareholder", "Self"):
            return v
    if "계열" in s and ("임원" in s or "이사" in s):
        return "Affiliate officer"
    for k, v in REL_PART:
        if k in s:
            return v
    if re.fullmatch(r"[가-힣]{2,4}(녀|자|子|딸|아들)", s):
        return "Child"
    for k, v in REL_EN.items():
        if len(k) >= 2 and k in s:
            return v
    return raw if not re.search(r"[가-힣]", raw) else "-"


def title_en(x):
    x = (x or "").strip()
    for k, v in TITLE_EN:
        if k in x:
            return v
    if re.search(r"[가-힣]", x):
        return "Executive"                 # 임원 표의 직위 칸이므로 사전에 없는 한글 직위는 일반 명칭으로 (원문은 마우스오버)
    return x or "-"


def purpose_en(x):
    """타법인 출자 목적: 공시 원문이 회사마다 달라 낱말로 분류 (원문은 마우스오버)"""
    k = re.sub(r"\s+", "", x or "")
    if not k:
        return "-"
    if not re.search(r"[가-힣]", k):
        return x
    if "경영" in k or "지배" in k:
        return "Control"
    if "종속" in k or "자회사" in k or "계열" in k:
        return "Subsidiary"
    if re.search(r"진출|확장|확대|다각화|신규사업|사업관련|사업협력|협력|제휴|시너지|전략|설립|사업", k):
        return "Business"
    if "투자" in k or "지분" in k or "펀드" in k:
        return "Investment"
    return "Other"


ENT_EN = {"저축은행": "Savings Bank", "은행": "Bank", "증권": "Securities", "손해보험": "General Insurance", "생명보험": "Life Insurance", "생명": "Life Insurance", "보험": "Insurance",
          "캐피탈": "Capital", "카드": "Card", "자산운용": "Asset Management", "투자증권": "Securities", "부동산신탁": "Real Estate Trust", "신탁": "Trust",
          "인베스트먼트": "Investment", "파트너스": "Partners", "홀딩스": "Holdings", "지주": "Holdings", "전자": "Electronics", "건설": "Construction", "화학": "Chemical",
          "제약": "Pharmaceutical", "바이오": "Bio", "에너지": "Energy", "중공업": "Heavy Industries", "물산": "C&T", "상사": "Trading", "통신": "Telecom", "재단": "Foundation", "항공": "Aviation", "장학재단": "Scholarship Foundation", "문화재단": "Cultural Foundation"}
BRAND_EN = {"삼성": "Samsung", "현대": "Hyundai", "국민": "Kookmin", "신한": "Shinhan", "하나": "Hana", "우리": "Woori", "한화": "Hanwha", "롯데": "Lotte", "농협": "NongHyup",
            "미래에셋": "Mirae Asset", "한국투자": "Korea Investment", "교보": "Kyobo", "대신": "Daishin", "키움": "Kiwoom", "기업": "Industrial", "엘지": "LG", "에스케이": "SK",
            "라이프": "Life", "글로벌": "Global", "코리아": "Korea", "한국": "Korea", "테크": "Tech", "솔루션": "Solutions", "시스템": "Systems", "엔터테인먼트": "Entertainment",
            "모빌리티": "Mobility", "인터내셔널": "International", "아시아": "Asia", "디지털": "Digital", "네트웍스": "Networks", "서비스": "Services", "푸드": "Foods", "케미칼": "Chemical"}
_BRAND = re.compile("|".join(sorted(BRAND_EN, key=len, reverse=True)))


def stem_en(stem):
    """회사명 앞부분: 그룹명과 외래어는 영문 표기, 나머지 한글은 로마자. 라틴 문자 묶음과 띄어 씀"""
    out = []
    for tok in re.findall(r"[A-Za-z0-9&.]+|[가-힣]+", stem):
        if re.match(r"[가-힣]", tok):
            parts, i = [], 0
            for m in _BRAND.finditer(tok):
                if m.start() > i:
                    parts.append(roman_entity(tok[i:m.start()]).replace(" ", ""))
                parts.append(BRAND_EN[m.group(0)])
                i = m.end()
            if i < len(tok):
                parts.append(roman_entity(tok[i:]).replace(" ", ""))
            out.extend(parts)
        else:
            out.append(tok)
    return " ".join(out)


ENT_SUFFIX = re.compile("(" + "|".join(sorted(ENT_EN, key=len, reverse=True)) + ")$")


ENTITY_MISS = set()    # 사전에 없어 로마자로 나간 한글 이름 (screener_cache/entity_miss.json)
ENTITY_EN = {}         # screener_cache/entity_en.json (fix_entity_names.py): 기관, 펀드 이름 영문


def who_en(x):
    """사람 이름은 영문 이름 사전이나 로마자, 법인은 상장사 영문명. 둘 다 아니면 한글 그대로"""
    x = re.sub(r"\s*\(주\s*\d+(?:\s*,\s*\d+)*\)", "", (x or "")).strip()      # 사업보고서 각주 표시 (주1), (주2) 제거
    if not x:
        return ""
    if x in ENTITY_EN:
        return ENTITY_EN[x]
    if EN.get("names", {}).get(x):
        return EN["names"][x]
    m_ = ENT_SUFFIX.search(re.sub(r"\s+", "", x))
    if m_ and re.fullmatch(r"[가-힣A-Za-z0-9&]+", re.sub(r"\s+", "", x)) and not EN.get("names", {}).get(x):
        k_ = re.sub(r"\s+|㈜|\(주\)|주식회사", "", x)
        if k_ in KO2EN:
            return KO2EN[k_]
        stem = k_[:m_.start()]
        st_en = KO2EN.get(stem) or stem_en(stem)
        return re.sub(r"\b(\w+) \1\b", r"\1", (st_en + " " + ENT_EN[m_.group(0)]).strip())
    if re.fullmatch(r"[가-힣]{2,4}", x):
        return roman_person(x)
    k = re.sub(r"\s+|㈜|\(주\)|주식회사", "", x)
    if k in KO2EN:
        return KO2EN[k]
    KO2EN_ = globals().get("KO2EN") or {}
    best = max((ko for ko in KO2EN_ if len(ko) >= 3 and k.startswith(ko)), key=len, default=None)
    if best:
        return KO2EN[best]
    if re.search(r"[가-힣]{3,}", x):
        ENTITY_MISS.add(x)
    return roman_entity(x) if "roman_entity" in globals() else x


CEO_TITLE = re.compile(r"(?:\d+\s*인\s*)?(?:(?:각자|공동|단독)\s*)?(?:대표\s*집행\s*임원|대표\s*이사|대표(?=\s|$|,))(?:\s*(?:부회장|회장|사장)(?=\s|$|,))?")


def ceo_names(raw):
    """DART 대표자 칸(이름과 직함이 섞인 글)에서 이름만 영문으로. 하나라도 영문 이름을 정할 수 없으면 빈 목록"""
    if re.search(r"직무대행|권한대행|관재인|관리인|청산인", raw or ""):
        return []
    x = re.sub(r"\(([^()]*)\)", lambda m: "=" + m[1].strip() + "=" if re.search(r"[A-Za-z]{2}", m[1]) and not re.search(r"[가-힣]", m[1]) else ",", raw or "")
    out = []
    for p in re.split(r"[,/·]|(?<=[가-힣])\.", CEO_TITLE.sub(",", x)):
        p = p.strip(" -:")
        if not p:
            continue
        m = re.search(r"=([^=]+)=", p)
        if m:                                       # 괄호 안에 영문 이름이 함께 적힌 경우 그대로
            out.append(m[1])
            continue
        k = re.sub(r"\s+", "", p)
        if not re.search(r"[가-힣]", p):
            out.append(re.sub(r"\s+", " ", p))
        elif EN.get("names", {}).get(p) or re.fullmatch(r"[가-힣]{2,4}", k):
            out.append(who_en(p if EN.get("names", {}).get(p) else k))
        elif k.replace("(주)", "").replace("주식회사", "").endswith(("운용", "신탁", "투자자문")):
            if " " not in who_en(k):                # 회사 영문명을 모르면 소리 나는 대로 적지 않음
                return []
            out.append(who_en(k))
        elif all(re.fullmatch(r"[가-힣]{3}", w) for w in p.split()):      # 이름 둘을 빈칸으로만 나눈 경우
            out += [who_en(w) for w in p.split()]
        else:
            return []
    return out


def gov_html(c, r):
    """지배구조 섹션: 최대주주와 특수관계인, 임원, 소액주주, 타법인 출자 (DART 정기보고서)"""
    g = GOV.get(c) or {}
    if not g.get("holders"):
        return ""
    hs = sorted([h for h in g["holders"] if (h[2] or 0) > 0], key=lambda h: -(h[2] or 0))
    total = g.get("total")
    largest = hs[0] if hs else None
    fam = [h for h in hs if re.fullmatch(r"[가-힣]{2,4}", h[0] or "")]
    tsy = r.get("tsy")
    mino = (g.get("minority") or {}).get("shares_rate")
    kp = [("Largest shareholder group", f'{total:.2f}%' if total is not None else "-", f'{len(hs)} holders'),
          ("Largest single holder", esc(who_en(largest[0])) if largest else "-", f'{largest[2]:.2f}%' if largest and largest[2] is not None else ""),
          ("Treasury shares", f'{tsy:.2f}%' if tsy is not None else "-", "of issued shares"),
          ("Minority shareholders", f'{mino:.2f}%' if mino is not None else "-", "of shares")]
    kp_html = '<div class="kp">' + "".join(f'<div><div class="k">{k}</div><div class="v">{v}<small>{s}</small></div></div>' for k, v, s in kp) + "</div>"
    hrows = "".join(f'<tr><td class="ell2" title="{esc(h[0])}">{esc(who_en(h[0]))}</td><td class="ell2">{esc(rel_en(h[1]))}</td><td class="r">{"" if h[3] is None else f"{h[3]:,.0f}"}</td><td class="r">{"-" if h[2] is None else f"{h[2]:.2f}%"}</td></tr>' for h in hs[:14])
    htab = ('<table class="st bd"><colgroup><col><col style="width:170px"><col style="width:110px"><col style="width:70px"></colgroup>'
            '<thead><tr><th>Largest Shareholder and Related Parties</th><th>Relationship</th><th class="r">Shares</th><th class="r">%</th></tr></thead><tbody>' + hrows + '</tbody></table>')
    ex = g.get("execs") or []
    fam_names = {h[0] for h in fam}
    erows = []
    prev_rel = None
    for e in ex[:16]:
        nm, ttl, reg, fte, duty, rel = e[0], e[1], e[2], e[3], e[4], e[5]
        if re.sub(r"\s+", "", rel or "") in ("상동", "〃", "\"") and prev_rel is not None:
            rel = prev_rel
        prev_rel = rel
        own = " owner family" if nm in fam_names else ""
        erows.append(f'<tr><td class="ell2">{esc(who_en(nm))}{"<small style=color:var(--link)> (holder)</small>" if own else ""}</td><td class="ell2">{esc(title_en(ttl))}</td>'
                     f'<td>{"Board" if "이사" in (reg or "") and "미등기" not in (reg or "") else "Officer"}{", outside" if any(x in (reg or "") for x in ("사외", "독립")) else ""}</td>'
                     f'<td class="ell2">{esc(rel_en(rel))}</td></tr>')
    etab = ('<table class="st bd"><colgroup><col><col style="width:170px"><col style="width:110px"><col style="width:150px"></colgroup>'
            '<thead><tr><th>Directors and Officers</th><th>Title</th><th>Role</th><th>Tie to Largest Holder</th></tr></thead><tbody>' + "".join(erows) + '</tbody></table>') if erows else ""
    inv = sorted([x for x in (g.get("invest") or []) if x[2] is not None], key=lambda x: -(x[3] or 0))[:10]
    itab = ""
    if inv:
        irows = "".join(f'<tr><td class="ell2" title="{esc(x[0])}">{esc(who_en(x[0]))}</td><td class="ell2"><span title="{esc(x[1] or "")}">{esc(purpose_en(x[1]))}</span></td>'
                        f'<td class="r">{x[2]:.2f}%</td><td class="r">{"-" if x[3] is None else f"{x[3] / 1e9:,.1f}"}</td></tr>' for x in inv)
        itab = ('<table class="st bd" style="margin-top:12px"><colgroup><col><col style="width:110px"><col style="width:70px"><col style="width:120px"></colgroup>'
                f'<thead><tr><th>Stakes in Other Companies ({esc(g.get("invest_as_of") or "")})</th><th>Purpose</th><th class="r">Stake</th><th class="r">Book (KRW bn)</th></tr></thead><tbody>' + irows + '</tbody></table>')
    return (f'<div class="blk" id="governance"><div class="ttl2" style="padding:0 0 6px">Ownership and Governance <span style="font-weight:400;color:var(--mut)">'
            f'{esc(g.get("as_of") or "")}</span></div>{kp_html}<div class="gv"><div>{htab}</div><div>{etab}{itab}</div></div></div>')


PROF_COL = ["#2f91ef", "#8f6ef0", "#22b3c2", "#34c062", "#e8892c", "#b65fa3", "#a8915e", "#676f85"]

# 사업 개요 영문 문장 정리: Finviz 회사 소개(Advanced Micro Devices, Inc. engages in ...)처럼 회사를 직접 서술.
# 출처가 무엇을 적지 않았는지만 말하는 문장은 빼고, DART 사업보고서 기반은 The source says that 같은 머리말만 뗌(출처는 블록 아래 한 줄에 표시).
# 한국IR협의회 리포트 기반은 리포트의 견해일 수 있어 머리말을 그대로 둠.
_SRCW = r"(?:source|filing|report|annual report|business report|document)"
_NEG = re.compile(r"^(?:The |This )?" + _SRCW + r"(?: text)?(?: also)? (?:does not|do not|did not|doesn't|gives no|names no|provides no|offers no|includes no|contains no|lists no|has no|discloses no|shows no|mentions no|states no|reports no|is silent)\b", re.I)
_PRE = re.compile(r"^(?:The |This )" + _SRCW + r"(?: also)? (?:says|states|notes|reports|explains|adds|indicates|mentions)(?: that)?,? ", re.I)


_IT = re.compile(r"^It(?: also)? (?:says|states|notes|reports|explains|adds|indicates|mentions)(?: that)?,? ")


def tidy_en(txt, typ):
    if not txt or not isinstance(txt, str):
        return txt
    sents = re.split(r"(?<=[.])\s+(?=[A-Z])", txt.strip())
    out, dropped = [], False
    for i, s in enumerate(sents):
        nxt = sents[i + 1] if i + 1 < len(sents) else ""
        if _NEG.match(s) and (not nxt.startswith("It ") or (typ == "dart" and _IT.match(nxt))):
            dropped = True
            continue
        if typ == "dart":
            m = _PRE.match(s) or (_IT.match(s) if dropped else None)
            if m and len(s) - m.end() > 20:
                rest = s[m.end():]
                if m.group(0).rstrip(", ").endswith(" that"):
                    rest = rest.replace(" and that ", " and ").replace(", and that ", ", and ")
                s = rest[0].upper() + rest[1:]
        out.append(s)
        dropped = False
    return " ".join(out)


STYLE = {}
_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(])")


DART_TAG = {"발행조건확정": "Final Terms", "정정제출요구": "Amendment Requested", "정정명령부과": "Amendment Ordered", "기재정정": "Amended", "첨부정정": "Amended Attachment",
            "첨부추가": "Additional Attachment", "변경등록": "Changed", "연장결정": "Extended", "자회사의 주요경영사항": "Subsidiary"}
KO_WORDS = {"고객": "customers", "의약품": "pharmaceuticals", "제품": "products", "상품": "merchandise", "기타": "other", "원재료": "raw materials", "매출": "sales",
            "수출": "exports", "내수": "domestic", "합계": "total", "계": "total", "용역": "services", "임대": "leasing", "공사": "construction", "브랜드": "brand", "투자": "Investment", "단순투자": "Investment", "일반투자": "Investment", "경영참여": "Control", "경영참가": "Control", "사업관련": "Business", "주식회사": "", "㈜": "", "(주)": ""}
_KO_RUN = re.compile(r"[A-Za-z0-9&.+-]*[가-힣][가-힣A-Za-z0-9&.+-]*")
_KO_PAR = re.compile(r"\s*\((?=[^()]*[가-힣])[^()]*\)")
_KEEP = re.compile(r'<script\b.*?</script>|<style\b.*?</style>|<head>.*?</head>|<(span|td|div|p|a|h1|small)\b[^>]*lang="ko"[^>]*>.*?</\1>', re.S)


def _ord(n):
    n = int(n)
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _ko_word(w):
    k = re.sub(r"\s+", "", w)
    if k in KO_WORDS:
        return KO_WORDS[k]
    if w in ENTITY_EN or k in ENTITY_EN:
        return ENTITY_EN.get(w) or ENTITY_EN[k]
    if k in KO2EN:
        return KO2EN[k]
    nm_ = ((globals().get("EN") or {}).get("names") or {}).get(k)
    if nm_:
        return nm_
    m = re.fullmatch(r"([A-Z])사", k)
    if m:
        return f"Company {m.group(1)}"
    m = re.fullmatch(r"제(\d+)기", k)
    if m:
        return f"{_ord(m.group(1))} fiscal year"
    best = max((ko for ko in KO2EN if len(ko) >= 3 and k.startswith(ko)), key=len, default=None)
    if best:
        return KO2EN[best] + k[len(best):] if not re.search(r"[가-힣]", k[len(best):]) else KO2EN[best]
    # 남은 고유명사: 라틴 문자는 두고 한글 부분만 로마자. 다음 번역(fix_entity_names.py)을 위해 기록
    if len(re.sub(r"[^가-힣]", "", k)) >= 3:
        ENTITY_MISS.add(w.strip())
    return re.sub(r"[가-힣]+", lambda m_: roman_entity(m_.group(0)).replace(" ", ""), k)


def _ko_text(t):
    if not re.search(r"[가-힣]", t):
        return t
    t = re.sub(r"\[([^\]]*[가-힣][^\]]*)\]\s*", lambda m: f"[{DART_TAG[m.group(1)]}] " if m.group(1) in DART_TAG else "", t)
    t = _KO_PAR.sub("", t)
    t = re.sub(r"제\s*(\d+)\s*기", lambda m: f"{_ord(m.group(1))} fiscal year", t)
    t = _KO_RUN.sub(lambda m: _ko_word(m.group(0)), t)
    return re.sub(r"[가-힣]+", "", re.sub(r"  +", " ", t))


# 번역문과 로마자 표기에 남은 한국어 일반명사 (회사 형태, 펀드 형태, 공시 용어)를 영어로
ROM_FIX = [(re.compile(a), b) for a, b in (
    (r"\bDaewon ?[Ss]anup\b", "Daewon San Up"),
    (r"\bHangukgisulsinyongpyeongga\b", "Korea Technology Credit Bureau"),
    (r"\bHanguk Jeongbo Tongsin\b", "Korea Information & Communications"),
    (r"\bYuhangongsa\b", "Co., Ltd."),
    (r"\bM&(?:amp;)?A;A Samotuja Hapjahoesa\b", "M&A Private Equity Fund"),
    (r"\bSamotuja Hapjahoesa\b", "Private Equity Fund"),
    (r"\bPrivate Equity Hapjahoesa\b", "Private Equity Fund"),
    (r" per the filing as of ", " as of "),
    (r"\bDART data show the ", "the "),
    (r"\bThe DART list shows a (cash or stock dividend decision) disclosed on ", r"A \1 was disclosed on "),
    (r"\bDART business reports\b", "business reports"),
    # 원문에 없다는 말 (불필요한 부연): 괄호 메모, 덧붙인 꼬리, 그것만 말하는 짧은 문장
    (r"\s*\((?:unit|units|period|date|year|basis|timing|currency|amount)s? (?:not|is not|was not) (?:stated|given|specified|disclosed)\)", ""),
    (r",? listed alphabetically(?=[.,;])", ""),
    (r",? without naming (?:the )?(?:peers|companies|customers|competitors)(?=[.,;])", ""),
    (r",? though no (?:figure|number|amount|share) is (?:given|disclosed|stated)(?=[.,;])", ""),
    (r"(?:(?<=[.!?] )|^)(?:[A-Z][\w'&,-]*(?: [\w'&,-]+){0,6}) (?:is|are|was|were) not (?:disclosed|stated|specified|given)\.(?: |$)", ""),
    (r"\b(is|are) named as (peers|competitors|a peer|a competitor)\b", r"\1 \2"),
    (r"\b(is|are) cited as\b", r"\1"),
    (r",? though (?:the )?(?:period for this figure|individual split|split|exact figure|figure|amount|period|base period)(?: [\w ]{0,20})? (?:is|are) not (?:specified|stated|disclosed|given)(?=[.,;])", ""),
    (r",\s*(?:base )?period not specified(?:\s*\([^)]{0,120}\))?", ""),
    (r",? and no (?:competitors|peers|customers) are named(?=[.,;])", ""),
    (r",? and [^,.;]{0,60}? (?:is|are) not (?:disclosed|stated|specified)(?: [^,.;]{0,40})?(?=\.)", ""),
    # 숫자 없이 "공개되지 않음, 나오지 않음"만 말하는 문장은 통째로
    (r"(?:(?<=[.!?] )|^)(?=[^.!?]{0,240}\b(?:not (?:disclosed|stated|specified|shown because)|[Nn]o figure is (?:given|available|disclosed)|[Nn]o competitors are named)\b)[^.!?]{1,240}[.!?](?: |$)",
     lambda m: m.group(0) if re.search(r"\d", html.unescape(m.group(0))) else ""),
    (r",? (?:but|though) no (?:figure|number|share) is (?:given|disclosed|stated)(?=[.,;])", ""),
    (r",? without naming (?:any |specific |their |the )?[\w ]{0,30}?(?=[.,;])", ""),
    (r",? with the period not (?:specified|stated)(?=[.,;])", ""),
    (r"(?:(?<=[.!?] )|^)(?:These|The) (?:figures|numbers|shares|estimates) (?:are|were) based on [^.]{0,120}\.(?: |$)", ""),
    (r",? as estimated by the company from customs data[^.,;]{0,60}(?=[.,;])", ""),
    (r"(?:(?<=[.!?] )|^)(?:The )?[Bb]as(?:is|es) (?:include|includes|are|is) [^.]{0,500}\.(?: |$)", ""),
    (r",? (?:based on|from|using) customs data(?=[.,;])", ""),
    (r",? for a period not specified,", ","),
    (r"^\s*Not stated\s*$", "-"),
    (r",? though the basis for that ranking is not disclosed(?=[.,;])", ""),
    (r"\bKCC Jeongbo Telecom\b", "KCC Information & Communication"),
    (r"KRW [\d,]+ million\.\.\. as listed in the order table in units of Eokwon, (KRW [\d,.]+bn)\.", r"\1."),
    (r"\bEneojisinsaneopjeonmuntujasamotuja Trust\b", "Energy New Industry Private Investment Trust"),
    (r"\bSamotuja Trust\b", "Private Investment Trust"),
    (r"\bEkseualpi1Hojohap\b", "XRP No. 1 Fund"),
    (r"\bJe(\d+)Ho\b", r"No. \1"),
    (r"\bJohap\b", "Fund"),
    (r"\bDaehan Haeun Gongsa\b", "Korea Shipping Corporation"),
    (r"\bJutaekgongsa\b", "Korea National Housing Corporation"),
    (r"\bYuhanhoesa Horaijeun\b", "Horizon LLC"),
    (r"\bUri Cheotgeupyeo Sinyongdaechul\b", "Woori First Salary Credit Loan"),
    (r"\bUri Jugeorae\b", "Woori Main Bank"),
    (r"\bSaeopdagakhwa\b", "Business"),
    (r"\bTujamokjeok\b", "Investment"),
    (r"from the KRW 10bnDae range into the several hundred Eokwon range", "from about KRW 10bn to several tens of billions of won"),
)]


def rom_fix(t):
    for a, b in ROM_FIX:
        t = a.sub(b, t)
    return t


def en_only(html_):
    """영어판 페이지의 화면 글자에 한글을 남기지 않음 (lang=ko 표시 칸, 스크립트, 속성값은 그대로).
    한글 괄호 풀이는 지우고, 상장사 이름은 영문명, 제N기는 Nth fiscal year, A사는 Company A, 그 밖의 고유명사는 로마자"""
    keep = []
    def stash(m):
        keep.append(m.group(0))
        return f"\x00{len(keep) - 1}\x00"
    h = _KEEP.sub(stash, html_)
    parts = re.split(r"(<[^>]+>)", h)
    for i in range(0, len(parts), 2):
        parts[i] = rom_fix(_ko_text(parts[i]))
    h = "".join(parts)
    h = re.sub(r"<(li|p)>\s*</\1>", "", h)                 # 위 정리로 비게 된 항목
    return re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], h)


def nodash(s):
    """번역문에 섞인 em dash를 사이트 규칙대로: 숫자 사이는 하이픈, 그 밖은 쉼표"""
    s = re.sub(r"(?<=\d)\s*\u2014\s*(?=\d)", "-", s)
    return re.sub(r"\s*\u2014\s*", ", ", s)


_SRC = r"(?:the (?:source|report|filing|business report|annual report|document))(?! date| period| year| of revenue| technology|s? of )"
_DESRC = [
    (re.compile(r"\b[Tt]he source describes (.+?) as ", re.S), lambda m: m.group(1) + " is "),
    (re.compile(r",? (?:but|and) the source does not [^.;]*"), ""),
    (re.compile(r"\b[Tt]he source(?:&#x27;|')s ([a-z]+ table) "), lambda m: "The " + m.group(1) + " "),
    (re.compile(r"\b[Tt]he source (?:gives|shows) (?:a |an |the )?((?:\d{4}F? )?dividend yield) of\b"), lambda m: "The " + m.group(1) + " is"),
    (re.compile(r"\b[Tt]he source expects (.+?) to\b"), lambda m: m.group(1) + " is expected to"),
    (re.compile(r"\bwhich the source attributes to\b"), "attributed to"),
    (re.compile(r"\bwhich the source puts at\b"), "estimated at"),
    (re.compile(r"\b[Tt]he source (?:also )?(?:says|states|notes|reports|mentions|indicates|explains|adds) (?:that )?"), ""),
    (re.compile(r"\s*\([^()]*\b(?:in|by|from|of) the source(?: text| table| report)?[^()]*\)", re.I), ""),
    (re.compile(r",?\s*(?:with )?(?:business )?details not (?:in|given in|described in|stated in) the source(?: text)?", re.I), ""),
    (re.compile(r"\s*\bper the source(?: table| text)?\b", re.I), ""),
    (re.compile(r"\s*\((?:share )?(?:as stated in|per|according to|from|cover page of) " + _SRC + r"\)", re.I), ""),
    (re.compile(r",?\s*(?:according to|as stated in|as described in|per) " + _SRC + r"(?=[.,;:)]|$)", re.I), ""),
    (re.compile(r"\b(?:,\s*)?(?:which|that) " + _SRC + r" (?:describes|views|calls|presents|cites|lists|characterizes|identifies) (?:it |them )?as\b", re.I), ", described as"),
    (re.compile(r"\b(?:described|presented|cited|listed|characterized|identified|viewed|named) (?:by|in) " + _SRC + r" as\b", re.I), "described as"),
    (re.compile(r"\b" + _SRC + r" (?:says|states|notes|reports|mentions|indicates|explains|adds) (?:that )?", re.I), ""),
    (re.compile(r"\b(?:data )?cited in " + _SRC + r"\b", re.I), "data"),
    (re.compile(r"\bIn " + _SRC + r"(?:&#x27;|')s ", re.I), "In the "),
    (re.compile(r"\b(?:as )?(?:stated|noted|reported|mentioned|shown|described) in " + _SRC + r",?\s*", re.I), ""),
    (re.compile(r"\s*\((?:as stated in|per|according to|from|cover page of) " + _SRC + r"\)", re.I), ""),
    (re.compile(r"\s*\(share as stated in " + _SRC + r"\)", re.I), ""),
]
_SRC_SENT = re.compile(r"(?:(?<=^)|(?<=[.!?] ))(?:[^.]|\.(?=\d))*?\b" + _SRC + r"\b(?:[^.]|\.(?=\d))*\.\s*", re.I)


def desource(t):
    """출처 표현을 낱말 단위로 지움. 숫자는 하나도 바꾸지 않음 (숫자가 달라지면 원문 유지). 숫자 없는 출처 문장(The source does not state...)은 문장째"""
    if not t or not isinstance(t, str):
        return t
    t = re.sub(r"\b(?:the |a |an )?DART (?=(?:filing|disclosure|report|business report|annual report|registration)s?\b)", lambda m: "a " if m.group(0).lower().startswith("a ") else ("the " if m.group(0).lower().startswith("the ") else ""), t)
    t = re.sub(r",?\s*(?:on|in|via|from|to|per) DART(?: data| filings?)?\b", "", t)
    if not re.search(_SRC + r"|KIRS|Korea IR Service", t, re.I):
        return t
    # 출처끼리 숫자가 다르다는 식의 메타 문장은 숫자가 있어도 문장째 (사실이 아니라 자료 품평)
    t = re.sub(r"(?:(?<=^)|(?<=[.!?] ))(?:[^.]|\.(?=\d))*?\b(?:discrepanc|inconsistent|differ slightly|figures differ|labels the period|within the source|in the source|report body|the cover gives|cover page gives|gives two different|gives both|writes the|in one section|own characteri[sz]ation|not defined in the source|cover table)(?:[^.]|\.(?=\d))*\.\s*", "", t, flags=re.I).strip()
    if not t:
        return ""
    # 리포트 출처 꼬리(per a 2024 KIRS report)는 연도 숫자가 있어도 지움 (사실이 아니라 출처)
    t = re.sub(r",?\s*(?:per|according to|from|in|based on) (?:a |an |the )?(?:\d{4} )?(?:KIRS|Korea IR Service)(?: research)? report(?: (?:of|dated|from) [A-Z]?[a-z]* ?\d{0,4})?", "", t, flags=re.I)
    x = t
    for rx, rp in _DESRC:
        x = rx.sub(rp, x)
    x = _SRC_SENT.sub(lambda m: "" if not re.search(r"\d", m.group(0)) else m.group(0), x)
    x = re.sub(r"\s{2,}", " ", x).replace(" ,", ",").replace(" .", ".").strip()
    x = re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), x)
    num = lambda s_: sorted(x_.rstrip(".,") for x_ in re.findall(r"\d[\d,.]*", s_))
    return x if x and num(x) == num(t) else t


# 규칙으로 바꾸기 어려운 문장은 손으로 다시 씀 (숫자는 그대로, 자료 품평 문장은 뺌)
SENT_FIX = {
    "The source shows smart card sales as entirely domestic in 2023, 2024 and 2025, with no export sales recorded for that product.": "Smart card sales were entirely domestic in 2023, 2024 and 2025, with no export sales recorded for that product.",
    "The report also includes a 2025 Q3 cumulative revenue split by business unit, but the source text does not clearly link each percentage to its category, so those figures are not given here.": "",
    "The source gives no market share or industry ranking for the company.": "",
    "It names Upstage as the competitor that the Document AI product aims to surpass.": "Upstage is the competitor that the Document AI product aims to surpass.",
    "The source names Upstage as a competitor that the Document AI product must surpass, which indicates competition in document AI.": "Upstage is a competitor that the Document AI product must surpass.",
    " according to the report text.": ".",
    "The report's financial table shows the same item as KRW -5.8bn, and attributes": "The financial table shows the same item as KRW -5.8bn and attributes",
    "The source lists order backlog as of the report date:": "Order backlog as of the report date:",
    "The source gives the pharmaceutical figure as 9.946, but the stated 23.04% matches 9,946mn of total sales.": "",
    ", so the candidate identity is inconsistent within the source": "",
    "For 300mm tools, the source names AMAT, ASML, LAM, TEL and PSK as OEMs,": "For 300mm tools, the OEMs are AMAT, ASML, LAM, TEL and PSK,",
    "The source shows a FY2025 share of 8.59% for convenience foods, but this does not add up to 100% with the other two shares (59.13% and 5.72%), so readers should check the RMB amounts alongside the percentages.": "Convenience foods were 8.59% of FY2025 sales.",
    "The source names 자이언트스텝 and 덱스터 as peers in the same VFX and digital content market and does not give a market share or rank for M83.": "자이언트스텝 and 덱스터 are peers in the same VFX and digital content market.",
}


def eok(t):
    """원문 금액 단위(억원, 조, 십억원, 백만원)가 그대로 나온 값을 KRW 표기로. 로마자로 바뀐 것(Eokwon, Jo)도.
    1억원 = KRW 0.1bn, 1조 = KRW 1,000bn. 뒤에 KRW 값이 괄호로 이미 있으면 괄호 값만 남김"""
    if not t or not re.search(r"억|조|원|[Ee]okwon|Jo\b|[Mm]anwon|Cheonwon", t):
        return t
    U = r"(?:십억\s?원|백만\s?원|천\s?원|억\s?원|만\s?원|Sipeokwon|Baekmanwon|Cheonwon|Eokwon|Manwon)"
    num = r"-?\d[\d,]*(?:\.\d+)?"
    # 1조 5,821억원, 1Jo 5,821Eokwon
    amt = rf"(?:KRW\s)?(?:{num}\s?(?:조|Jo)(?:\s?{num}\s?(?:억\s?원|Eokwon))?|{num}\s?{U})"
    t = re.sub(rf"{amt}\s*\((KRW [^)]+)\)", lambda m: m.group(1), t)
    def val(m):
        s_ = m.group(0)
        neg = s_.strip().startswith("-") or s_.strip().startswith("KRW -")
        nums = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", s_)]
        if re.search(r"조|Jo\b", s_):
            bn = nums[0] * 1000 + (nums[1] / 10 if len(nums) > 1 else 0)
        elif re.search(r"십억|Sipeok", s_):
            bn = nums[0]
        elif re.search(r"백만|Baekman", s_):
            bn = nums[0] / 1000
        elif re.search(r"천\s?원|Cheonwon", s_):
            bn = nums[0] / 1e6
        elif re.search(r"만\s?원|Manwon", s_):
            bn = nums[0] / 1e5
        else:
            bn = nums[0] / 10
        bn = -bn if neg else bn
        if abs(bn) >= 1000:
            x = f"{bn / 1000:,.4f}".rstrip("0").rstrip(".")
            return f"KRW {x}tn"
        if abs(bn) < 1:
            x = f"{bn * 1000:,.2f}".rstrip("0").rstrip(".")
            return f"KRW {x}mn"
        x = f"{bn:,.2f}".rstrip("0").rstrip(".")
        return f"KRW {x}bn"
    return re.sub(amt, val, t)


def restyle(t):
    """출처를 가리키는 표현이 있는 문단을 fix_profile_style.py가 고친 문단으로 (표에 없으면 그대로), 그래도 남은 출처 표현은 desource로"""
    if not t or not isinstance(t, str):
        return t
    x = eok(STYLE.get(t, t))
    for a, b in SENT_FIX.items():
        if a in x:
            x = re.sub(r"\s{2,}", " ", x.replace(a, b)).strip()
    return desource(x)


def lead_name(p, name, ko):
    """프로필 첫 문장이 영문 회사명으로 시작하게 (검색어 cube entertainment stock 같은 영문 통칭이 첫 문장에 보이게).
    'The company ...'는 회사명으로, 한글 회사명으로 시작하면 영문명으로 바꾸고, 첫 문장에 영문명이 없으면 '회사명 (한글명)' 문장을 앞에 둠"""
    first = re.split(r"(?<=[.!?])\s", p.strip(), maxsplit=1)[0]
    if name.lower() in first.lower():
        return p
    m = re.match(r"^(The company|The Company|The group|This company)\b", p)
    if m:
        return name + p[m.end():]
    if ko and p.startswith(ko):
        return name + p[len(ko):]
    return f"{name} ({ko}). {p}" if ko else f"{name}. {p}"


def profile_html(t, name, ko, prof, notes, lang="en"):
    """기업 프로필 (한국IR협의회 리포트나 DART 사업보고서를 바탕으로 다시 쓴 요약)과 작성자 메모"""
    out = []
    if notes and notes.get(lang):
        out.append(f'<div class="nt"><div class="ttl2" style="padding:0 0 4px">Analyst Notes</div>{"".join(f"<p>{esc(desource(eok(x)) if lang == 'en' else x)}</p>" for x in notes[lang] if x)}'
                   f'<div class="by">{esc(notes.get("author") or "koreanstocks")}, {esc(notes.get("date") or "")}</div></div>')
    if not prof:
        return "".join(out)
    typ = (prof.get("source") or {}).get("type")
    L = lambda o: ((restyle(tidy_en(o.get(lang), typ)) if lang == "en" else o.get(lang)) if isinstance(o, dict) else None)
    b = ['<div class="bp">']
    if L(prof.get("tagline")):
        b.append(f'<div class="tag">{esc(L(prof["tagline"]))}</div>')
    ov = [x for x in ((restyle(tidy_en(x, typ)) for x in (prof.get("overview") or {}).get(lang) or []) if lang == "en" else ((prof.get("overview") or {}).get(lang) or [])) if x]
    if lang == "en" and ov:
        ov[0] = lead_name(ov[0], name, ko)
    b.append('<div class="cols"><div>')
    b.append("".join(f"<p>{esc(x)}</p>" for x in ov))
    if prof.get("products"):
        b.append("<h3>Products and Services</h3><ul>" + "".join(f"<li>{esc(L(x))}</li>" for x in prof["products"] if L(x)) + "</ul>")
    b.append("</div><div>")
    seg = prof.get("segments")
    if seg and seg.get("items"):
        items = sorted(seg["items"], key=lambda x: -(x.get("pct") or 0))
        b.append(f'<h3>Revenue Mix, {esc(L(seg.get("basis")) or "")}</h3><div class="mix">' + "".join(
            f'<i style="width:{x["pct"]}%;background:{PROF_COL[i % len(PROF_COL)]}" title="{esc(L(x))} {x["pct"]}%"></i>' for i, x in enumerate(items)) + '</div><div class="mixl">' +
                 "".join(f'<span><b style="background:{PROF_COL[i % len(PROF_COL)]}"></b>{esc(L(x))} {x["pct"]:g}%</span>' for i, x in enumerate(items)) + "</div>")
    for key, head in (("customers", "Customers"), ("competition", "Market Position and Competitors"), ("governance", "Shareholders and Capital Policy")):
        if L(prof.get(key)):
            b.append(f"<h3>{head}</h3><p>{esc(L(prof[key]))}</p>")
    if prof.get("points"):
        b.append("<h3>Highlights</h3><ul>" + "".join(f"<li>{esc(L(x))}</li>" for x in prof["points"] if L(x)) + "</ul>")
    if prof.get("risks"):
        b.append("<h3>Risks</h3><ul>" + "".join(f"<li>{esc(L(x))}</li>" for x in prof["risks"] if L(x)) + "</ul>")
    if prof.get("milestones"):
        b.append("<h3>Milestones</h3><ul>" + "".join(f'<li><b>{esc(str(x.get("year") or ""))}</b> {esc(L(x))}</li>' for x in prof["milestones"] if L(x)) + "</ul>")
    b.append("</div></div>")
    b.append("</div>")
    out.append("".join(b))
    return "".join(out)


PEERS, NAMES = {}, {}
BOX = {}      # 종목코드 → (회사명, 업종, 시세 묶음 이름, 차트 심볼): Finviz의 티커 hover 상자(data-boxover-*)용.
              # 시가총액, AUM은 시세마다 바뀌므로 페이지에 넣지 않고 hover 때 시세 묶음(stock/q/*.json)에서 읽음 (페이지가 매번 다시 쓰이지 않게)


def boxover(code):
    """Finviz 티커 링크의 data-boxover-* 속성 (회사명, 업종, 국가; 시가총액 또는 AUM은 stock.js가 시세 묶음에서 채움)"""
    b = BOX.get(code)
    if not b:
        return ""
    return (f' data-boxover-ticker="{code}" data-boxover-company="{esc(b[0])}" data-boxover-industry="{esc(b[1])}"'
            f' data-boxover-country="South Korea" data-boxover-q="{b[2]}" data-boxover-sym="{b[3]}"')


def ceo_txt(names):
    """chief executive is A / chief executives are A and B"""
    n = [esc(x) for x in names]
    return f"chief executive is {n[0]}" if len(n) == 1 else "chief executives are " + ", ".join(n[:-1]) + " and " + n[-1]


INS_MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
# insider.html의 relEn과 같은 규칙
INS_ROLE = [("대표이사 회장", "Chairman and CEO"), ("대표이사 사장", "President and CEO"), ("대표이사", "CEO"), ("부회장", "Vice Chairman"), ("회장", "Chairman"), ("사장", "President"),
            ("부사장", "EVP"), ("전무", "Senior Managing Director"), ("상무", "Managing Director"), ("사내이사", "Director"), ("사외이사", "Independent Director"),
            ("기타비상무이사", "Non-Executive Director"), ("감사", "Auditor"), ("이사", "Director")]
INS_HOLD = {"10%이상주주": "10% Owner", "주요주주": "10% Owner", "최대주주": "Largest Shareholder", "최대주주 본인": "Largest Shareholder", "특수관계인": "Related Party", "사실상지배주주": "Controlling Shareholder"}


def ins_rel(rel):
    out = []
    for x in [y for y in re.split(r"\s*,\s*", rel or "") if y]:
        v = (EN.get("roles") or {}).get(x) or INS_HOLD.get(x) or next((e for k, e in INS_ROLE if k in x), None) or ("Officer" if re.search(r"등기|비등기|임원", x) else x)
        if v not in out:
            out.append(v)
    return ", ".join(out)


def insider_static(names, path="docs/insider.html", n=50):
    """insider.html의 #tbl 표를 최근 장내 매수 n건으로 미리 채움 (finviz.com 내부자 표와 같은 열과 행 색)"""
    rows = (load("docs/insider_all.json", {}) or {}).get("rows") or []
    buys = sorted([r for r in rows if r[7] == "Buy" and r[9]], key=lambda r: (r[1], r[0]), reverse=True)[:n]
    if not buys:
        return
    d_ = lambda d: (lambda x: f"{INS_MON[int(x[4:6]) - 1]} {x[6:8]} '{x[2:4]}" if len(x) >= 8 else "-")(str(d or "").replace("-", ""))
    n0 = lambda v: f"{abs(v):,.0f}" if v is not None else ""
    h = ['<colgroup><col style="width:7.1%"><col style="width:20%"><col style="width:20%"><col style="width:5.9%"><col style="width:8.2%"><col style="width:5.9%"><col style="width:8.2%"><col style="width:8.2%"><col style="width:8.2%"><col style="width:8.3%"></colgroup>',
         f'<thead><tr><th>Ticker</th><th>Owner</th><th>Relationship</th><th>Date</th><th class="c">Transaction</th><th class="r">Cost</th><th class="r">#Shares</th><th class="r">Value (KRW)</th><th class="r">#Shares Total</th><th class="c">Filing</th></tr></thead><tbody>']
    for r in buys:
        val = abs((r[8] or 0) * (r[9] or 0))
        go = f"/stock/{r[2]}/"
        h.append(f'<tr class="buy{2 if val >= 1.5e8 else 1}"><td><a class="tkc" href="{go}" title="{esc(names.get(r[2]) or r[3])}"><b>{r[2]}</b></a></td>'
                 f'<td title="{esc(r[4])}">{esc(who_en(r[4]))}</td><td title="{esc(r[5] or "")}">{esc(ins_rel(r[5]))}</td><td>{d_(r[6] or r[1])}</td><td class="c">Buy</td>'
                 f'<td class="r">{n0(r[8]) if r[8] else ""}</td><td class="r">{n0(r[9])}</td><td class="r">{n0(val) if r[8] else ""}</td><td class="r">{n0(r[10])}</td>'
                 f'<td class="c"><a href="https://dart.fss.or.kr/dsaf001/main.do?rcpNo={r[0]}" target="_blank" rel="noopener">{d_(r[1])}</a></td></tr>')
    table = '<table class="it" id="tbl">' + "".join(h) + "</tbody></table>"
    html_ = open(path, encoding="utf-8").read()
    new = re.sub(r'<table class="it" id="tbl">.*?</table>', lambda m: table, html_, count=1, flags=re.S)
    write_if_changed(path, new)


def _n(x, d=0):
    return "-" if x is None else f"{x:,.{d}f}"


def _pc(x):
    """stock.js pc(): 색 있는 % (상승 up, 하락 dn)"""
    if x is None:
        return "-"
    return f'<span class="{"up" if x > 0 else "dn" if x < 0 else ""}">{x:,.2f}%</span>'


def _big(v, cur="\u20a9"):
    if v is None:
        return "-"
    a = abs(v)
    return cur + (f"{v / 1e12:,.2f}T" if a >= 1e12 else f"{v / 1e9:,.2f}B" if a >= 1e9 else f"{v / 1e6:,.2f}M" if a >= 1e6 else f"{v:,.0f}")


def _vol(v):
    """fv.js vol(): 1.23M, 4.5K"""
    if v is None:
        return "-"
    return f"{v / 1e9:.2f}B" if v >= 1e9 else f"{v / 1e6:.2f}M" if v >= 1e6 else f"{v / 1e3:.2f}K" if v >= 1e3 else f"{v:.0f}"


def static_snap(r, sd, k_, pv, dps):
    """스냅숏 표의 정적 값 (검색엔진, LLM이 JS 없이 읽게). stock.js와 같은 계산, 같은 형식.
    장중에 바뀌지 않는 재무 값, 그리고 가격이 들어가는 비율은 전일 종가 기준(k_ = 전일 종가 / 현재가)이라 하루 한 번만 바뀜. 방문자 화면은 stock.js가 현재 값으로 바꿈"""
    out = {}
    st = sd or {}
    ttm, ys, qs = st.get("ttm"), st.get("y") or [], st.get("q") or []
    base = (ttm or {}).get("v") or (ys[0]["v"] if ys else {})
    bs = qs[0]["v"] if qs else (ys[0]["v"] if ys else {})
    def sm(d, ks):
        vals = [d.get(k) for k in ks if d.get(k) is not None]
        return sum(vals) if vals else None
    cash, debt, ltd = sm(bs, ["cash", "sti"]), sm(bs, ["std", "cltd", "bonds", "ltd"]), sm(bs, ["bonds", "ltd"])
    ebitda = base.get("op") + base.get("dep") + (base.get("amort") or 0) if base.get("op") is not None and base.get("dep") is not None else None
    fcf = base["cfo"] - abs(base.get("capex") or 0) if base.get("cfo") is not None else None
    mc = r["mcap"] * k_ if r.get("mcap") else None
    shs, eqv = r.get("shs"), bs.get("eq")
    ev = mc + debt - cash if (mc is not None and debt is not None and cash is not None) else None
    rev = base.get("rev") if base.get("rev") is not None else r.get("sales")
    ni = base.get("ni") if base.get("ni") is not None else r.get("ni")
    out.update({
        "ev": _big(ev), "sales": _big(rev), "ni": _big(ni),
        "bvps": _n(eqv / shs) if shs and eqv is not None else "-", "cps": _n(cash / shs) if shs and cash is not None else "-",
        "dy": f"{dps / pv * 100:,.2f}%" if (r.get("dy") and dps and pv) else "-", "dg1": _pc(r.get("dg1")), "pay": "-" if r.get("pay") is None else f"{r['pay']:,.2f}%",
        "ps": _n(mc / r["sales"], 2) if (r.get("ps") and mc and r.get("sales")) else "-", "pb": _n(mc / eqv, 2) if (r.get("pb") and mc and eqv and eqv > 0) else "-",
        "pc": _n(mc / cash, 2) if (cash and cash > 0 and mc) else "-", "pfcf": _n(mc / fcf, 2) if (fcf and fcf > 0 and mc) else "-",
        "evebitda": _n(ev / ebitda, 2) if (ev is not None and ebitda) else "-", "evsales": _n(ev / base["rev"], 2) if (ev is not None and base.get("rev")) else "-",
        "qr": _n(r.get("qr"), 2), "cur": _n(r.get("cur"), 2),
        "de": _n(debt / eqv, 2) if (debt is not None and eqv and eqv > 0) else "-", "ltde": _n(ltd / eqv, 2) if (ltd is not None and eqv and eqv > 0) else "-",
        "tsy": "-" if r.get("tsy") is None else f"{r['tsy']:,.2f}%", "flt": "-" if r.get("flt") is None else f"{r['flt']:,.2f}%",
        "eps": _n(r.get("eps")), "epsg": _pc(r.get("epsg")), "nig": _pc(r.get("nig")), "sg": _pc(r.get("sg")), "sg3": _pc(r.get("sg3")),
        "sq": _pc(r.get("sq")), "oq": _pc(r.get("oq")), "nq": _pc(r.get("nq")), "sg_ytd": _pc(r.get("sg_ytd")), "opg_ytd": _pc(r.get("opg_ytd")),
        "ed": dt.date.fromisoformat(r["ed"]).strftime("%b %d") if r.get("ed") else "-", "fs": "Consolidated" if r.get("fs") == "CFS" else "Separate" if r.get("fs") == "OFS" else "-",
        "tgt": _n(r.get("tgt")) if r.get("tgt") else "-", "nan": str(r["nan"]) if r.get("nan") else "-", "rec": _n(r.get("rec"), 2),
        "hold": "-" if r.get("hold") is None else f"{r['hold']:,.2f}%", "i30": _n(r.get("i30")), "i90": _n(r.get("i90")), "ish90": _vol(r.get("ish90")) if r.get("ish90") else "-",
        "roa": _pc(r.get("roa")), "roe": _pc(r.get("roe")), "om": _pc(r.get("om")), "nm": _pc(r.get("nm")),
        "gm": _pc(base["gp"] / base["rev"] * 100) if (base.get("rev") and base.get("gp") is not None) else "-",
        "shs": _vol(shs) if shs else "-", "shsf": _vol(shs * (r["flt"] / 100 if r.get("flt") is not None else 1)) if shs else "-",
    })
    return out


IS_ROWS = [("Total Revenue", "rev", 1, None), ("Cost of Goods Sold", "cogs", 0, None), ("Gross Profit", "gp", 1, None), ("Selling, General and Administrative", "sga", 0, None),
           ("Research and Development", "rnd", 0, None), ("Operating Income", "op", 1, None), ("Other Income", "oth_inc", 0, None), ("Other Expense", "oth_exp", 0, None),
           ("Finance Income", "fin_inc", 0, None), ("Finance Costs", "fin_cost", 0, None), ("Interest Expense", "int_exp", 0, None), ("Equity Method Income", "assoc", 0, None),
           ("Net Income Before Taxes", "pbt", 1, None), ("Income Taxes", "tax", 0, None), ("Net Income", "ni", 1, None), ("Net Income to Owners of the Parent", "ni_own", 0, None),
           ("EPS (Basic, KRW)", "eps", 0, "won"), ("EPS (Diluted, KRW)", "deps", 0, "won"), ("EBITDA", "ebitda", 0, None), ("Gross Margin", "gm", 2, "pct"),
           ("Operating Margin", "om", 0, "pct"), ("Net Margin", "nmg", 0, "pct"), ("Shares Outstanding (mln)", "shs", 0, "mln")]


def static_is(sd):
    """손익계산서 연간(TTM 포함) 표를 정적 HTML로. stock.js statements()의 기본 화면과 같은 행, 같은 값 (JS가 열리면 같은 내용으로 다시 그림)"""
    if not sd:
        return ""
    P = ([sd["ttm"]] if sd.get("ttm") else []) + (sd.get("y") or [])
    if not P:
        return ""
    def derived(p):
        v = dict(p.get("v") or {})
        if v.get("op") is not None and v.get("dep") is not None:
            v["ebitda"] = v["op"] + v["dep"] + (v.get("amort") or 0)
        if v.get("rev"):
            if v.get("gp") is not None:
                v["gm"] = v["gp"] / v["rev"] * 100
            if v.get("op") is not None:
                v["om"] = v["op"] / v["rev"] * 100
            if v.get("ni") is not None:
                v["nmg"] = v["ni"] / v["rev"] * 100
        v["shs"] = p.get("shs")
        return v
    V = [derived(p) for p in P]
    def fmt(x, unit):
        if x is None:
            return "-"
        if unit in ("pct", "x"):
            return f"{x:,.2f}"
        if unit == "won":
            return f"{x:,.0f}"
        if unit == "mln":
            return f"{x / 1e6:,.2f}"
        return f"{x / 1e9:,.2f}"
    h = '<tr class="hd"><td class="n" data-unit="krwb">KRW Billions</td><td class="sp"></td>' + "".join(f'<td class="vv">{esc(p.get("p") or "")}</td>' for p in P) + "</tr>"
    h += '<tr><td class="n">Period End Date</td><td class="sp"></td>' + "".join(f'<td class="vv">{esc(p.get("end") or "-")}</td>' for p in P) + "</tr>"
    for lab, key, k, unit in IS_ROWS:
        vals = [v.get(key) for v in V]
        if all(x is None for x in vals):
            continue
        h += f'<tr class="{"k" if k == 1 else ""}"><td class="n">{lab}</td><td class="sp"></td>' + "".join(
            f'<td class="vv{" neg" if (x is not None and x < 0) else ""}"{"" if unit else f" data-k={chr(34)}{x if x is not None else chr(32).strip()}{chr(34)}"}>{fmt(x, unit)}</td>' for x in vals) + "</tr>"
    return h


BS_ROWS = [("Cash and Cash Equivalents", "cash", 0), ("Short-Term Investments", "sti", 0), ("Trade Receivables", "recv", 0), ("Inventories", "inv", 0), ("Total Current Assets", "ca", 1),
           ("Property, Plant and Equipment", "ppe", 0), ("Intangible Assets", "intang", 0), ("Total Non-Current Assets", "nca", 1), ("Total Assets", "assets", 1), ("Trade Payables", "pay", 0),
           ("Short-Term Borrowings", "std", 0), ("Current Portion of Long-Term Debt", "cltd", 0), ("Total Current Liabilities", "cl", 1), ("Bonds", "bonds", 0), ("Long-Term Borrowings", "ltd", 0),
           ("Total Non-Current Liabilities", "ncl", 1), ("Total Liabilities", "liab", 1), ("Share Capital", "capstock", 0), ("Retained Earnings", "re", 0), ("Treasury Stock", "tsy", 0),
           ("Equity to Owners of the Parent", "eq_own", 0), ("Non-Controlling Interests", "nci", 0), ("Total Equity", "eq", 1)]
CF_ROWS = [("Cash from Operating Activities", "cfo", 1), ("Depreciation", "dep", 0), ("Amortization", "amort", 0), ("Capital Expenditures", "capex", 0), ("Purchase of Intangibles", "capex_i", 0),
           ("Cash from Investing Activities", "cfi", 1), ("Dividends Paid", "div_paid", 0), ("Share Buybacks", "buyback", 0), ("Cash from Financing Activities", "cff", 1)]


def cagr_html(sd):
    """연평균 성장률 (최근 사업연도 기준 3년, 5년). 사업연도가 빠짐없이 이어지고 시작과 끝 값이 모두 양수일 때만 (추정 없음)"""
    ys = (sd or {}).get("y") or []
    yr = lambda p: int(re.search(r"(\d{4})", p.get("p") or "0").group(1)) if re.search(r"\d{4}", p.get("p") or "") else None
    def g(key, n):
        if len(ys) <= n:
            return None
        if any(yr(ys[i]) is None or yr(ys[i]) - yr(ys[i + 1]) != 1 for i in range(n)):
            return None
        a, b = (ys[n].get("v") or {}).get(key), (ys[0].get("v") or {}).get(key)
        if not a or not b or a <= 0 or b <= 0:
            return None
        return ((b / a) ** (1 / n) - 1) * 100
    rows = []
    for lab, key in (("Revenue", "rev"), ("Operating Income", "op"), ("Net Income", "ni"), ("EPS", "eps")):
        v3, v5 = g(key, 3), g(key, 5)
        if v3 is None and v5 is None:
            continue
        f = lambda v: "-" if v is None else f'<span class="{"up" if v > 0 else "dn" if v < 0 else ""}">{v:,.2f}%</span>'
        rows.append(f'<tr><td class="l">{lab}</td><td class="v">{f(v3)}</td><td class="v">{f(v5)}</td></tr>')
    if not rows:
        return ""
    base = ys[0].get("p") or ""
    return (f'<table class="st cagr"><thead><tr><th class="l">Growth Rate (CAGR) to {esc(base)}</th><th class="v">3 Years</th><th class="v">5 Years</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>")


def static_tbl(sd, rows):
    """대차대조표, 현금흐름표 연간 표 (원 단위 원자료를 10억 원으로). 계산 행(순차입금 등)은 넣지 않고 공시 계정만"""
    P = (sd or {}).get("y") or []
    if not P:
        return ""
    h = '<tr class="hd"><td class="n" data-unit="krwb">KRW Billions</td><td class="sp"></td>' + "".join(f'<td class="vv">{esc(p.get("p") or "")}</td>' for p in P) + "</tr>"
    h += '<tr><td class="n">Period End Date</td><td class="sp"></td>' + "".join(f'<td class="vv">{esc(p.get("end") or "-")}</td>' for p in P) + "</tr>"
    n = 0
    for lab, key, k in rows:
        vals = [(p.get("v") or {}).get(key) for p in P]
        if all(x is None for x in vals):
            continue
        n += 1
        h += f'<tr class="{"k" if k else ""}"><td class="n">{lab}</td><td class="sp"></td>' + "".join(
            f'<td class="vv{" neg" if (x is not None and x < 0) else ""}" data-k="{"" if x is None else x}">{"-" if x is None else f"{x / 1e9:,.2f}"}</td>' for x in vals) + "</tr>"
    return h if n else ""


TITLE_TEST = set((load("ops/title-test.json", {}) or {}).get("tickers") or [])
TOP300 = set()        # 시가총액 상위 300: 검색 설명문을 숫자 위주로
def _krw_t(v):
    a = abs(v)
    return f"KRW {v / 1e12:,.2f}T" if a >= 1e12 else f"KRW {v / 1e9:,.1f}B" if a >= 1e9 else f"KRW {v / 1e6:,.0f}M"


def _cap180(x, tail):
    return x + tail if len(x + tail) <= 180 else x


def fin_desc(name, yt, sd, span):
    """하위 재무 페이지 설명문: 최근 사업연도 매출, 영업이익, 순이익 먼저"""
    y0 = ((sd or {}).get("y") or [{}])[0]
    v = y0.get("v") or {}
    bits = [f"{lab} {_krw_t(v[k])}" for lab, k in (("revenue", "rev"), ("operating income", "op"), ("net income", "ni")) if v.get(k) is not None]
    head = f"{name} ({yt}) financials: {y0.get('p') or ''} " + ", ".join(bits) + "." if bits else f"{name} ({yt}) financials."
    return _cap180(head, f" Income statement, balance sheet and cash flow{', ' + span if span else ''}.")


def exp_desc(name, yt, c):
    mon = lambda ym: f"{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][ym % 100 - 1]} {ym // 100}"
    usd_ = lambda v: f"${v / 1e9:,.2f}B" if abs(v) >= 1e9 else f"${v / 1e6:,.1f}M"
    b = usd_(c["latest_usd"]) if c.get("latest_usd") is not None else "-"
    head = f"{name} ({yt}) exports: {b} in {mon(c['asof'])}" + (f", {c['yoy_pct']:+.1f}% YoY" if c.get("yoy_pct") is not None else "") + (f", {usd_(c['ttm_usd'])} over 12 months." if c.get("ttm_usd") else ".")
    return _cap180(head, f" Monthly export estimates, grade {c['grade']}.")


def ctr_desc(name, yt, L):
    n = len(L)
    head = f"{name} ({yt}) supply contracts: {n} filing{'s' if n != 1 else ''}"
    c0 = L[0] if L else {}
    if c0.get("amt") is not None:
        head += f", latest {_krw_t(float(c0['amt']))} on {date_en((c0.get('d') or '').replace('-', ''))}"
        if c0.get("pct") is not None:
            head += f" ({float(c0['pct']):,.2f}% of sales)"
    head += "."
    return _cap180(head, " Counterparty, amount, share of sales and term for each filing.")


SUBS = {}
SUB = set()            # 시가총액 상위 200: /stock/<코드>/financials/, /exports/, /contracts/ 하위 주소


def sub_pages(r, sd):
    """상위 종목의 하위 주소. 각 페이지는 자기 주소가 canonical, 시세 페이지와 형제 페이지로 링크. 자료가 없는 페이지는 만들지 않음(있던 것은 지움)"""
    t, name, ko = r["t"], r["name"], r["ko"]
    yt = f"{t}.{'KS' if r['x'] == 'KOSPI' else 'KQ'}"
    fsn = "Consolidated" if r.get("fs") == "CFS" else "Separate"
    pages = {}
    is_ = static_is(sd)
    if is_:
        bs, cf = static_tbl(sd, BS_ROWS), static_tbl(sd, CF_ROWS)
        yrs = [p.get("p") for p in (sd.get("y") or []) if p.get("p")]
        span = f"{yrs[-1]} to {yrs[0]}" if len(yrs) > 1 else (yrs[0] if yrs else "")
        body = ('<div class="stf" style="text-align:right;margin:0 0 8px"><button type="button" data-cur aria-label="Currency"></button></div>'
                + cagr_html(sd) +
                f'<div class="blk"><div class="h">Income Statement</div><div class="stw"><table class="stt">{is_}</table></div></div>'
                + (f'<div class="blk"><div class="h">Balance Sheet</div><div class="stw"><table class="stt">{bs}</table></div></div>' if bs else "")
                + (f'<div class="blk"><div class="h">Cash Flow</div><div class="stw"><table class="stt">{cf}</table></div></div>' if cf else "")
                )
        pages["financials"] = ("Financials", f"{name} ({yt}) Financial Statements: Income Statement, Balance Sheet, Cash Flow",
                               fin_desc(name, yt, sd, span), body)
    if t in EXPFIRM:
        c = EXPFIRM[t][0]
        pages["exports"] = ("Exports", f"{name} ({yt}) Monthly Export Estimates",
                            exp_desc(name, yt, c), exports_html(t))
    if CONTRACTS.get(t):
        L = CONTRACTS[t]
        pages["contracts"] = ("Contracts", f"{name} ({yt}) Supply Contracts",
                              ctr_desc(name, yt, L), contracts_html(t, n=200))
    for kind in ("financials", "exports", "contracts"):
        path = f"{OUT_DIR}/{t}/{kind}/index.html"
        if kind not in pages:
            if os.path.exists(path):
                os.remove(path)
            continue
        lab, title, desc, body = pages[kind]
        canon = f"{SITE}/stock/{t}/{kind}/"
        tabs = f'<a href="stock/{t}/">Quote</a>' + "".join(f'<a href="stock/{t}/{k}/"{" class=on" if k == kind else ""}>{pages[k][0]}</a>' for k in ("financials", "exports", "contracts") if k in pages)
        ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Stocks", "item": SITE + "/screener.html"},
            {"@type": "ListItem", "position": 2, "name": f"{name} ({t})", "item": f"{SITE}/stock/{t}/"},
            {"@type": "ListItem", "position": 3, "name": lab, "item": canon}]}
        html_ = HEAD + f"""<title>{esc(title)} | koreanstocks</title>
<meta name="description" content="{esc(desc)}" />
<link rel="canonical" href="{canon}" />
<meta property="og:title" content="{esc(title)}" />
<meta property="og:description" content="{esc(desc)}" />
<meta property="og:url" content="{canon}" />
<link rel="stylesheet" href="stock/stock.css?v=10" />
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
{ADS_HEAD}</head>
<body>
{HEADER.replace("__SELF__", f"/stock/{t}/{kind}/")}
<main class="qp">
  <div class="qh"><div class="ql"><h1 class="hq"><span class="tk">{t}</span><a href="stock/{t}/">{esc(name)}</a><span class="ko" lang="ko">{esc(ko)}</span></h1></div></div>
  <div class="qtabs"><nav aria-label="Sections">{tabs}</nav></div>
  {body}
</main>
{FOOTER}
<script src="fv.js?v=12"></script>
</body>
</html>
"""
        write_if_changed(path, en_only(nodash(html_)))
    return [k for k in ("financials", "exports", "contracts") if k in pages]


SIDO_EN = {"11": "Seoul", "12": "Gwangju and South Jeolla", "26": "Busan", "27": "Daegu", "28": "Incheon", "29": "Gwangju", "30": "Daejeon", "31": "Ulsan", "36": "Sejong",
           "41": "Gyeonggi", "43": "North Chungcheong", "44": "South Chungcheong", "46": "South Jeolla", "47": "North Gyeongsang", "48": "South Gyeongsang", "50": "Jeju", "51": "Gangwon", "52": "North Jeolla"}


def sgg_en(x):
    """시군구 이름을 로마자로: 수원시 -> Suwon, 용인시 기흥구 -> Yongin Giheung-gu, 음성군 -> Eumseong County"""
    out = []
    for w in (x or "").split():
        if w == "*":
            continue
        stem, suf = (w[:-1], w[-1]) if len(w) > 2 and w[-1] in "시군구" else (w, "")
        r = roman_entity(stem).replace(" ", "")
        out.append(r + {"시": "", "군": " County", "구": "-gu", "": ""}[suf])
    return " ".join(out)


EWY = {}              # iShares EWY 비중 (docs/ewy.json, fetch_ewy.py)
ROWS_T = {}           # 종목 -> 스크리너 행 (비교 표용)
# 미국 거래소에 상장된 ADR (예탁증서). 회사가 공시한 상장 사실만
ADR = {"105560": ("KB", "NYSE"), "055550": ("SHG", "NYSE"), "316140": ("WF", "NYSE"), "005490": ("PKX", "NYSE"), "015760": ("KEP", "NYSE"),
       "030200": ("KT", "NYSE"), "017670": ("SKM", "NYSE"), "034220": ("LPL", "NYSE")}


LIST_OF = {}          # 종목 -> [(목록 주소, 제목)]: 주제 목록 (/list/ 표에 든 종목)


def load_lists():
    import html as _h
    themes = set(load("docs/list/lists.json", []) or [])
    for f in glob.glob("docs/list/*/index.html"):
        slug_ = os.path.basename(os.path.dirname(f))
        if slug_ not in themes:
            continue                      # 섹터, 업종 목록은 머리말 분류 줄에서 이미 연결
        s_ = open(f, encoding="utf-8").read()
        m = re.search(r"<h1>(.*?)</h1>", s_)
        title_ = _h.unescape(m.group(1)) if m else slug_
        for t_ in dict.fromkeys(re.findall(r'href="stock/([0-9A-Z]{6})/"', s_)):
            LIST_OF.setdefault(t_, []).append((slug_, title_))


IND_MED = {}          # 업종 -> {pe, pb, ps, roe, om, n}: 전일 종가 기준 중앙값 (양수만)


VAL_SPEC = [("P/E", "pe", "price"), ("P/B", "pb", "price"), ("P/S", "ps", "price"), ("P/FCF", "pfcf", "price"), ("ROE", "roe", "pct"),
            ("Oper. Margin", "om", "pct"), ("Dividend %", "dy", "yield"), ("Debt/Eq", "de", "ratio")]


def _adj(r, f, mode):
    """전일 종가 기준 값. price: 가격 배수(양수만), yield: 배당수익률(0 포함), pct, ratio: 가격과 무관"""
    v = r.get(f)
    if v is None:
        return None
    k = (r.get("prev") / r["price"]) if r.get("prev") and r.get("price") else 1
    if mode == "price":
        return v * k if v > 0 else None
    if mode == "yield":
        return v / k if v >= 0 else None
    if mode == "ratio":
        return v if v >= 0 else None
    return v


def ind_medians(rows):
    import statistics
    by = {}
    for r in rows:
        if r.get("ind"):
            by.setdefault(r["ind"], []).append(r)
    for ind, rs in by.items():
        out = {"n": len(rs)}
        for lab, f, mode in VAL_SPEC:
            vals = [x for x in (_adj(r, f, mode) for r in rs) if x is not None]
            out[f] = statistics.median(vals) if len(vals) >= 5 else None
        IND_MED[ind] = out


def valuation_html(t):
    """밸류에이션을 같은 업종 중앙값과 나란히. 업종 값이 5곳 이상일 때만. 회사 값이 없거나 적자로 뜻이 없으면 -"""
    r = ROWS_T.get(t)
    med = IND_MED.get((r or {}).get("ind"))
    if not r or not med:
        return ""
    rows = []
    for lab, f, mode in VAL_SPEC:
        m = med.get(f)
        if m is None:
            continue
        v = _adj(r, f, mode)
        pctf = mode in ("pct", "yield")
        fmt = (lambda x: "-" if x is None else f"{x:,.2f}%") if pctf else (lambda x: "-" if x is None else f"{x:,.2f}")
        hi = max(abs(v or 0), abs(m)) or 1
        bar = lambda x, c: "" if x is None else f'<i style="width:{min(100, abs(x) / hi * 100):.0f}%;background:{c}"></i>'
        rows.append(f'<tr><td class="l">{lab}</td><td class="v">{fmt(v)}</td><td class="b">{bar(v, "#57aefb")}</td><td class="v">{fmt(m)}</td><td class="b">{bar(m, "#6b7280")}</td></tr>')
    if not rows:
        return ""
    return (f'<div class="blk" id="valuation"><table class="st vind"><thead><tr><th class="l">Valuation vs Industry</th><th class="v">{esc(t)}</th><th></th>'
            f'<th class="v">Industry Median</th><th></th></tr></thead><tbody>' + "".join(rows) + f'</tbody></table><div class="stf">{esc(r.get("ind") or "")}, {med["n"]} companies</div></div>')


def compare_html(t):
    """같은 업종 비교 표 (Peers와 같은 종목). 가격이 들어가는 값은 전일 종가 기준이라 하루 한 번만 바뀜"""
    me = ROWS_T.get(t)
    peers = [x for x in PEERS.get(t, []) if x in ROWS_T][:8]
    if not me or not peers:
        return ""
    def k(r):
        return (r.get("prev") / r["price"]) if r.get("prev") and r.get("price") else 1
    def cap(r):
        v = (r.get("mcap_usd") or 0) * k(r)
        return "-" if not v else (f"${v / 1e9:,.2f}B" if v >= 1e9 else f"${v / 1e6:,.0f}M")
    def ratio(r, f):
        v = r.get(f)
        return "-" if v is None or v <= 0 else f"{v * k(r):,.2f}"
    def pc(v):
        return "-" if v is None else f'<span class="{"up" if v > 0 else "dn" if v < 0 else ""}">{v:,.2f}%</span>'
    pn = lambda v: "-" if v is None else f"{v:,.2f}%"
    mine = [x for x in CMP_SLUGS if t in x.split("-vs-")][:5]
    pop = ('<div class="popc">Popular Comparisons: ' + "".join(
        f'<a href="/compare/{x}/">{esc(ROWS_T[x.split("-vs-")[0]].get("name"))} vs {esc(ROWS_T[x.split("-vs-")[1]].get("name"))}</a>' for x in mine) + "</div>") if mine else ""
    lst_ = LIST_OF.get(t, [])[:4]
    if lst_:
        pop += '<div class="popc">Stock Lists: ' + "".join(f'<a href="/list/{a}/">{esc(b)}</a>' for a, b in lst_) + "</div>"
    rows = []
    for x in [t] + peers:
        r = ROWS_T[x]
        nm = esc(r.get("name") or "")
        rows.append(f'<tr{" class=me" if x == t else ""}><td><a href="stock/{x}/">{x}</a></td><td class="ell2">{nm}</td><td class="r">{cap(r)}</td><td class="r">{ratio(r, "pe")}</td>'
                    f'<td class="r">{ratio(r, "pb")}</td><td class="r">{pn(r.get("roe"))}</td><td class="r">{pn(r.get("om"))}</td><td class="r">{pc(r.get("sg"))}</td><td class="r">{pn(r.get("dy"))}</td></tr>')
    return ('<div class="blk" id="compare"><table class="st bd ins"><colgroup><col style="width:8%"><col><col style="width:11%"><col style="width:8%"><col style="width:8%"><col style="width:9%"><col style="width:10%"><col style="width:10%"><col style="width:8%"></colgroup>'
            '<thead><tr><th>Compare</th><th>Company</th><th class="r">Market Cap</th><th class="r">P/E</th><th class="r">P/B</th><th class="r">ROE</th><th class="r">Oper. Margin</th><th class="r">Sales Y/Y</th><th class="r">Dividend %</th></tr></thead><tbody>'
            + "".join(rows) + '</tbody></table>' + pop + '<div class="stf cmpa"><input type="text" id="cmpq" placeholder="Add ticker or company" autocomplete="off" spellcheck="false" maxlength="40" aria-label="Add a stock to compare"><button class="ex" type="button" id="cmpgo">Add</button> <button class="ex" type="button" data-copy="#compare table">Copy Table</button> <a href="/compare/?t=' + ",".join([t] + peers) + '">Open in Compare</a></div></div>')

CMP_JS = r"""<script>
(function(){
  var KO = document.documentElement.lang === "ko", T = function(e, k){ return KO ? k : e; };
  var P = new URLSearchParams(location.search), box = document.getElementById("cmp"), tb = box.querySelector("tbody");
  var cur = (P.get("t") || box.getAttribute("data-t") || "").toUpperCase().split(/[\s,]+/).filter(function(x){ return /^[0-9A-Z]{6}$/.test(x); }).slice(0, 12);
  var M = null, map = {}, dirty = false;
  var n2 = function(v){ return v == null || v <= 0 ? "-" : v.toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2}); };
  var pn = function(v){ return v == null ? "-" : v.toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2}) + "%"; };
  var pc = function(v){ return v == null ? "-" : '<span class="' + (v > 0 ? "up" : v < 0 ? "dn" : "") + '">' + pn(v) + "</span>"; };
  var cap = function(v){ return !v ? "-" : v >= 1e9 ? "$" + (v / 1e9).toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2}) + "B" : "$" + Math.round(v / 1e6).toLocaleString("en-US") + "M"; };
  var esc = function(s){ return String(s == null ? "" : s).replace(/[&<>"]/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]; }); };
  function draw(){
    tb.innerHTML = cur.filter(function(t){ return map[t]; }).map(function(t){ var r = map[t];
      return '<tr><td><a href="/stock/' + t + '/">' + t + '</a></td><td class="l">' + esc(KO && r.ko ? r.ko : r.name) + '</td><td>' + cap(r.mcap_usd) + "</td><td>" + n2(r.pe) + "</td><td>" + n2(r.pb) + "</td><td>" + pn(r.roe) + "</td><td>" + pn(r.om) + "</td><td>" + pc(r.sg) + "</td><td>" + pn(r.dy) + "</td><td>" + pc(r.py) + '</td><td><button type="button" class="rm" data-t="' + t + '" aria-label="Remove">&times;</button></td></tr>'; }).join("");
    // 한 종목만 있으면 같은 업종 시가총액 상위로 바로 추가하는 단추, 하나도 없으면 대형주
    var hint = document.getElementById("chint"); if (!hint){ hint = document.createElement("p"); hint.id = "chint"; hint.className = "rel"; box.querySelector("table").after(hint); }
    var have = cur.filter(function(t){ return map[t]; });
    if (have.length < 2 && M){
      var me = have[0] && map[have[0]], sug = M.filter(function(r){ return have.indexOf(r.t) < 0 && (!me || r.ind === me.ind); }).sort(function(a, b){ return (b.mcap || 0) - (a.mcap || 0); }).slice(0, 4);
      hint.innerHTML = (have.length ? T("Add one more stock to compare. Same industry: ", "비교할 종목을 하나 더 추가하세요. 같은 업종: ") : T("No stocks yet. Start with: ", "비교할 종목이 없습니다. 추천: ")) +
        sug.map(function(r){ return '<button type="button" class="sug" data-t="' + r.t + '">+ ' + esc(KO && r.ko ? r.ko : r.name) + '</button>'; }).join(" ");
      hint.hidden = false;
    } else hint.hidden = true;
    var q = cur.join(","); if (dirty || P.get("t")) history.replaceState(null, "", location.pathname + (q ? "?t=" + q : ""));
    if (dirty || P.get("t")) document.title = cur.map(function(t){ return map[t] ? (KO && map[t].ko ? map[t].ko : map[t].name) : t; }).join(" vs ") + T(" Stock Comparison | koreanstocks", " 종목 비교 | koreanstocks");
  }
  fetch("/stock/q/cmp.json").then(function(r){ return r.json(); }).then(function(j){
    var f = j.meta.fields; M = j.rows.map(function(a){ var o = {}; for (var i = 0; i < f.length; i++) o[f[i]] = a[i]; return o; }); M.forEach(function(r){ map[r.t] = r; });
    draw();
  });
  function add(){
    var q = document.getElementById("cq"), s = q.value.trim(); if (!s || !M) return;
    var u = s.toUpperCase(), k = s.toLowerCase().replace(/[\s.,&()\-]/g, ""), best = null;
    M.forEach(function(r){ var en = String(r.name || "").toLowerCase().replace(/[\s.,&()\-]/g, ""), ko = String(r.ko || "").replace(/\s/g, "");
      var sc = r.t === u || en === k || ko === s.replace(/\s/g, "") ? 0 : en.indexOf(k) === 0 || ko.indexOf(s.replace(/\s/g, "")) === 0 ? 1 : en.indexOf(k) >= 0 ? 2 : 9;
      if (sc < 9 && (!best || sc < best[0] || (sc === best[0] && (r.mcap || 0) > (best[1].mcap || 0)))) best = [sc, r]; });
    q.value = ""; if (!best) { q.placeholder = T("Not found", "찾지 못함"); return; }
    if (cur.indexOf(best[1].t) < 0 && cur.length < 12) cur.push(best[1].t); dirty = true; draw();
  }
  // 표 머리를 누르면 그 칸으로 정렬 (숫자는 큰 값부터, 회사명은 가나다)
  var sk = -1, sd = -1;
  box.querySelector("thead").addEventListener("click", function(e){
    var th = e.target.closest("th"); if (!th || !M) return; var i = th.cellIndex; if (i > 9) return;
    sd = sk === i ? -sd : (i === 1 ? 1 : -1); sk = i;
    var num = function(t){ var m = String(t).replace(/,/g, "").match(/-?\d+(\.\d+)?/); if (!m) return null; var v = +m[0]; return /B$/.test(t) ? v * 1e3 : v; };
    var rs = [].slice.call(tb.rows);
    rs.sort(function(a, b){ var x = a.cells[i].textContent, y = b.cells[i].textContent;
      if (i === 1) return x.localeCompare(y) * sd; var p = num(x), q = num(y); if (p == null) return 1; if (q == null) return -1; return (p - q) * sd; });
    cur = rs.map(function(r){ return r.cells[0].textContent.trim(); }); rs.forEach(function(r){ tb.appendChild(r); });
  });
  document.getElementById("cgo").onclick = add;
  document.getElementById("cq").addEventListener("keydown", function(e){ if (e.key === "Enter") add(); });
  box.addEventListener("click", function(e){ var b = e.target.closest(".sug"); if (!b) return; var t = b.getAttribute("data-t"); if (cur.indexOf(t) < 0) cur.push(t); dirty = true; draw(); });
  tb.addEventListener("click", function(e){ var b = e.target.closest(".rm"); if (!b) return; cur = cur.filter(function(t){ return t !== b.getAttribute("data-t"); }); dirty = true; draw(); });
  document.getElementById("clink").onclick = function(){ var u = location.origin + location.pathname.replace(/[^/]*$/, "") + "?t=" + cur.join(","), b = this;
    var done = function(){ b.textContent = T("Copied", "복사됨"); setTimeout(function(){ b.textContent = T("Copy Link", "링크 복사"); }, 1500); };
    if (navigator.clipboard) navigator.clipboard.writeText(u).then(done, function(){}); };
})();
</script>"""

CMP_CSS = """<style>
.cw{width:95%;max-width:1200px;margin:0 auto;padding:16px 0 28px;font-size:14px}
.cw h1{font-size:22px;line-height:30px;font-weight:600;margin:4px 0 4px}
.cw .lead{color:var(--mut);font-size:13px;margin:0 0 12px}
.cw table{width:100%;border-collapse:separate;border-spacing:0;font-size:13px;font-variant-numeric:tabular-nums}
.cw th{padding:5px 8px;color:#c3c6d0;font-weight:500;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap;cursor:pointer}
.cw td{padding:6px 8px;text-align:right;border-bottom:1px solid #2c303b;white-space:nowrap}
.cw th:nth-child(-n+2),.cw td:nth-child(-n+2){text-align:left}
.cw .up{color:var(--up)}.cw .dn{color:var(--dn)}
.cw .bar{display:flex;gap:6px;align-items:center;margin:12px 0}
.cw .bar input{height:26px;width:240px;padding:0 8px;border-radius:6px;border:.67px solid #4c5263;background:#22262f;color:#dbdee6;font:inherit;font-size:13px}
.cw .sug{height:24px;padding:0 10px;margin:0 4px 4px 0;border-radius:6px;border:0;background:#353945;color:#dbdee6;font:inherit;font-size:12px;cursor:pointer}
.cw .bar button,.cw .rm{height:26px;padding:0 10px;border-radius:6px;border:0;background:#353945;color:#dbdee6;font:inherit;font-size:12px;cursor:pointer}
.cw .rm{height:20px;padding:0 6px;background:transparent;color:#a3a8b9}
.cw .rel a{margin-right:14px}
</style>"""


CMP_SLUGS = []        # 비교 짝 페이지 (a-vs-b), main에서 계산


def cmp_pairs():
    pairs = set()
    for t in sorted(TOP):
        for p_ in [x for x in PEERS.get(t, []) if x in ROWS_T][:3]:
            pairs.add(tuple(sorted((t, p_), key=lambda x: -(ROWS_T[x].get("mcap") or 0))))
    return [f"{a}-vs-{b}" for a, b in sorted(pairs)]


def compare_pages():
    """비교 페이지: /compare/ (?t=로 아무 종목이나), 상위 100 종목과 업종 상위 3곳의 짝 페이지 /compare/<a>-vs-<b>/ (검색어 samsung vs sk hynix, 링크 미리보기용 제목과 설명)"""
    head, header, foot = HEAD, HEADER, FOOTER
    def k(r):
        return (r.get("prev") / r["price"]) if r.get("prev") and r.get("price") else 1
    def cap(r):
        v = (r.get("mcap_usd") or 0) * k(r)
        return "-" if not v else (f"${v / 1e9:,.2f}B" if v >= 1e9 else f"${v / 1e6:,.0f}M")
    def ratio(r, f):
        v = r.get(f)
        return "-" if v is None or v <= 0 else f"{v * k(r):,.2f}"
    pn = lambda v: "-" if v is None else f"{v:,.2f}%"
    pc = lambda v: "-" if v is None else f'<span class="{"up" if v > 0 else "dn" if v < 0 else ""}">{v:,.2f}%</span>'
    def table(ts, ko=False):
        rows = "".join(
            f'<tr><td><a href="/stock/{t}/">{t}</a></td><td class="l">{esc((ROWS_T[t].get("ko") if ko else None) or ROWS_T[t].get("name") or "")}</td><td>{cap(ROWS_T[t])}</td><td>{ratio(ROWS_T[t], "pe")}</td><td>{ratio(ROWS_T[t], "pb")}</td>'
            f'<td>{pn(ROWS_T[t].get("roe"))}</td><td>{pn(ROWS_T[t].get("om"))}</td><td>{pc(ROWS_T[t].get("sg"))}</td><td>{pn(ROWS_T[t].get("dy"))}</td><td>-</td><td></td></tr>' for t in ts)
        th = (["종목코드", "회사", "시가총액", "PER", "PBR", "ROE", "영업이익률", "매출 증가율", "배당수익률", "1년 수익률", ""] if ko else
              ["Ticker", "Company", "Market Cap", "P/E", "P/B", "ROE", "Oper. Margin", "Sales Y/Y", "Dividend %", "Perf Year", ""])
        return f'<table id="cmpt"><thead><tr>{"".join(f"<th>{x}</th>" for x in th)}</tr></thead><tbody>{rows}</tbody></table>'
    def page(ts, canon, title, desc, ko=False, h1=None, rel=""):
        pre = "/ko" if ko else ""
        body = (f'<main class="cw" id="cmp" data-t="{",".join(ts)}"><h1>{esc(h1 or title)}</h1>'
                f'<div class="bar"><input id="cq" type="text" placeholder="{"종목코드나 회사명 추가" if ko else "Add ticker or company"}" autocomplete="off" spellcheck="false" maxlength="40"><button type="button" id="cgo">{"추가" if ko else "Add"}</button>'
                f'<button type="button" id="clink">{"링크 복사" if ko else "Copy Link"}</button><button type="button" data-copy="#cmpt">{"표 복사" if ko else "Copy Table"}</button></div>'
                + table(ts, ko) + (f'<p class="rel">{rel}</p>' if rel else "") + "</main>")
        h = head.replace('<html lang="en">', '<html lang="ko">').replace('content="koreanstocks: Korean stock screener, market map and quotes"', 'content="koreanstocks: 한국 주식 스크리너, 시장 지도, 시세"') if ko else head
        return h + f"""<title>{esc(title)} | koreanstocks</title>
<meta name="description" content="{esc(desc)}" />
<link rel="canonical" href="{canon}" />
<meta property="og:title" content="{esc(title)}" />
<meta property="og:description" content="{esc(desc)}" />
<meta property="og:url" content="{canon}" />
<meta name="twitter:title" content="{esc(title)}" />
<meta name="twitter:description" content="{esc(desc)}" />
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": desc, "url": canon, "about": [{"@type": "Corporation", "name": ROWS_T[x].get("name"), "tickerSymbol": f"KRX:{x}", "url": f"{SITE}/stock/{x}/"} for x in ts if x in ROWS_T]}, ensure_ascii=False).replace("</", "<\\/")}</script>
{CMP_CSS}
</head>
<body>
{(build_shell.top("compare", True, "/compare/") if ko else header.replace("__SELF__", canon.replace(SITE, "")))}
{body}
{(build_shell.foot(True) if ko else FOOTER)}
<script src="fv.js?v=12"></script>
{CMP_JS}
</body>
</html>
"""
    def summ(t):
        r = ROWS_T[t]
        bits = [f"{r.get('name')} market cap {cap(r)}"]
        if ratio(r, "pe") != "-":
            bits.append(f"P/E {ratio(r, 'pe')}")
        if r.get("dy"):
            bits.append(f"dividend yield {r['dy']:,.2f}%")
        return ", ".join(bits)
    out = []
    # 기본 페이지 (영문, 한국어): 시가총액 상위 5
    top5 = [r["t"] for r in sorted(ROWS_T.values(), key=lambda r: -(r.get("mcap") or 0))[:5]]
    write_if_changed("docs/compare/index.html", nodash(page(top5, f"{SITE}/compare/", "Compare Korean Stocks", "Compare Korean stocks side by side: market cap, P/E, P/B, ROE, margins, sales growth and dividend yield. Add any KOSPI or KOSDAQ stock and share the link.",
                                                     h1="Compare Korean Stocks")))
    write_if_changed("docs/ko/compare/index.html", page(top5, f"{SITE}/ko/compare/", "한국 주식 비교", "코스피, 코스닥 종목을 시가총액, PER, PBR, ROE, 이익률, 매출 증가율, 배당수익률로 나란히 비교하고 링크로 공유합니다.", ko=True, h1="한국 주식 비교"))
    # 짝 페이지
    keep = set()
    for slug_ in CMP_SLUGS:
        a, b = slug_.split("-vs-")
        keep.add(slug_)
        na, nb = ROWS_T[a].get("name"), ROWS_T[b].get("name")
        title = f"{na} vs {nb} Stock Comparison"
        desc = f"{na} ({a}) vs {nb} ({b}): {summ(a)}; {summ(b)}. ROE, margins and sales growth side by side."
        rel = f'<a href="/stock/{a}/">{esc(na)} quote</a><a href="/stock/{b}/">{esc(nb)} quote</a><a href="/compare/">Compare other stocks</a>'
        write_if_changed(f"docs/compare/{slug_}/index.html", nodash(page([a, b], f"{SITE}/compare/{slug_}/", title, desc, rel=rel)))
    for d in glob.glob("docs/compare/*-vs-*/"):
        if os.path.basename(os.path.dirname(d)) not in keep:
            import shutil
            shutil.rmtree(d)
    return sorted(keep)


def exports_html(t):
    """기업별 수출 추정 섹션 (exports_company.json에 있는 종목만). 정적 HTML: 등급, 최신 월, 전년 대비, 12개월, 포착률, 24개월 막대, HS6와 공장"""
    if t not in EXPFIRM:
        return ""
    c, vals, m = EXPFIRM[t]
    a = m["asof"]
    mon = lambda ym: f"{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][ym % 100 - 1]} {ym // 100}"
    f = lambda v: "-" if v is None else f"{v / 1e6:,.1f}"
    pc = lambda v: "-" if v is None else f'<span class="{"up" if v > 0 else "dn" if v < 0 else ""}">{v:,.2f}%</span>'
    mx = max(vals) if vals and max(vals) > 0 else 1
    bars = "".join(f'<rect x="{i * 12}" y="{40 - v / mx * 38:.1f}" width="9" height="{v / mx * 38:.1f}" fill="#57aefb"/>' for i, v in enumerate(vals))
    items = ", ".join(dict.fromkeys(h["item_en"] for h in c["hs6"]))
    rows = "".join(f'<tr><td class="l">HS {esc(h["hs6"])}</td><td class="v">{esc(h["item_en"])}</td></tr>' for h in c["hs6"])
    rows += "".join(f'<tr><td class="l">Plant</td><td class="v" title="{esc(s["sgg"] if s["sgg"] != "*" else "")} {esc(s["sido"])}">{esc(", ".join(x for x in (sgg_en(s["sgg"]), SIDO_EN.get(s["sido_cd"], "")) if x))}</td></tr>' for s in c["sites"])
    return f'''<div class="blk" id="exports"><div class="h">Export Estimate</div>
    <table class="st ex"><tbody>
      <tr><td class="l">Grade</td><td class="v">{c["grade"]}</td><td class="l">Latest ({mon(a)})</td><td class="v">${f(c["latest_usd"])}M</td><td class="l">YoY</td><td class="v">{pc(c["yoy_pct"])}</td></tr>
      <tr><td class="l">3M YoY</td><td class="v">{pc(c["yoy_3m_pct"])}</td><td class="l">Last 12 Months</td><td class="v">${f(c["ttm_usd"])}M</td><td class="l">Capture</td><td class="v">{c["capture_ratio"] * 100:,.1f}%</td></tr>
    </tbody></table>
    <svg class="ex-b" width="{len(vals) * 12}" height="42" role="img" aria-label="Estimated monthly exports, last 24 months">{bars}</svg>
    <table class="st ex"><tbody>{rows}</tbody></table>
    <p class="ex-n"><a href="exports.html?v=firm&amp;code={t}">Monthly Data</a> | <a href="exports-report/">Latest Export Release</a></p></div>'''


def page(r, c, ifo, ft, ins, funds, bbs, div, hold, q_slug):
    t, name, ko = r["t"], r["name"], r["ko"]
    sym = t + (".KS" if r["x"] == "KOSPI" else ".KQ")
    fye = FYE.get((ifo or {}).get("acc"), "")
    est = (ifo or {}).get("est") or ""
    hm = ((ifo or {}).get("hm") or "").strip()
    if hm and not hm.startswith("http"):
        hm = "http://" + hm
    prof = load(f"{CACHE}/profiles/{t}.json", None)
    notes = load(f"{CACHE}/notes/{t}.json", None)
    sd = stmtlib.mask(stmtlib.stmt_data(c, ft, lambda y, rc: cache_json(f"shares_{y}_{rc}").get(c)), (XC.get(t) or {}).get("bad"))
    g = GOV.get(c) or {}
    cs = CONS.get(t) or {}
    tagline = restyle(tidy_en(((prof or {}).get("tagline") or {}).get("en"), ((prof or {}).get("source") or {}).get("type"))) if prof else None
    desc = (f"{name} ({ko}, {r['x']}: {t}) stock price, chart, " + (esc(tagline) + ". " if tagline else "") +
            "Business profile, revenue mix, ownership and governance, financial statements, analyst targets and insider trading, in English.")
    yt = f"{t}.{'KS' if r['x'] == 'KOSPI' else 'KQ'}"
    if t in TOP20:
        # 시가총액 상위 20은 stockanalysis.com 종목 페이지 제목 형식(KRX:코드)으로 시험 (2026-12-31부터 2주, 21~100위와 CTR 비교)
        title = f"{name} (KRX:{t}) Stock Price, Chart & News | koreanstocks"
    else:
        title = f"{name} ({yt}) Stock Price and Quote | koreanstocks"      # 야후식 티커
    if t in TITLE_TEST:      # 2주 비교 시험 (ops/title-test.json): 상위 20 대형주만 StockAnalysis 형식
        title = f"{name} (KRX:{t}) Stock Price, Chart & News | koreanstocks"     # 회사명 + stock 검색어 (GSC: hybe stock, sk square stock)와 거래소:코드 검색어     # 거래소:코드 검색어 (kosdaq: 046120 등), stockanalysis.com의 (KRX:005930) 표기
    # 스냅숏 표: 6개 표, 각 14행. data-k 칸은 stock.js가 시세 파일과 재무 자료로 채움
    S = lambda v: "static:" + v
    snap_cols = [
        [("Index", S(", ".join(k for k in ("KOSPI 200", "KOSDAQ 150", "KRX 300") if t in IDXSET.get(k, ())) or "-")), ("Market Cap", "mcap"), ("Enterprise Value", "ev"), ("Income", "ni"), ("Sales", "sales"), ("Book/sh", "bvps"), ("Cash/sh", "cps"),
         # 주당 배당금이 주가의 25%를 넘으면 단위 오류(배당총액 기재)나 분할 전 배당으로 보고 뺌 (스크리너 dy와 같은 규칙)
         ("Dividend FY", S(f"{div['dps']:,.0f}" if div and div.get("dps") and not (r.get("price") and div["dps"] / r["price"] > 0.25) else "-")), ("Dividend %", "dy"), ("Dividend Gr. 1Y", "dg1"), ("Payout", "pay"),
         ("Market Cap ($)", "mcap_usd"), ("Fiscal Year End", S(fye or "-")), ("Founded", S(date_en(est) if re.fullmatch(r"\d{8}", est) else "-"))],
        [("P/E", "pe"), ("Industry P/E", "medpe"), ("P/S", "ps"), ("P/B", "pb"), ("P/C", "pc"), ("P/FCF", "pfcf"), ("EV/EBITDA", "evebitda"), ("EV/Sales", "evsales"),
         ("Quick Ratio", "qr"), ("Current Ratio", "cur"), ("Debt/Eq", "de"), ("LT Debt/Eq", "ltde"), ("Treasury %", "tsy"), ("Float %", "flt")],
        [("EPS (ttm)", "eps"), ("EPS Y/Y FY", "epsg"), ("Income Y/Y FY", "nig"), ("Sales Y/Y FY", "sg"), ("Sales past 2Y", "sg3"), ("Sales Q/Q", "sq"), ("Oper. Inc Q/Q", "oq"),
         ("Income Q/Q", "nq"), ("Sales YTD", "sg_ytd"), ("Oper. Inc YTD", "opg_ytd"), ("Earnings", "ed"), ("Statements", "fs"), ("Target Price", "tgt"), ("Analysts 90D", "nan")],
        [("Insider Own", "hold"), ("Insider Buys 30D", "i30"), ("Insider Buys 90D", "i90"), ("Bought 90D", "ish90"), ("Minority Own", S(f'{g["minority"]["shares_rate"]:.2f}%' if (g.get("minority") or {}).get("shares_rate") is not None else "-")),
         ("ROA", "roa"), ("ROE", "roe"), ("Gross Margin", "gm"), ("Oper. Margin", "om"), ("Profit Margin", "nm"), ("SMA20", "sma20"), ("SMA50", "sma50"), ("SMA200", "sma200"), ("Recom", "rec")],
        [("Shs Outstand", "shs"), ("Shs Float", "shsf"), ("52W High", "h52"), ("52W Low", "l52"), ("Volatility", "volw"), ("ATR (14)", "atr"), ("RSI (14)", "rsi"),
         ("Beta", "beta"), ("Gap", "gap"), ("Rel Volume", "relvol"), ("Avg Volume", "avgvol"), ("Volume", "vol"), ("Trading Value", "tval"), ("Cap Rank", "rank")],
        [("Perf Week", "pw"), ("Perf Month", "pm"), ("Perf Quarter", "pq"), ("Perf Half Y", "ph"), ("Perf YTD", "pytd"), ("Perf Year", "py"), ("Perf 3Y", "p3y"), ("Perf 5Y", "p5y"),
         ("Prev Close", "prev"), ("Open", "open"), ("Day Range", "range"), ("Change from Open", "open_chg"), ("Price", "price"), ("Change %", "chg")],
    ]
    # 검색엔진이 보는 정적 HTML에도 값이 있게: 전일 종가 기준(하루에 한 번만 바뀜) 시가총액, P/E, 전일 종가.
    # 현재가 기준 값을 넣으면 시세 갱신마다 모든 페이지가 다시 쓰이므로 넣지 않음. 방문자 화면은 stock.js가 현재 값으로 바꿈
    def _krw(v, cur):
        a = abs(v)
        return cur + (f"{v / 1e12:,.2f}T" if a >= 1e12 else f"{v / 1e9:,.2f}B" if a >= 1e9 else f"{v / 1e6:,.2f}M" if a >= 1e6 else f"{v:,.0f}")
    pre = {}
    pv, px = r.get("prev"), r.get("price")
    if pv and px:
        k_ = pv / px
        if r.get("mcap"):
            pre["mcap"] = esc(_krw(r["mcap"] * k_, "\u20a9"))
        if r.get("mcap_usd"):
            pre["mcap_usd"] = esc(_krw(r["mcap_usd"] * k_, "$"))
        if r.get("pe") and r.get("eps") and r["eps"] > 0:
            pre["pe"] = f"{pv / r['eps']:,.2f}"     # P/E = 전일 종가 / EPS(ttm). 반올림된 비율에 배율을 곱하지 않아 장중에 흔들리지 않음
        pre["prev"] = f"{pv:,.0f}"
        pre.update(static_snap(r, sd, k_, pv, (div or {}).get("dps")))
    snap_html = '<div class="snapw">' + "".join(
        "<table><tbody>" + "".join(
            (f'<tr><td class="l">{esc(lab)}</td><td class="v">{esc(k[7:])}</td></tr>' if k.startswith("static:") else f'<tr><td class="l">{esc(lab)}</td><td class="v" data-k="{k}">{pre.get(k) or "-"}</td></tr>')
            for lab, k in col) + "</tbody></table>" for col in snap_cols) + "</div>"
    # 머리말
    co_link = f'<a class="co" href="{esc(hm)}" target="_blank" rel="noopener nofollow">{esc(name)}</a>' if hm and re.match(r"https?://[\w.-]+", hm) else f'<span class="co">{esc(name)}</span>'
    logo = f'<span class="logo" style="position:relative">{esc(t[0])}<img src="{LOGO.format(t)}" alt="" loading="lazy" style="position:absolute;inset:0" onerror="this.remove()"></span>'
    tabs = [("overview", "Overview"), ("statements", "Financials"), ("news", "News")] + ([("analyst", "Analyst Ratings")] if cs.get("hist") else []) + \
           ([("insiders", "Insider Trading")] if ins else []) + ([("contracts", "Contracts")] if CONTRACTS.get(t) else []) + ([("compare", "Compare")] if t in ROWS_T and any(x in ROWS_T for x in PEERS.get(t, [])) else []) + ([("governance", "Governance")] if g.get("holders") else []) + [("profile", "Profile")]
    tabs_html = "".join(f'<a href="/stock/{t}/#{k}"{" class=on" if k == "overview" else ""}>{v}</a>' for k, v in tabs) + (
        f'<a href="/stock/{t}/#exports">Exports</a>' if t in EXPFIRM else f'<a href="exports.html?i={t}">Exports</a>' if t in EXPCO else "")
    cap = r.get("mcap") or 0
    cu = r.get("mcap_usd") or 0
    szi = 0 if cu >= 200e9 else 1 if cu >= 10e9 else 2 if cu >= 2e9 else 3 if cu >= 300e6 else 4 if cu >= 50e6 else 5
    size = ("Mega", "Large", "Mid", "Small", "Micro", "Nano")[szi]
    sec_h = f'list/{LIST_SEC[r["sec"]]}/' if r.get("sec") in LIST_SEC else f'screener.html?sec={quote(r.get("sec") or "")}'
    ind_h = f'list/{LIST_IND[r["ind"]]}/' if r.get("ind") in LIST_IND else f'screener.html?ind={quote(r.get("ind") or "")}'
    cats = (f'<a href="{sec_h}">{esc(r["sec"] or "")}</a>' if r.get("sec") else "") + \
           (f'<a href="{ind_h}">{esc(r["ind"] or "")}</a>' if r.get("ind") else "") + \
           f'<a href="screener.html?f=geo_0">South Korea</a><a href="screener.html?f=cap_{szi}">{size}</a><a href="screener.html?f=exch_{0 if r["x"] == "KOSPI" else 1}">{r["x"]}</a>'
    # 애널리스트 (한경 컨센서스)
    ana_html = ""
    if cs.get("hist"):
        rec = cs.get("rec")
        lab = "-" if rec is None else "Strong Buy" if rec < 1.5 else "Buy" if rec < 2.5 else "Hold" if rec < 3.5 else "Sell" if rec < 4.5 else "Strong Sell"
        tot = (cs.get("buy") or 0) + (cs.get("hold") or 0) + (cs.get("sell") or 0)
        dist = (f'<div><span class="k">Rating Distribution</span><span class="dist"><i style="width:{cs["buy"] / tot * 100:.1f}%;background:#00a449"></i><i style="width:{cs["hold"] / tot * 100:.1f}%;background:#a3a8b9"></i>'
                f'<i style="width:{cs["sell"] / tot * 100:.1f}%;background:#fb5057"></i></span><span class="dl">{cs["buy"]} Buy, {cs["hold"]} Hold, {cs["sell"]} Sell</span></div>') if tot else ""
        summ = (f'<div class="sum"><div><span class="k">Consensus</span><span class="v {"up" if rec and rec < 2.5 else "dn" if rec and rec >= 3.5 else ""}">{lab}</span></div>'
                f'<div><span class="k">Avg. Price Target</span><span class="v">{"&#8361;" + format(cs["tgt"], ",") if cs.get("tgt") else "-"}</span></div>'
                f'<div><span class="k">Implied Upside</span><span class="v" id="upside" data-tgt="{cs.get("tgt") or ""}">-</span></div>'
                f'<div><span class="k">Analysts</span><span class="v">{cs.get("n") or 0}<small>brokers, last 90 days</small></span></div>{dist}</div>')
        rows_a = []
        for h in cs["hist"][:20]:
            kind = {"up": "up", "down": "dn", "init": "nt"}.get(h["act"], "")
            act = {"up": '<span class="lbl up">Upgrade</span>', "down": '<span class="lbl dn">Downgrade</span>', "init": '<span class="lbl nt">Initiated</span>'}.get(h["act"], '<span class="lbl nt">Reiterated</span>')
            rc = (esc(rating_en(h["po"])) + " &rarr; " if h.get("po") and rating_en(h["po"]) != rating_en(h["o"]) else "") + esc(rating_en(h["o"]))
            pt = (f'&#8361;{h["pp"]:,} &rarr; &#8361;{h["p"]:,}' if (h.get("pp") and h.get("p") and h["pp"] != h["p"]) else (f'&#8361;{h["p"]:,}' if h.get("p") else ""))
            org = org_en(h["b"])
            ti = h.get("en") or h.get("ti") or ""
            rows_a.append(f'<tr class="{kind}"><td>{date_en(h["d"].replace("-", ""))}</td><td>{act}</td><td class="c2"><span class="org"><i>{esc(org[:1])}</i>'
                          f'<a href="https://consensus.hankyung.com/analysis/downpdf?report_idx={h["i"]}" target="_blank" rel="noopener nofollow" title="{esc(ti)}" style="color:inherit">{esc(org)}</a></span></td>'
                          f'<td class="c2">{rc}</td><td class="c2">{pt}</td><td data-tgt="{h.get("p") or ""}"></td></tr>')
        ana_html = (f'<div class="blk an" id="analyst">{summ}<div class="fade cut" id="anf"><table class="st bd"><colgroup><col style="width:12.2%"><col style="width:11%"><col style="width:23.7%"><col style="width:23.4%"><col style="width:16.6%"><col></colgroup>'
                    '<thead><tr><th>Date</th><th>Action</th><th>Analyst</th><th>Rating Change</th><th>Price Target Change</th><th>Implied Upside</th></tr></thead><tbody>' + "".join(rows_a) + '</tbody></table></div>'
                    + ('<button class="more" type="button" data-more="anf"><svg width="16" height="16" viewBox="0 0 16 16"><path d="M4.5 6l3.5 3.5L11.5 6z"/></svg>Show Previous Ratings</button>' if len(rows_a) > 9 else "") + '</div>')
    # 내부자 매수 (DART)
    ins_rows = []
    for x in ins[:100]:
        try:
            big = float(str(x.get("irds_rate")).replace(",", "")) >= 1
        except Exception:
            big = False
        own = (x.get("repror") or "").strip()      # Finviz: 내부자 이름은 그 사람의 거래 목록(insidertrading?oc=)으로 연결
        own_td = f'<a class="tl" href="insider.html?oc={quote(own)}&amp;t={t}">{esc(person(own))}</a>' if own else ""
        ins_rows.append(f'<tr class="{"b2" if big else "b"}"><td class="ell2">{own_td}</td><td class="ell2">{esc(role_en(x))}</td><td>{date_short(x["rcept_dt"])}</td>'
                        f'<td class="c">{METHOD_FV.get(x.get("method"), "Buy")}</td><td class="r">{n0(x.get("irds_cnt"))}</td><td class="r">{n0(x.get("total_cnt")) or "-"}</td>'
                        f'<td class="r">{pct(x.get("irds_rate")) or "-"}</td><td class="r">{pct(x.get("hold_rate")) if float(x.get("hold_rate") or 0) > 0 else "-"}</td>'
                        f'<td class="r"><a href="{dart(x.get("rcept_no"))}" target="_blank" rel="noopener">{date_short(x["rcept_dt"])}</a></td></tr>')
    ins_html = ""
    if ins_rows:
        ins_html = ('<div class="blk" id="insiders"><div class="iv"><div class="ttl">Insider Buying Volume</div><div class="cw"><canvas id="ivc"></canvas></div></div>'
                    '<table class="st bd ins"><colgroup><col style="width:18%"><col style="width:17%"><col style="width:8%"><col style="width:11%"><col><col><col><col><col style="width:9%"></colgroup>'
                    '<thead><tr><th>Insider Trading</th><th>Relationship</th><th>Date</th><th class="c">Transaction</th><th class="r">#Shares</th><th class="r">#Shares Total</th><th class="r">% Bought</th><th class="r">% Owned</th><th class="r">Filing</th></tr></thead><tbody>'
                    + "".join(ins_rows) + "</tbody></table></div>")
    # 페이지 자료 (재무, 내부자 매수, 공시, 컨센서스)
    fl = FILINGS.get(t) or []
    # 뉴스 표 자리에 최근 DART 공시를 정적 HTML로 (뉴스가 없는 종목도 빈 칸이 아니게, 검색엔진도 읽음). 뉴스가 오면 stock.js가 뉴스로 바꿈
    _mon = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    _last = ""
    nws_rows = []
    for d, no, nm, en, who in fl[:30]:
        day = f"{_mon[int(d[4:6]) - 1]}-{d[6:8]}-{d[2:4]}"
        nws_rows.append(f'<tr><td class="t">{day if day != _last else ""}</td><td><a href="{dart(no)}" target="_blank" rel="noopener" title="{esc(nm)}">{esc(en or nm)}</a></td></tr>')
        _last = day
    nws_static = "".join(nws_rows)
    data = {"st": sd, "ins": [[ymd(x["rcept_dt"]), float(str(x.get("irds_cnt") or 0).replace(",", "") or 0)] for x in ins[:300]],
            "fil": [[d, no, en] for d, no, nm, en, who in fl[:40]], "ed": [d for d, no, nm, en, who in fl if "잠정)실적" in nm.replace(" ", "")][:8],
            "rt": [[h["d"], h["act"]] for h in (cs.get("hist") or [])][:30],
            "peers": [[p, NAMES.get(p, "")] + (list(BOX[p]) if p in BOX else []) for p in PEERS.get(t, [])]}
    seg = (prof or {}).get("segments") or {}
    yr = re.search(r"(20\d\d)", ((seg.get("basis") or {}).get("en") or ""))
    if seg.get("items") and yr:
        data["seg"] = {"year": yr.group(1), "items": [[desource(x.get("en") or ""), x.get("pct")] for x in seg["items"] if x.get("pct")]}
    # 사업보고서 매출 표의 부문별, 지역별 매출: 표 합계가 같은 해 DART 손익계산서 매출액과 2% 안에서 맞을 때만
    bz = BIZ.get(t) or {}
    revs = {y["p"].replace("FY ", ""): (y.get("v") or {}).get("rev") for y in ((sd or {}).get("y") or [])}
    for k in ("seg", "reg"):
        b = bz.get(k) or {}
        rev = revs.get(str(bz.get("fy")))
        # 표의 단위가 본문에 없어 잘못 읽힌 경우도 있으므로 1, 천, 백만, 억 배 중 하나로 매출액과 맞으면 채택 (비율만 쓰므로 단위는 결과에 영향 없음)
        if not b.get("items") or not rev or not b.get("total") or not any(abs(b["total"] * f / rev - 1) <= 0.02 for f in (1, 1e3, 1e6, 1e8)):
            continue
        items = [[BIZ_EN.get(n) or (n if not re.search(r"[가-힣]", n) else None), v / b["total"] * 100] for n, v in b["items"] if v > 0]
        if any(n is None for n, _ in items):
            continue          # 영문 이름이 아직 없으면 싣지 않음 (다음 번역 뒤에)
        if any(not re.search(r"[A-Za-z가-힣]", n) for n, _ in items):
            continue          # 이름이 숫자나 비율뿐이면 라벨 열을 잘못 읽은 표
        items.sort(key=lambda x: -x[1])
        if len(items) > 8:
            items = items[:7] + [["Other", sum(x[1] for x in items[7:])]]
        data["dseg" if k == "seg" else "dreg"] = {"year": str(bz["fy"]), "items": [[desource(n), round(p, 3)] for n, p in items]}
    ld = {"@context": "https://schema.org", "@type": "Corporation", "name": name, "alternateName": [ko, yt], "tickerSymbol": f"{r['x']}:{t}", "url": f"{SITE}/stock/{t}/",
          "address": {"@type": "PostalAddress", "addressCountry": "KR"}}
    if tagline:
        ld["description"] = tagline
    legal = re.sub(r"\s+", " ", ((ifo or {}).get("en") or "")).strip()
    if legal and legal.lower() != name.lower():
        ld["legalName"] = legal
    prof_block = profile_html(t, name, ko, prof, notes)
    if not prof or not (prof.get("overview") or {}).get("en"):
        # 사업 개요가 아직 없으면 (finviz.com 회사 소개 자리) DART 기업개황과 스크리너 분류에서 확인되는 사실만으로 한 문단
        bits = [f"{esc(name)} (<span lang=\"ko\">{esc(ko)}</span>) is listed on the {r['x']} market of the Korea Exchange under the ticker {t}."]
        cls_ = ", ".join(x for x in (r.get("sec"), r.get("ind")) if x)
        if cls_:
            bits.append(f"In the koreanstocks screener it is classified under {esc(cls_)}.")
        if legal and legal.lower() != name.lower():
            bits.append(f"Its registered English name is {esc(legal.rstrip('.'))}.")
        ceos_ = ceo_names((ifo or {}).get("ceo"))
        if re.fullmatch(r"\d{8}", est):
            bits.append(f"The company was established on {date_en(est)}" + (f" and its {ceo_txt(ceos_)}." if ceos_ else "."))
        elif ceos_:
            bits.append(f"Its {ceo_txt(ceos_)}.")
        if fye:
            bits.append(f"Its fiscal year ends in {fye}.")
        prof_block = f'<div class="bp"><p>{" ".join(bits)}</p></div>' + prof_block
    facts = [("Company", f'{esc(name)} <span lang="ko">{esc(ko)}</span>'), ("Listing", f"{r['x']}: {t}" + (f", {ADR[t][1]}: {ADR[t][0]} (ADR)" if t in ADR else "")), ("Industry", esc(", ".join(x for x in (r["sec"], r["ind"]) if x)))]
    ew = (EWY.get("w") or {}).get(t)
    if ew is not None:
        a_ = EWY.get("asof") or ""
        mon_ = (["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][int(a_[5:7]) - 1] + " " + a_[:4]) if re.match(r"\d{4}-\d{2}", a_) else ""
        facts.append((f"EWY Weight ({mon_})" if mon_ else "EWY Weight", f"{ew:.2f}%"))
    ceos = ceo_names((ifo or {}).get("ceo"))
    if ceos:
        facts.append(("Chief executive", esc(", ".join(ceos))))
    if re.fullmatch(r"\d{8}", est):
        facts.append(("Founded", date_en(est)))
    if hm and re.match(r"https?://[\w.-]+", hm):
        facts.append(("Website", f'<a href="{esc(hm)}" target="_blank" rel="noopener nofollow">{esc(re.sub(r"^https?://(www\.)?", "", hm).rstrip("/"))}</a>'))
    facts_html = '<div class="lnk" style="height:auto;flex-wrap:wrap;justify-content:flex-start;gap:4px 24px;margin-top:8px;color:var(--mut)">' + "".join(f'<span>{k}: <span style="color:var(--tx2)">{v}</span></span>' for k, v in facts) + "</div>"
    # Held by: ETFs holding the stock, largest weight first (finviz.com shows ETFs here)
    hb = (HELDBY.get("by") or {}).get(t) or []
    # Peers: written into the page like finviz.com (plain links in the HTML), same markup stock.js used to add
    peer_tk = "".join((f'<span class="tkh"{boxover(e)}>' if e in BOX else '') + f'<a class="tk" href="stock/{e}/"' + ('' if e in BOX else f' title="{esc(NAMES.get(e, ""))}"') + f'><i>{e[0]}<img src="https://ssl.pstatic.net/imgstock/fn/real/logo/stock/Stock{e}.svg" alt="" width="14" height="14" loading="lazy" onerror="this.remove()"></i>{e}</a>' + ('</span>' if e in BOX else '') for e in PEERS.get(t, []))
    hold_tk = "".join(f'<span class="tkh"{boxover(e)}><a class="tk" href="/stock/{e}/">{e}</a></span>' if e in BOX else f'<a class="tk" href="/stock/{e}/" title="{esc((HELDBY["etfs"].get(e) or [""])[0])}: {w:.2f}%">{e}</a>' for e, w in hb[:8])
    has = [("business profile", bool(prof and (prof.get("overview") or {}).get("en"))),
           ("revenue mix", bool((prof and (prof.get("segments") or {}).get("items")) or data.get("dseg") or data.get("dreg"))),
           ("ownership and governance", bool(g.get("holders"))), ("financial statements", bool(sd)),
           ("analyst targets", bool(cs.get("hist"))), ("insider trading", bool(ins))]
    have = [k for k, v in has if v]
    # 검색 결과 설명문: 회사가 하는 일(사업 개요 한 줄)과 전일 종가 기준 시가총액, P/E를 앞에 (검색 CTR 개선, 값은 하루 한 번만 바뀜)
    nums = ", ".join(x for x in ((f"market cap {pre['mcap']}" if pre.get("mcap") else ""), (f"P/E {pre['pe']}" if pre.get("pe") else "")) if x)
    # 티커와 전일 종가를 맨 앞에 (검색어 stock ticker for samsung, samsung share price: 1~2위인데 클릭 0)
    px_ = f"Share price \u20a9{pre['prev']}" if pre.get("prev") else ""
    nums = ", ".join(x for x in (px_, (f"market cap {pre['mcap']}" if pre.get("mcap") else ""), (f"P/E {pre['pe']}" if pre.get("pe") else "")) if x)
    if t in TOP300 and pre.get("prev") and r.get("mcap_usd") and r.get("mcap"):
        usd = r["prev"] * r["mcap_usd"] / r["mcap"]
        px_ = f"Share price \u20a9{pre['prev']} (${usd:,.2f})"
        nums = ", ".join(x for x in (px_, (f"market cap {pre['mcap']} ({pre.get('mcap_usd', '')})" if pre.get("mcap") else ""), (f"P/E {pre['pe']}" if pre.get("pe") else "")) if x)
        extra = "Financials" + (", export estimates" if t in EXPFIRM else "") + " and insider trades in English."
        dy_ = r["dy"] * r["price"] / r["prev"] if r.get("dy") and r.get("price") and r.get("prev") else None     # 전일 종가 기준 (장중에 바뀌지 않게)
        parts = [f"\u20a9{pre['prev']} (${usd:,.2f})", f"market cap {pre.get('mcap_usd') or pre.get('mcap')}"] + ([f"P/E {pre['pe']}"] if pre.get("pe") else []) + ([f"dividend yield {dy_:,.2f}%"] if dy_ else [])
        desc = f"{name} ({yt}) stock: " + ", ".join(parts) + ". " + extra
        if len(desc) > 180:
            desc = f"{name} ({yt}) stock: " + ", ".join(parts) + "."
    else:
        desc = (f"{name} ({yt}) stock ticker: {t} on {r['x']}. " + (nums + " at the previous close. " if nums else "") +
            (tagline.rstrip(".") + ". " if tagline else "") +
            "Chart" + (", " + ", ".join(have[:-1]) + (" and " if len(have) > 1 else "") + have[-1] if have else "") + " in English.")
    desc = _ko_text(desource(desc))          # 검색 설명문에도 한글, 출처 표현을 남기지 않음
    # 이동 경로 구조화 데이터 (stockanalysis.com 종목 페이지의 BreadcrumbList와 같은 방식, 하위 주소와 같은 첫 단계)
    bc_items = [("Stocks", SITE + "/screener.html")]
    if r.get("sec") in LIST_SEC:
        bc_items.append((r["sec"], f"{SITE}/list/{LIST_SEC[r['sec']]}/"))
    bc_items.append((f"{name} ({t})", f"{SITE}/stock/{t}/"))
    bc_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n_, "item": u_} for i, (n_, u_) in enumerate(bc_items)]}
    body = f"""<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}" />
<link rel="canonical" href="{SITE}/stock/{t}/" />
<meta property="og:title" content="{esc(name)} ({t}) | koreanstocks" />
<meta property="og:description" content="{esc(desc)}" />
<meta property="og:url" content="{SITE}/stock/{t}/" />
<link rel="stylesheet" href="stock/stock.css?v=10" />
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(bc_ld, ensure_ascii=False)}</script>
{ADS_HEAD}</head>
<body data-t="{t}" data-sym="{sym}" data-en="{esc(re.sub(r"[^A-Za-z0-9 .&'-]", "", name).strip())}" data-q="{q_slug}" data-ind="{esc(r['ind'] or '')}" data-x="{r['x']}">
{HEADER.replace("__SELF__", f"/stock/{t}/").replace('href="/ko/" data-lang="ko"', f'href="/ko/screener.html?t={t}" rel="nofollow" data-lang="ko"')}
<main class="qp" id="overview">
  <div class="qh">
    <div class="ql">{logo}<h1 class="hq"><span class="tk">{t}</span>{co_link}<span class="ko" lang="ko">{esc(ko)}</span></h1></div>
    <div class="qr"><span class="px" id="price">&nbsp;</span><div class="pi"><span class="d" id="asof"></span><span class="c" id="chg"></span></div></div>
  </div>
  <div class="qtabs"><nav aria-label="Sections">{tabs_html}</nav><div class="cats">{cats}</div></div>
  <div class="why" id="why" hidden></div>
  <section class="ch" id="chart">
    <div class="tb">
      <div class="grp"><a class="btn" href="screener.html?t={t}" rel="nofollow" title="Open in the screener"><svg width="16" height="16" viewBox="0 0 16 16"><path d="M2 3h12v1.5H2zm2 4.25h8v1.5H4zm2 4.25h4V13H6z"/></svg>Screen</a><a class="btn" href="watchlist.html?add={t}" rel="nofollow" title="Add to watchlist"><svg width="16" height="16" viewBox="0 0 16 16"><path d="M8 1.5l1.9 4 4.4.5-3.3 3 .9 4.4L8 11.2l-3.9 2.2.9-4.4-3.3-3 4.4-.5z"/></svg>Watchlist</a></div>
      <div class="grp"><button class="btn ol" type="button" id="ctype">Candle</button>{''.join(f'<button type="button" class="tf" data-v="{v}">{l}</button>' for v, l in (("i", "Intraday"), ("d", "Daily"), ("w", "Weekly"), ("m", "Monthly")))}</div>
      <div class="grp"><button class="btn ic" type="button" id="creset" title="Reset zoom"><svg width="16" height="16" viewBox="0 0 16 16"><path d="M8 2a6 6 0 1 1-5.66 8h1.6A4.5 4.5 0 1 0 4.6 4.6L6.5 6.5H1.5v-5l2.03 2.03A5.98 5.98 0 0 1 8 2z"/></svg></button><a class="btn" href="map.html?m={r['x'].lower()}"><svg width="16" height="16" viewBox="0 0 16 16"><path d="M2 2h5v5H2zm7 0h5v3H9zm0 4h5v8H9zM2 8h5v6H2z"/></svg>Map</a></div>
    </div>
    <div class="pane" id="pane"><canvas id="cv"></canvas><div class="leg" id="cleg"></div><div class="zm"><button type="button" data-z="-1" title="Zoom out">&minus;</button><button type="button" data-z="1" title="Zoom in">+</button></div></div>
  </section>
  <div class="ad" data-ad="leader" hidden style="margin-bottom:16px"></div>
  <div class="lnk"><div class="row" id="peers"{'' if peer_tk else ' hidden'}><a href="{('screener.html?t=' + ','.join([t] + PEERS.get(t, []))) if PEERS.get(t) else 'screener.html?ind=' + quote(r['ind'] or '')}">Peers</a>{peer_tk}</div><div class="row">{(f'<a href="etf.html?ft=etf">Held by</a>' + hold_tk) if hold_tk else ''}</div><a class="to" href="#statements">Scroll to Statements &darr;</a></div>
  {snap_html}
  <div class="fa" id="fa"><div class="hd"><div class="seg" data-g="fa"><p>Timeframe</p><button type="button" data-v="y" class="on">Annual</button><button type="button" data-v="q">Quarterly</button></div></div>
    <div class="box"><div><canvas data-f="eps"></canvas></div><div><canvas data-f="rev"></canvas></div><div><canvas data-f="shs"></canvas></div></div></div>
  {ana_html}
  <div class="blk nw cut" id="news"{'' if nws_static else ' hidden'}><div class="l"><table><tbody id="nws">{nws_static}</tbody></table></div><div class="r"><div class="ad" data-ad="rect" hidden style="margin-bottom:10px"></div><div class="h">Latest Filings</div><div class="bx"><table class="st"><tbody id="filr"></tbody></table></div></div></div>
  <button class="more" type="button" id="newsmore" hidden><svg width="16" height="16" viewBox="0 0 16 16"><path d="M4.5 6l3.5 3.5L11.5 6z"/></svg>Show Previous News</button>
  <div class="blk" id="statements"{'' if sd else ' hidden'}>
    <div class="sk" id="sk"><div class="hd"><span>Revenue &amp; Expenses Breakdown</span><label>Fiscal Year <select id="sky"></select></label></div><div class="cv"><canvas id="skc"></canvas></div></div>
    <div class="stc"><span class="lk"><a href="#" data-s="is" class="on">Income Statement</a> &bull; <a href="#" data-s="bs">Balance Sheet</a> &bull; <a href="#" data-s="cf">Cash Flow</a></span>
      <div class="rt"><div class="seg" data-g="dm"><p>Data</p><button type="button" data-v="g">YoY Growth</button><button type="button" data-v="p">YoY Growth %</button></div>
      <div class="seg" data-g="tf"><p>Timeframe</p><button type="button" data-v="y" class="on">Annual</button><button type="button" data-v="q">Quarterly</button></div>
      <button type="button" data-cur aria-label="Currency"></button>
      <button class="ex" type="button" data-copy="#stt">Copy Table</button>
      <button class="ex" type="button" id="csv"><svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor"><path d="M7.25 1h1.5v7.19l2.47-2.47 1.06 1.06L8 11.06 3.72 6.78l1.06-1.06 2.47 2.47zM2 13h12v1.5H2z"/></svg>Export</button></div></div>
    <div class="stw"><table class="stt" id="stt">{static_is(sd)}</table></div>
    {cagr_html(sd)}
{f'<div class="stf"><a href="stock/{t}/financials/">Annual Statements</a></div>' if t in SUB and static_is(sd) else ""}
  </div>
  {exports_html(t).replace('">Monthly Data</a> |', f'">Monthly Data</a>' + (f' | <a href="stock/{t}/exports/">Export Estimates</a>' if t in SUB else "") + " |")}
  {ins_html}
  {contracts_html(t) + (f'<div class="stf"><a href="stock/{t}/contracts/">All {len(CONTRACTS[t])} supply contracts</a></div>' if t in SUB and CONTRACTS.get(t) else "")}
  {valuation_html(t)}
  {compare_html(t)}
  {gov_html(c, r)}
  <div class="blk" id="profile">{prof_block}{facts_html}</div>
  <div class="ad" data-ad="wide" hidden style="margin-top:16px"></div>
  <script type="application/json" id="qd">{json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}</script>
</main>
{FOOTER}
<script src="fv.js?v=12"></script>
<script src="stock/stock.js?v=14"></script>
</body>
</html>
"""
    return HEAD + body


def main():
    global FIN, EN, HEAD, HEADER, FOOTER, INS_START
    scr = load("docs/screener.json")
    if not scr:
        raise SystemExit("docs/screener.json 없음")
    F = scr["meta"]["fields"]
    rows = [dict(zip(F, x)) for x in scr["rows"]]
    TOP.clear()
    TOP.update(r["t"] for r in sorted(rows, key=lambda r: -(r.get("mcap") or 0))[:100])
    TOP20.update(r["t"] for r in sorted(rows, key=lambda r: -(r.get("mcap") or 0))[:20])
    TOP300.update(r["t"] for r in sorted(rows, key=lambda r: -(r.get("mcap") or 0))[:1000])      # 이름은 300이지만 상위 1,000까지 (7차)
    SUB.update(r["t"] for r in sorted(rows, key=lambda r: -(r.get("mcap") or 0))[:200])
    LIST_IND.clear(); LIST_SEC.clear()
    _i, _s = listslug.targets(rows)
    LIST_IND.update(_i); LIST_SEC.update(_s)
    fy = scr["meta"].get("fy") or dt.date.today().year - 1
    corps = load(f"{CACHE}/corps.json", {})
    info = load(f"{CACHE}/company.json", {})
    by_t = {v["stock"]: c for c, v in corps.items()}
    FIN = {}
    for fn in os.listdir(CACHE):
        if fn.startswith("fin") and fn.endswith(".json"):
            FIN[fn[:-5]] = load(f"{CACHE}/{fn}", {})
    divs = load(f"{CACHE}/div_{fy}_11011.json", {})
    holders = {}
    for rc in ("11011", "11012", "11013", "11014"):      # 뒤에 읽는 최근 보고서가 앞의 것을 덮어씀
        y = fy if rc == "11011" else fy + 1
        for c, v in (load(f"{CACHE}/holder_{y}_{rc}.json", {}) or {}).items():
            if v and v.get("pct"):
                holders[c] = v
    EN = load("docs/i18n_en.json", {}) or {}
    ins_all = (load("docs/insider.json", {}) or {}).get("disclosures", [])
    INS_START = min((x["rcept_dt"] for x in ins_all), default="")
    funds_all = (load("docs/data.json", {}) or {}).get("disclosures", []) + (load("docs/archive.json", {}) or {}).get("disclosures", [])
    bb_all = (load("docs/buyback.json", {}) or {}).get("entries", [])
    group = lambda xs: {k: sorted([x for x in xs if x.get("corp_code") == k], key=lambda x: (ymd(x["rcept_dt"]), x.get("rcept_no", "")), reverse=True) for k in {x.get("corp_code") for x in xs}}
    INS, FUNDS, BBS = group(ins_all), group(funds_all), group(bb_all)
    # 같은 공시가 data.json과 archive.json에 모두 있으면 하나만
    for k, v in FUNDS.items():
        seen, out = set(), []
        for x in v:
            if x["rcept_no"] not in seen:
                seen.add(x["rcept_no"]); out.append(x)
        FUNDS[k] = out
    HEAD, HEADER, FOOTER = shell()
    global CONS, FILINGS
    CONS = load(f"{CACHE}/consensus_summary.json", {}) or {}
    FILINGS = load(f"{CACHE}/filings.json", {}) or {}
    stmtlib.stmt_load(CACHE)
    stmtlib.load_rates(CACHE)
    GOV.update(load(f"{CACHE}/gov.json", {}) or {})
    XC.update(load(f"{CACHE}/xcheck.json", {}) or {})
    HELDBY.update(load("docs/heldby.json", {}) or {})
    CONTRACTS.update(((load(f"{CACHE}/contracts.json", {}) or {}).get("by")) or {})
    EXPCO.update(c["t"] for c in (load("docs/exports_co.json", {}) or {}).get("cos", []))
    STYLE.update(load(f"{CACHE}/profile_style.json", {}) or {})
    ef = load("docs/exports_company.json", {}) or {}
    for c in ef.get("companies", []):
        EXPFIRM[c["code"]] = (c, [r[2] for r in ef.get("rows", []) if r[0] == c["code"]], ef["meta"])
    BIZ.update(load(f"{CACHE}/biz_seg.json", {}) or {})
    BIZ_EN.update(load(f"{CACHE}/biz_en.json", {}) or {})
    for k, v in (HELDBY.get("idx") or {}).items():
        IDXSET[k] = set(v)
    global KO2EN, CJ
    CJ = {}
    KO2EN = {}
    for x in rows:
        if x.get("ko") and x.get("name"):
            KO2EN[re.sub(r"\s+", "", x["ko"])] = x["name"]

    global PEERS
    PEERS = peerlib.build(rows, load(f"{CACHE}/peers_manual.json", {}) or {}, load(f"{CACHE}/biz_text.json", {}) or {})
    NAMES.update({r["t"]: r.get("name") or r.get("ko") or "" for r in rows})
    ROWS_T.update({r["t"]: r for r in rows})
    EWY.update(load("docs/ewy.json", {}) or {})
    ENTITY_EN.update(load(f"{CACHE}/entity_en.json", {}) or {})
    ind_medians(rows)
    load_lists()
    for r in rows:
        if r.get("name"):
            BOX[r["t"]] = (r["name"], r.get("ind") or "", slug(r.get("ind")), r["t"] + (".KS" if r["x"] == "KOSPI" else ".KQ"))
    _etf = load("docs/etf.json") or {}
    for x in _etf.get("rows", []):
        e = dict(zip(_etf["meta"]["fields"], x))
        if e.get("name") and e["t"] not in BOX:
            BOX[e["t"]] = (e["name"], "Exchange Traded Fund", "etf", e["t"] + ".KS")

    # 1) 업종별 시세 묶음 (시장별 시가총액 순위, 업종 PER 중앙값 포함)
    rank = {}
    for mk in ("KOSPI", "KOSDAQ"):
        for i, r in enumerate(sorted([r for r in rows if r["x"] == mk and r.get("mcap")], key=lambda r: -r["mcap"])):
            rank[r["t"]] = i + 1
    meta = {k: scr["meta"].get(k) for k in ("updated", "asof", "intraday", "fx")}
    meta["counts"] = {mk: sum(1 for r in rows if r["x"] == mk and r.get("mcap")) for mk in ("KOSPI", "KOSDAQ")}
    shards = {}
    for r in rows:
        r["rank"] = rank.get(r["t"])
        shards.setdefault(slug(r.get("ind")), []).append(r)
    qn = 0
    for s, rs in shards.items():
        pes = sorted(r["pe"] for r in rs if r.get("pe"))
        med = (pes[len(pes) // 2] if len(pes) % 2 else (pes[len(pes) // 2 - 1] + pes[len(pes) // 2]) / 2) if pes else None
        doc = {"meta": dict(meta, ind=rs[0].get("ind"), medpe=round(med, 2) if med else None, fields=QF),
               "rows": [[r.get(k) for k in QF] for r in sorted(rs, key=lambda r: -(r.get("mcap") or 0))]}
        qn += write_if_changed(f"{Q_DIR}/{s}.json", json.dumps(doc, ensure_ascii=False, separators=(",", ":")))

    # 머리말 검색창용 종목 목록 (코드, 영문명, 한글명, 시장, 업종), 시가총액 순
    srch = [[r["t"], r.get("name") or "", r.get("ko") or "", r.get("x") or "", r.get("ind") or ""]
            for r in sorted(rows, key=lambda r: -(r.get("mcap") or 0)) if by_t.get(r["t"])]
    # ETF도 같은 검색창에서 (종목 뒤에, 순자산 순)
    etf = load("docs/etf.json") or {}
    erows = [dict(zip(etf["meta"]["fields"], x)) for x in etf.get("rows", [])] if etf else []
    seen = {x[0] for x in srch}
    srch += [[e["t"], e.get("name") or "", e.get("ko") or "", "ETF", e.get("cat") or ""] for e in erows if e["t"] not in seen]
    write_if_changed(f"{OUT_DIR}/search.json", json.dumps(srch, ensure_ascii=False, separators=(",", ":")))

    CMP_SLUGS[:] = cmp_pairs()
    # 2) 종목 페이지: 내용이 바뀐 것만 다시 씀
    changed = 0
    LASTMOD = load(f"{CACHE}/page_lastmod.json", {}) or {}
    for r in rows:
        c = by_t.get(r["t"])
        if not c:
            continue
        ifo = info.get(c, {})
        ft = financial_table(c, fy, ifo.get("acc"))
        text = en_only(nodash(page(r, c, ifo, ft, INS.get(c, []), FUNDS.get(c, []), BBS.get(c, []), divs.get(c), holders.get(c), slug(r.get("ind")))))
        if r["t"] in SUB:
            SUBS[r["t"]] = sub_pages(r, stmtlib.mask(stmtlib.stmt_data(c, ft, lambda y, rc: cache_json(f"shares_{y}_{rc}").get(c)), (XC.get(r["t"]) or {}).get("bad")))
        if write_if_changed(f"{OUT_DIR}/{r['t']}/index.html", text):
            changed += 1
            LASTMOD[r["t"]] = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
    save_json(f"{CACHE}/page_lastmod.json", LASTMOD)

    # 2-1) 내부자 거래 페이지(insider.html)의 표를 정적 HTML로도 채움: 최근 장내 매수 50건 (검색엔진용. 화면은 스크립트가 같은 표로 다시 그림)
    try:
        insider_static(NAMES)
    except Exception as e:
        print("[build_stocks] insider 정적 표 실패:", e)

    CMP_PAIRS = compare_pages()
    write_if_changed(f"{CACHE}/entity_miss.json", json.dumps(sorted(ENTITY_MISS), ensure_ascii=False, indent=0))
    # 비교 화면용 가벼운 자료 (screener.json 2MB 대신)
    CF = ["t", "name", "ko", "mcap", "mcap_usd", "pe", "pb", "roe", "om", "sg", "dy", "py", "ind"]
    write_if_changed(f"{Q_DIR}/cmp.json", json.dumps({"meta": {"fields": CF}, "rows": [[r.get(k) for k in CF] for r in rows]}, ensure_ascii=False, separators=(",", ":")))
    # 상위 200에서 빠진 종목의 하위 주소는 지움 (낡은 페이지가 남지 않게)
    import shutil
    for d in glob.glob(f"{OUT_DIR}/*/"):
        t_ = os.path.basename(os.path.dirname(d))
        if t_ not in SUB:
            for k in ("financials", "exports", "contracts"):
                if os.path.isdir(f"{d}{k}"):
                    shutil.rmtree(f"{d}{k}")

    # 3) 사이트맵: 기본 페이지 + 종목 페이지
    base = [("/", "hourly", "1.0"), ("/screener.html", "daily", "0.9"), ("/etf.html", "daily", "0.9"), ("/news.html", "hourly", "0.8"), ("/calendar.html", "daily", "0.8"), ("/charts.html", "weekly", "0.6"), ("/map.html", "hourly", "0.9"), ("/groups.html", "daily", "0.8"), ("/exports.html", "daily", "0.8"), ("/ko/exports.html", "daily", "0.7"),
            ("/insider.html", "hourly", "0.9"), ("/ko/", "hourly", "0.8"), ("/ko/screener.html", "daily", "0.7"), ("/ko/map.html", "hourly", "0.7"),
            ("/ko/groups.html", "daily", "0.7"), ("/ko/insider.html", "hourly", "0.8"), ("/ko/etf.html", "daily", "0.7"), ("/ko/news.html", "hourly", "0.6"),
            ("/ko/calendar.html", "daily", "0.6"), ("/ko/charts.html", "weekly", "0.5"), ("/pricing.html", "monthly", "0.4"), ("/contact.html", "yearly", "0.3")]
    # 사이트맵을 페이지, 종목, ETF 세 파일로 나누고 sitemap.xml은 색인(index) 파일. ETF는 순자산 큰 순서, 상위 200개만 우선순위를 높임
    # lastmod: 파일 내용이 실제로 바뀐 날 (주소별 내용 해시를 저장해 두고 비교). 종목 페이지는 기존 page_lastmod.json
    import hashlib
    ULM = load(f"{CACHE}/url_lastmod.json", {}) or {}
    today_ = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()

    def lm_of(loc):
        fp = "docs" + loc + ("index.html" if loc.endswith("/") else "")
        try:
            h = hashlib.md5(open(fp, "rb").read()).hexdigest()[:12]
        except Exception:
            return None
        old_ = ULM.get(loc)
        if not old_ or old_[0] != h:
            ULM[loc] = [h, today_]
        return ULM[loc][1]

    def url(loc, lm=None, f="daily", pr="0.7"):
        if lm is None and not loc.startswith("/stock/"):
            lm = lm_of(loc)
        elif lm is None:
            lm = lm_of(loc)
        return f"  <url>\n    <loc>{SITE}{loc.replace('&', '&amp;')}</loc>" + (f"\n    <lastmod>{lm}</lastmod>" if lm else "") + f"\n    <changefreq>{f}</changefreq>\n    <priority>{pr}</priority>\n  </url>"
    # 목록 페이지는 디렉터리에서 직접 (lists.json은 build_lists가 이 빌드 뒤에 갱신하므로 한 주기 늦음)
    lists = sorted({os.path.basename(os.path.dirname(d)) for d in glob.glob("docs/list/*/index.html")} | set(load("docs/list/lists.json", []) or []))
    pages = [url(p, None, f, pr) for p, f, pr in base] + [url("/list/", None, "daily", "0.7")] + [url(f"/list/{x}/", None, "daily", "0.8") for x in lists] + [url(f"/exports-report/{os.path.basename(os.path.dirname(d))}/", None, "monthly", "0.7") for d in sorted(glob.glob("docs/exports-report/*/index.html"))]
    stocks = [url(f"/stock/{r['t']}/", LASTMOD.get(r["t"])) for r in sorted(rows, key=lambda r: -(r.get("mcap") or 0)) if by_t.get(r["t"])]
    stocks += [url(f"/stock/{t}/{k}/", None, "weekly", "0.5") for t in sorted(SUBS) for k in SUBS[t]]
    pages += [url("/compare/", None, "daily", "0.6"), url("/ko/compare/", None, "daily", "0.5")] + [url(f"/compare/{x}/", None, "weekly", "0.5") for x in CMP_PAIRS]
    etfs = [url(f"/stock/{e['t']}/", LASTMOD.get(e["t"]), "daily", "0.6" if i < 200 else "0.3")
            for i, e in enumerate(sorted(erows, key=lambda e: -(e.get("aum") or 0)))]
    us = lambda xs: '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(xs) + "\n</urlset>\n"
    write_if_changed(f"{CACHE}/url_lastmod.json", json.dumps(ULM, ensure_ascii=False, separators=(",", ":"), sort_keys=True))
    write_if_changed("docs/sitemap-pages.xml", us(pages))
    write_if_changed("docs/sitemap-stocks.xml", us(stocks))
    write_if_changed("docs/sitemap-etf.xml", us(etfs))
    write_if_changed("docs/sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
                     "".join(f"  <sitemap><loc>{SITE}/{n}</loc></sitemap>\n" for n in ("sitemap-pages.xml", "sitemap-stocks.xml", "sitemap-etf.xml")) + "</sitemapindex>\n")
    # 상장폐지, 거래정지로 스크리너와 ETF 목록에서 빠진 종목의 옛 페이지: 지난 시세가 검색에 남지 않도록 noindex (사이트맵에서도 빠져 있음)
    try:
        etf_codes = {r[0] for r in (load("docs/etf.json", {}) or {}).get("rows", [])}
        live = {r["t"] for r in rows} | etf_codes
        if etf_codes:
            for c in os.listdir("docs/stock"):
                f = os.path.join("docs/stock", c, "index.html")
                if c in live or not os.path.isfile(f):
                    continue
                h = open(f, encoding="utf-8").read()
                h2 = h if 'name="robots"' in h else h.replace("<head>", '<head>\n<meta name="robots" content="noindex" />', 1)
                if "twitter:card" not in h2:
                    h2 = h2.replace('<meta property="og:image" content="https://koreanstocks.net/og-image-v2.png" />', '<meta property="og:image" content="https://koreanstocks.net/og-image-v2.png" />\n<meta name="twitter:card" content="summary_large_image" />', 1)
                ps_ = re.split(r"(<[^>]+>)", h2)
                h2 = "".join(rom_fix(x) if i % 2 == 0 else x for i, x in enumerate(ps_))
                h2 = h2.replace('href="vip.html"', 'href="screener.html"').replace(">VIP Screener<", ">Stock Screener<")      # 옛 메뉴의 VIP Screener는 스크리너로 옮겨짐
                if h2 != h:
                    open(f, "w", encoding="utf-8").write(h2)
    except Exception as e:
        print("[build_stocks] 옛 페이지 noindex 건너뜀:", e)
    print(f"[build_stocks] 종목 페이지 {len(rows)}개 중 {changed}개 갱신, 시세 묶음 {len(shards)}개 중 {qn}개 갱신")


if __name__ == "__main__":
    main()
