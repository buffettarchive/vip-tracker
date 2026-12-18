"""
build_stocks.py - 종목별 페이지 (docs/stock/<종목코드>/index.html) 와 시세 묶음 (docs/stock/q/<업종>.json)

구성은 네이버 증권 종목 메인을 따름: 종목명과 시세표, 차트, 오른쪽 투자정보, 기업실적분석(연간 3개년, 분기 6개),
내부자 매수, 5% 운용사 공시, 자사주, 동일업종비교.

- 페이지 본문에는 자주 바뀌지 않는 것만 넣음 (재무, 공시 목록, 회사 정보). 내용이 바뀐 페이지만 다시 씀
- 주가처럼 매시간 바뀌는 값은 업종별 시세 묶음(작은 JSON)에서 브라우저가 채움. 그래서 시세가 바뀌어도 2,500여 개 페이지를 다시 쓰지 않음
- 재무 수치는 DART 공시 그대로만 씀. 4분기처럼 따로 공시되지 않는 값은 만들지 않음

입력: docs/screener.json, screener_cache/*, docs/insider.json, docs/data.json, docs/archive.json, docs/buyback.json, docs/i18n_en.json
"""
import os, re, json, html, datetime as dt
from build_i18n import roman_person, roman_entity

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
      "pe", "pb", "ps", "dy", "roe", "om", "h52", "l52", "beta", "pw", "pm", "pq", "ph", "py", "pytd", "shs"]


CJ = {}


def load(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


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
        return '<p class="empty">DART has no annual financial statements in Korean won for this company yet.</p>'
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
         '<th class="l">Type</th><th>Shares bought</th><th>Stake after</th><th class="l">DART</th></tr></thead><tbody>']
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
         '<th>Stake before</th><th>Stake after</th><th class="l">DART</th></tr></thead><tbody>']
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
         '<th>Amount (KRW billion)</th><th class="l">Purpose</th><th class="l">DART</th></tr></thead><tbody>']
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
    s = open("docs/screener.html", encoding="utf-8").read()
    head = s[:s.index("<style>")]
    head = re.sub(r"<title>.*?</title>\n", "", head)
    head = re.sub(r'<meta name="description"[^>]*>\n', "", head)
    head = re.sub(r'<link rel="canonical"[^>]*>\n', "", head)
    head = head.replace('href="fonts/', 'href="/fonts/').replace('href="ks.css"', 'href="/ks.css"')
    header = s[s.index("<header"):s.index("</header>") + len("</header>")]
    footer = s[s.index("<footer"):s.index('<script src="ks.js"></script>')]
    def absol(x):
        x = x.replace(' aria-current="page"', "")
        x = re.sub(r'(href|src)="(?!https?:|/|#|mailto:)([^"]*)"', lambda m: f'{m.group(1)}="/{m.group(2) if m.group(2) != "./" else ""}"', x)
        return x.replace('href="/./', 'href="/')
    header, footer = absol(header), absol(footer)
    header = header.replace('href="/screener.html" data-lang="en" aria-current="true"', 'href="#" data-lang="en" aria-current="true"')
    return head, header, footer


def page(r, c, ifo, ft, ins, funds, bbs, div, hold, q_slug):
    t, name, ko = r["t"], r["name"], r["ko"]
    sym = t + (".KS" if r["x"] == "KOSPI" else ".KQ")
    acc = (ifo or {}).get("acc")
    fye = FYE.get(acc, "")
    fy = ft["fy"] if ft else None
    a = {col["label"]: col["d"] for col in ft["cols"]} if ft else {}
    last = a.get(f"FY{fy}") or {}
    # 개요 문장: 공시와 수집 기록으로 확인되는 사실만 (회사 정보 표에 있는 내용은 반복하지 않음)
    facts = []
    if last.get("sales") is not None:
        s = f"In fiscal {fy} it reported revenue of {krw_words(last['sales'])}"
        if last.get("op") is not None:
            s += f" and an operating {'profit' if last['op'] >= 0 else 'loss'} of {krw_words(abs(last['op']))}"
        facts.append(s + ".")
    if ins:
        facts.append(f"Insiders have filed {len(ins)} purchase{'s' if len(ins) != 1 else ''} since {date_en(INS_START)}, the latest on {date_en(ins[0]['rcept_dt'])}.")
    if funds:
        fs = sorted({FIRM_EN.get(x['firm'], x['firm']) for x in funds})
        facts.append(f"Fund stake reports on record: {esc(', '.join(fs))}.")
    title = f"{name} ({sym}) Stock Price, Financials and Insider Buying | Korean Stocks"
    desc = (f"{name} ({ko}, {r['x']}: {t}) share price, market cap, P/E, financial statements from DART, insider purchases, "
            f"5% fund stakes and buybacks, in English.")
    # 회사 정보 (토스 종목정보의 주요 정보처럼): DART 기업개황과 최대주주 현황
    def ceo_en(x):
        out = []
        for p in re.split(r"[,/·\s]+", x or ""):
            p = p.strip()
            if re.fullmatch(r"[가-힣]{2,4}", p):
                out.append(f'{esc(EN.get("names", {}).get(p) or roman_person(p))} <span lang="ko">{esc(p)}</span>')
            elif p:
                out.append(esc(p))
        return ", ".join(out)
    def holder_en(x):
        """최대주주 영문: 사람은 로마자, 법인은 상장사 영문명과 맞을 때만 (억지 음역 대신 한글 그대로)"""
        if not x:
            return ""
        if EN.get("names", {}).get(x):
            return EN["names"][x]
        if re.fullmatch(r"[가-힣]{2,4}", x):
            return roman_person(x)
        k = re.sub(r"\s+|㈜|\(주\)|주식회사", "", x)
        best = max((ko for ko in KO2EN if len(ko) >= 2 and k.startswith(ko)), key=len, default=None)
        return KO2EN[best] if best else x
    est = (ifo or {}).get("est") or ""
    hm = ((ifo or {}).get("hm") or "").strip()
    if hm and not hm.startswith("http"):
        hm = "http://" + hm
    prof = [("Company", f'{esc(name)} <span lang="ko">{esc(ko)}</span>'), ("Listing", f"{r['x']}: {t}"),
            ("Industry", esc(", ".join(x for x in (r["sec"], r["ind"]) if x)))]
    if (ifo or {}).get("ceo"):
        prof.append(("Chief executive", ceo_en(ifo["ceo"])))
    if re.fullmatch(r"\d{8}", est):
        prof.append(("Founded", date_en(est)))
    if fye:
        prof.append(("Fiscal year end", fye))
    if hold and hold.get("pct"):
        hn = holder_en(hold.get("name"))
        prof.append(("Largest shareholder", (esc(hn) + (f' <span lang="ko">{esc(hold["name"])}</span>' if hold.get("name") and hn != hold.get("name") else "") + ", " if hn else "") + f'{pct(hold["pct"])} with related parties'))
    if hm and re.match(r"https?://[\w.-]+", hm):
        prof.append(("Website", f'<a href="{esc(hm)}" target="_blank" rel="noopener nofollow">{esc(re.sub(r"^https?://(www\.)?", "", hm).rstrip("/"))}</a>'))
    profile = '<dl class="prof">' + "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in prof) + "</dl>"
    fcd = fin_chart_data(ft)
    fin_chart = (f'<div class="fchart"><div class="fhead"><div class="ftabs2" role="tablist"><button type="button" data-k="q" aria-selected="true">Quarterly</button><button type="button" data-k="y">Annual</button></div>'
                 '<div class="flegend"><span class="s">Revenue</span><span class="o">Operating profit</span><span class="n">Net income</span></div></div>'
                 f'<div class="fplot" id="fplot"></div><script type="application/json" id="fin-data">{json.dumps(fcd, separators=(",", ":"))}</script></div>') if fcd else ""
    hold_row = ""
    if hold and hold.get("pct"):
        nm = holder_en(hold.get("name")) if hold.get("name") else ""
        hold_row = f'<div><dt>Largest holder with related parties</dt><dd>{pct(hold["pct"])}{"<small>" + esc(nm) + "</small>" if nm else ""}</dd></div>'
    dps_row = f'<div><dt>Dividend per share (FY{fy})</dt><dd>KRW {n0(div["dps"])}</dd></div>' if (div and div.get("dps") and fy) else ""
    # 기록이 없는 공시 섹션은 메뉴와 본문에서 모두 뺌
    sections = [("overview", "Overview"), ("financials", "Financials")] + ([("insiders", "Insider Buying")] if ins else []) + \
               ([("funds", "Fund Filings")] if funds else []) + ([("buybacks", "Buybacks")] if bbs else []) + [("peers", "Peers")]
    nav = "".join(f'<a href="#{k}">{v}</a>' for k, v in sections)
    ld = {"@context": "https://schema.org", "@type": "Corporation", "name": name, "alternateName": ko,
          "tickerSymbol": f"{r['x']}:{t}", "url": f"{SITE}/stock/{t}/"}
    body = f"""<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}" />
<link rel="canonical" href="{SITE}/stock/{t}/" />
<meta property="og:title" content="{esc(name)} ({esc(sym)}) | Korean Stocks" />
<meta property="og:description" content="{esc(desc)}" />
<meta property="og:url" content="{SITE}/stock/{t}/" />
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" />
<link rel="stylesheet" href="/stock/stock.css" />
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body id="top" class="stockpage" data-t="{t}" data-sym="{sym}" data-q="{q_slug}" data-ind="{esc(r['ind'] or '')}" data-x="{r['x']}">

{HEADER}

<main class="page stock">
  <section class="top">
    <div class="id">
      <h1>{esc(name)}</h1>
      <p class="sub"><span>{t}</span><span>{r['x']}</span><span lang="ko">{esc(ko)}</span><span>{esc(r['ind'] or r['sec'] or '')}</span></p>
    </div>
    <div class="px">
      <div class="now"><b id="price">&nbsp;</b><span id="chg"></span></div>
      <p class="asof" id="asof"></p>
    </div>
    <dl class="qs">
      <div><dt>Previous close</dt><dd id="q-prev">-</dd></div>
      <div><dt>Open</dt><dd id="q-open">-</dd></div>
      <div><dt>High</dt><dd id="q-high">-</dd></div>
      <div><dt>Low</dt><dd id="q-low">-</dd></div>
      <div><dt>Volume</dt><dd id="q-vol">-</dd></div>
      <div><dt>Avg volume (3M)</dt><dd id="q-avg">-</dd></div>
    </dl>
  </section>

  <div class="grid">
    <div class="col">
      <section class="panel chart" id="chart" hidden>
        <div class="phead"><h2>Chart</h2><div class="clegend" id="clegend"></div></div>
        <div class="ctabs" role="tablist">{''.join(f'<button type="button" data-v="{v}">{l}</button>' for v, l in (("1d", "1D"), ("5d", "1W"), ("1m", "1M"), ("3m", "3M"), ("6m", "6M"), ("1y", "1Y"), ("3y", "3Y"), ("10y", "10Y")))}</div>
        <div class="plot" id="plot"></div>
      </section>

      <section class="panel info">
        <nav class="snav" aria-label="Sections">{nav}</nav>
        <div class="body">
          <section id="overview" class="blk">
            <h2>Overview</h2>
            {profile}
            <h3>Returns</h3>
            <div class="perf" id="perf"></div>
          </section>

          <section id="financials" class="blk">
            <h2>Financials</h2>
            {fin_chart}
            {fin_html(ft, (div or {}).get('dps'), (div or {}).get('dps_prev'))}
          </section>

          {('<section id="insiders" class="blk"><h2>Insider Buying</h2>' + insider_html(ins) + '</section>') if ins else ''}
          {('<section id="funds" class="blk"><h2>Fund Filings</h2>' + fund_html(funds) + '</section>') if funds else ''}
          {('<section id="buybacks" class="blk"><h2>Buybacks</h2>' + buyback_html(bbs) + '</section>') if bbs else ''}

          <section id="peers" class="blk">
            <h2>Peers</h2>
            <p class="meta">Largest companies in {esc(r['ind'] or 'the same industry')} by market cap</p>
            <div class="tw"><table class="lst peers" id="peer-t"><thead><tr><th class="l">Company</th><th>Price (KRW)</th><th>Change</th><th>Market cap (KRW bn)</th><th>P/E</th><th>P/B</th><th>ROE</th><th>Operating margin</th><th>Dividend yield</th></tr></thead><tbody></tbody></table></div>
          </section>
        </div>
      </section>
    </div>

    <aside class="panel side" aria-label="Key statistics">
      <h2>Key statistics</h2>
      <dl class="kv">
        <div><dt>Market cap</dt><dd id="k-mcap">-</dd></div>
        <div><dt>Market cap rank</dt><dd id="k-rank">-</dd></div>
        <div><dt>Shares outstanding</dt><dd id="k-shs">-</dd></div>
        <div><dt>52-week high</dt><dd id="k-h52">-</dd></div>
        <div><dt>52-week low</dt><dd id="k-l52">-</dd></div>
      </dl>
      <h3>Valuation</h3>
      <dl class="kv">
        <div><dt>P/E</dt><dd id="k-pe">-</dd></div>
        <div><dt>P/B</dt><dd id="k-pb">-</dd></div>
        <div><dt>P/S</dt><dd id="k-ps">-</dd></div>
        <div><dt>Industry median P/E</dt><dd id="k-ipe">-</dd></div>
        <div><dt>Dividend yield</dt><dd id="k-dy">-</dd></div>
        {dps_row}
      </dl>
      <h3>Profitability and risk</h3>
      <dl class="kv">
        <div><dt>Return on equity (FY{fy or ''})</dt><dd id="k-roe">-</dd></div>
        <div><dt>Operating margin (FY{fy or ''})</dt><dd id="k-om">-</dd></div>
        <div><dt>Beta (1Y)</dt><dd id="k-beta">-</dd></div>
      </dl>
      <p class="links"><a href="/screener.html?t={t}">Open in Screener</a><a href="/dashboard.html?view=insider">All insider buying</a></p>
    </aside>
  </div>

  <div class="endpad"></div>
</main>

{FOOTER}
<script src="/ks.js"></script>
<script src="/stock/stock.js"></script>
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
    global KO2EN, CJ
    CJ = {}
    KO2EN = {}
    for x in rows:
        if x.get("ko") and x.get("name"):
            KO2EN[re.sub(r"\s+", "", x["ko"])] = x["name"]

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

    # 2) 종목 페이지: 내용이 바뀐 것만 다시 씀
    changed = 0
    for r in rows:
        c = by_t.get(r["t"])
        if not c:
            continue
        ifo = info.get(c, {})
        ft = financial_table(c, fy, ifo.get("acc"))
        text = page(r, c, ifo, ft, INS.get(c, []), FUNDS.get(c, []), BBS.get(c, []), divs.get(c), holders.get(c), slug(r.get("ind")))
        changed += write_if_changed(f"{OUT_DIR}/{r['t']}/index.html", text)

    # 3) 사이트맵: 기본 페이지 + 종목 페이지
    base = [("/", "daily", "1.0"), ("/dashboard.html?view=insider", "hourly", "0.9"), ("/dashboard.html?view=firm", "hourly", "0.9"),
            ("/dashboard.html?view=buyback", "hourly", "0.8"), ("/screener.html", "daily", "0.9"), ("/guru.html", "daily", "0.9"),
            ("/ko/", "daily", "0.9"), ("/ko/dashboard.html?view=insider", "hourly", "0.9"), ("/ko/dashboard.html?view=firm", "hourly", "0.8"),
            ("/ko/dashboard.html?view=buyback", "hourly", "0.8")]
    urls = [f"  <url>\n    <loc>{SITE}{p.replace('&', '&amp;')}</loc>\n    <changefreq>{f}</changefreq>\n    <priority>{pr}</priority>\n  </url>" for p, f, pr in base]
    for r in sorted(rows, key=lambda r: -(r.get("mcap") or 0)):
        if by_t.get(r["t"]):
            urls.append(f"  <url>\n    <loc>{SITE}/stock/{r['t']}/</loc>\n    <changefreq>daily</changefreq>\n    <priority>0.7</priority>\n  </url>")
    write_if_changed("docs/sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")
    print(f"[build_stocks] 종목 페이지 {len(rows)}개 중 {changed}개 갱신, 시세 묶음 {len(shards)}개 중 {qn}개 갱신")


if __name__ == "__main__":
    main()
