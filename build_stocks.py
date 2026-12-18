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


def financial_table(c, fy, acc):
    a, afs = pick(report(c, fy, "11011"))
    if not a:
        return None
    # 연결과 별도를 섞지 않음: 분기도 연간과 같은 재무제표 종류만
    def g(d, k, f):
        return ((d or {}).get(k) or {}).get(f)
    dec = acc in ("12", None, "")
    cols = []
    for f, y in (("bf", fy - 2), ("fr", fy - 1), ("th", fy)):
        cols.append({"label": f"FY{y}", "kind": "y", "d": {k: g(a, k, f) for k in ("sales", "op", "ni", "equity", "liab", "assets", "ca", "cl")}})
    qs = []
    for rc, qn in (("11013", 1), ("11012", 2), ("11014", 3)):
        raw = report(c, fy + 1, rc)
        q = (raw or {}).get(afs) if raw else None
        if q and q.get("_cur") and q["_cur"] != "KRW":
            q = None
        qs.append((qn, q))
    lab = (lambda y, qn: f"Q{qn} {y}") if dec else (lambda y, qn: f"Q{qn} FY{str(y)[2:]}")
    # 지난해 분기: 그 분기 보고서가 있으면 그대로(재무상태표 포함), 없으면 올해 보고서의 전년 동기(fr, 손익만)
    for (qn, q), rc in zip(qs, ("11013", "11012", "11014")):
        own = report(c, fy, rc)
        o = (own or {}).get(afs) if own else None
        if o and o.get("_cur") and o["_cur"] != "KRW":
            o = None
        if o and g(o, "sales", "th") is not None:
            d = {k: g(o, k, "th") for k in ("sales", "op", "ni", "equity", "liab", "ca", "cl")}
        else:
            d = {k: g(q, k, "fr") for k in ("sales", "op", "ni")} if q else {}
        cols.append({"label": lab(fy, qn), "kind": "q", "d": d})
    for qn, q in qs:
        cols.append({"label": lab(fy + 1, qn), "kind": "q", "d": {k: g(q, k, "th") for k in ("sales", "op", "ni", "equity", "liab", "ca", "cl")} if q else {}})
    if not any(col["d"].get("sales") is not None for col in cols if col["kind"] == "q"):
        cols = [col for col in cols if col["kind"] == "y"]
    return {"cols": cols, "fs": afs, "fy": fy}


def ratio(x, y, mul=100):
    return x / y * mul if (x is not None and y) else None


def fin_html(ft, dps, dps_prev):
    if not ft:
        return '<p class="empty">DART has no annual financial statements in Korean won for this company yet.</p>'
    cols = ft["cols"]
    ny = sum(1 for c in cols if c["kind"] == "y")
    nq = len(cols) - ny
    last_q = max((i for i, c in enumerate(cols) if c["kind"] == "q" and c["d"].get("sales") is not None), default=None)
    rows = [
        ("Revenue", lambda d: d.get("sales"), "bn", "key"),
        ("Operating profit", lambda d: d.get("op"), "bn", "key"),
        ("Net income", lambda d: d.get("ni"), "bn", "key"),
        ("Operating margin (%)", lambda d: ratio(d.get("op"), d.get("sales")) if (d.get("sales") or 0) > 0 else None, "pct", "grp"),
        ("Net margin (%)", lambda d: ratio(d.get("ni"), d.get("sales")) if (d.get("sales") or 0) > 0 else None, "pct", ""),
        ("Return on equity (%)", lambda d: ratio(d.get("ni"), d.get("equity")) if ("assets" in d and (d.get("equity") or 0) > 0) else None, "pct", ""),
        ("Debt to equity (%)", lambda d: ratio(d.get("liab"), d.get("equity")) if (d.get("equity") or 0) > 0 else None, "pct", "grp"),
        ("Current ratio (%)", lambda d: ratio(d.get("ca"), d.get("cl")), "pct", ""),
        ("Total equity", lambda d: d.get("equity"), "bn", ""),
    ]
    def cls(i, extra=()):
        c = list(extra)
        if i == ny:
            c.append("sep")
        if i == last_q:
            c.append("last")
        return " ".join(c)
    h = ['<div class="tw"><table class="fin"><thead><tr><th class="l" rowspan="2">KRW billion</th>',
         f'<th colspan="{ny}" class="grp">Annual</th>']
    if nq:
        h.append(f'<th colspan="{nq}" class="grp sep">Quarterly</th>')
    h.append("</tr><tr>")
    for i, c in enumerate(cols):
        h.append(f'<th class="{cls(i)}">{esc(c["label"])}</th>')
    h.append("</tr></thead><tbody>")
    for name, fn, kind, tag in rows:
        vals = [fn(c["d"]) for c in cols]
        if all(v is None for v in vals):
            continue
        h.append(f'<tr class="{tag}"><th class="l" scope="row">{name}</th>')
        for i, v in enumerate(vals):
            txt = "" if v is None else (bn(v) if kind == "bn" else f"{v:,.1f}")
            h.append(f'<td class="{cls(i, ["neg"] if (v is not None and v < 0) else [])}">{txt or "-"}</td>')
        h.append("</tr>")
    if dps is not None or dps_prev is not None:
        h.append('<tr class="grp"><th class="l" scope="row">Dividend per share (KRW)</th>')
        for i, c in enumerate(cols):
            v = dps if c["label"] == f"FY{ft['fy']}" else dps_prev if c["label"] == f"FY{ft['fy'] - 1}" else None
            h.append(f'<td class="{cls(i)}">{n0(v) if v else ("-" if c["kind"] == "y" else "")}</td>')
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
    global KO2EN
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
