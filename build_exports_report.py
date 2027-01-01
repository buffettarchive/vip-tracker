"""build_exports_report.py - 관세청 10일 단위 수출 발표 직후 영문 요약 페이지

/exports-report/ (최신)와 /exports-report/<YYYY-MM-span>/ (보관). 품목별 전년 대비와, 품목마다 기업별 수출 추정이 큰 상장사.
공유용 한 줄 요약과 주소는 docs/exports-report/latest.txt (외부 게시는 하지 않음, 원문 주소와 초안만).
값은 docs/exports_prov.json, docs/exports_company.json, exports_taxonomy.json에서만.
"""
import json
import os

from build_stocks import shell, write_if_changed, SITE, esc

MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
CSS = """<style>
.rw{width:95%;max-width:1000px;margin:0 auto;padding:16px 0 24px;font-size:14px;line-height:22px}
.rw h1{font-size:24px;line-height:32px;font-weight:600;margin:4px 0 6px}
.rw h2{font-size:16px;font-weight:600;margin:22px 0 6px}
.rw table{width:100%;border-collapse:separate;border-spacing:0;font-size:13px;font-variant-numeric:tabular-nums}
.rw th{padding:4px 6px;color:#c3c6d0;font-weight:500;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap}
.rw td{padding:5px 6px;text-align:right;border-bottom:1px solid #2c303b;white-space:nowrap}
.rw th:first-child,.rw td:first-child{text-align:left}
.rw .up{color:var(--up)}.rw .dn{color:var(--dn)}
.rw .sm{color:var(--mut);font-size:12px}
.rw .tiles{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:10px 0 14px}
.rw .tl{border:1px solid var(--line);border-radius:6px;padding:8px 10px;background:#22262f;font-size:13px;line-height:19px}
.rw .tl span{display:block;color:var(--mut);font-size:12px;margin-bottom:2px}
.rw .tl b{font-weight:500}
.rw .m13{border:1px solid #444a58;border-radius:12px;overflow:hidden;margin:6px 0 0}
.rw .m13 table{table-layout:fixed}
.rw .m13 th.mo{width:11%}
.rw .m13 table{border-collapse:collapse}
.rw .m13 th{padding:8px 16px;border-bottom:0}
.rw .m13 th.grp{text-align:center;border-bottom:1px solid #444a58}
.rw .m13 thead{border-bottom:1px solid #444a58}
.rw .m13 td{padding:7px 16px;border-bottom:0;border-top:1px solid #2c303b}
.rw .m13 thead tr:first-child th:nth-child(3),.rw .m13 thead tr:nth-child(2) th:nth-child(4),.rw .m13 tbody td:nth-child(5){border-left:1px solid #444a58}
.rw .m13 thead tr:first-child th:nth-child(2),.rw .m13 thead tr:nth-child(2) th:nth-child(1),.rw .m13 tbody td:nth-child(2){border-left:1px solid #353945}
.rw .m13 .mo,.rw .m13 th:first-child,.rw .m13 td:first-child{text-align:center}
.rw .m13 .g1{background:#2a2e38}
.rw .m13 tr.pv td{background:#3a3428}
.rw .m13 tr.pv td.g1{background:#413a2c}
.rw .m13n{font-size:12px;color:#868ea5;margin:8px 0 0}
.rw details{margin:6px 0}
.rw summary{cursor:pointer;color:var(--tx2)}
</style>
"""


def pct(v):
    return "-" if v is None else f'<span class="{"up" if v > 0 else "dn" if v < 0 else ""}">{v:+.1f}%</span>'


def exp_href(code):
    """종목의 수출 화면으로 바로: 수출 하위 페이지가 있으면 그곳, 없으면 종목 페이지의 수출 칸"""
    return f"stock/{code}/exports/" if os.path.isfile(f"docs/stock/{code}/exports/index.html") else f"stock/{code}/#exports"


def ym_add(ym, n):
    y_, m_ = divmod(ym // 100 * 12 + ym % 100 - 1 + n, 12)
    return y_ * 100 + m_ + 1


def m13_html(get, last, fin):
    """월간 수출 실적 (최근 13월): 월간 수출액, 전년 대비, 전월 대비와 12개월 누적, 누적 전년 대비, 누적 전월 대비. get(ym)은 달러 또는 None"""
    def ttm(ym):
        v_ = [get(ym_add(ym, -i)) for i in range(12)]
        return None if any(x is None for x in v_) else sum(v_)

    def ch(a, b):
        return (a / b - 1) * 100 if a is not None and b else None

    def td(x, g=False):
        c_ = "up" if x is not None and x > 0 else "dn" if x is not None and x < 0 else ""
        return f'<td class="{"g1 " if g else ""}{c_}">{"-" if x is None else f"{x:+.1f}"}</td>'
    rows_, pv = [], None
    for i in range(12, -1, -1):
        ym_ = ym_add(last, -i)
        v = get(ym_)
        if v is None:
            continue
        t_, prov = ttm(ym_), ym_ > fin
        if prov:
            pv = ym_
        rows_.append(f'<tr{" class=\"pv\"" if prov else ""}><td class="mo">{str(ym_ // 100)[2:]}.{ym_ % 100:02d}{"*" if prov else ""}</td>'
                     f'<td class="g1">{round(v / 1e6):,}</td>{td(ch(v, get(ym_add(ym_, -12))), True)}{td(ch(v, get(ym_add(ym_, -1))), True)}'
                     f'<td>{"-" if t_ is None else f"{round(t_ / 1e6):,}"}</td>{td(ch(t_, ttm(ym_add(ym_, -12))))}{td(ch(t_, ttm(ym_add(ym_, -1))))}</tr>')
    if not rows_:
        return ""
    return ('<div class="m13"><table><thead><tr><th rowspan="2" class="mo">Month</th><th colspan="3" class="grp g1">Monthly ($M)</th><th colspan="3" class="grp">12-Month Total ($M)</th></tr>'
            '<tr><th class="g1">Exports</th><th class="g1">YoY (%)</th><th class="g1">MoM (%)</th><th>Exports</th><th>YoY (%)</th><th>MoM (%)</th></tr></thead><tbody>'
            + "".join(rows_) + "</tbody></table></div>" + (f'<p class="m13n">* Provisional as of end-{MON[pv % 100 - 1]}</p>' if pv else ""))


def main():
    P = json.load(open("docs/exports_prov.json", encoding="utf-8"))
    A = {(r[0], r[1], r[2]): r[3] for r in P["rows"]}
    lt = P["meta"]["latest"]
    ym, sp = lt["ym"], lt["span"]
    py = ym - 100
    items = P["meta"]["items"]
    tax = json.load(open("exports_taxonomy.json", encoding="utf-8"))
    nat = {d["id"]: set(d["codes"]) for d in tax["industries"]}
    try:
        E = json.load(open("docs/exports_company.json", encoding="utf-8"))
        cos = [c for c in E["companies"] if c["grade"] in ("A", "B")]
    except Exception:
        cos = []
    y, m = divmod(ym, 100)
    span_txt = {"10": f"{MON[m - 1]} 1 to 10, {y}", "20": f"{MON[m - 1]} 1 to 20, {y}", "full": f"{MON[m - 1]} {y}"}[sp]
    pmo = ym - 1 if ym % 100 > 1 else ym - 100 + 11        # 전월 (같은 누적 구간)
    rows = []
    for it in items:
        v, p = A.get((ym, sp, it["id"])), A.get((py, sp, it["id"]))
        rows.append((it, v, p, (v / p - 1) * 100 if (v and p) else None))
    MOM = {it["id"]: ((A[(ym, sp, it["id"])] / A[(pmo, sp, it["id"])] - 1) * 100 if A.get((ym, sp, it["id"])) and A.get((pmo, sp, it["id"])) else None) for it in items}
    tot = rows[0]
    # 12월 월간 발표면 같은 A 자료의 1~12월 월간치 합으로 연간 (12개월이 모두 있는 품목만)
    yr = []
    if sp == "full" and m == 12:
        for it in items:
            cur_ = [A.get((y * 100 + k, "full", it["id"])) for k in range(1, 13)]
            pre_ = [A.get(((y - 1) * 100 + k, "full", it["id"])) for k in range(1, 13)]
            if all(cur_) and all(pre_):
                yr.append((it, sum(cur_), sum(pre_), (sum(cur_) / sum(pre_) - 1) * 100))
    yt = yr[0] if yr and yr[0][0]["id"] == "total" else None
    # 수출입총괄(15102108) 원자료: 월간 발표에만 (10일, 20일 구간 값은 없음)
    try:
        TRD = {r[0]: r[1:] for r in json.load(open("docs/exports_trade.json", encoding="utf-8"))["rows"]}
    except Exception:
        TRD = {}
    tm = (TRD.get(ym), TRD.get(py)) if sp == "full" and TRD.get(ym) and TRD.get(py) else None
    ty = None
    if yt and all(TRD.get(y * 100 + k) for k in range(1, 13)) and all(TRD.get((y - 1) * 100 + k) for k in range(1, 13)):
        ty = tuple([sum(TRD[yy * 100 + k][j] for k in range(1, 13)) for j in range(3)] for yy in (y, y - 1))
    movers = sorted([r for r in rows[1:] if r[3] is not None and r[1] >= 300000], key=lambda r: -r[3])
    lead_item = movers[0] if movers else None
    title = f"Korea Exports {span_txt}: {tot[3]:+.1f}% Year on Year" if tot[3] is not None else f"Korea Exports {span_txt}"
    one = (f"Korea exports {span_txt}: ${tot[1] / 1e6:,.1f}B, {tot[3]:+.1f}% y/y. "
           + (f"{lead_item[0]['en']} {lead_item[3]:+.1f}%. " if lead_item else "")
           + (f"Full year {y}: ${yt[1] / 1e6:,.1f}B, {yt[3]:+.1f}%. " if yt else "")
           + "The KRX stocks most exposed:")
    t = "<tr><th>Item</th><th>Exports ($M)</th><th>Year Ago ($M)</th><th>YoY</th><th>MoM</th><th>Share</th></tr>" + "".join(
        f'<tr><td>{esc(it["en"])}</td><td>{v / 1e3:,.1f}</td><td>{p / 1e3:,.1f}</td><td>{pct(c)}</td><td>{pct(MOM.get(it["id"]))}</td><td>{"" if it["id"] == "total" else f"{v / tot[1] * 100:.1f}%"}</td></tr>'
        for it, v, p, c in rows if v and p)
    sec = []
    for it, v, p, c in sorted(rows[1:], key=lambda r: -(r[1] or 0)):
        codes = nat.get(it["id"], set())
        # 품목에 속한 HS6가 회사 매핑의 절반 이상이고 첫 HS6(주력)가 그 품목일 때만 (곁가지 HS로 엉뚱한 품목에 끼지 않게)
        lst = sorted([x for x in cos if x["hs6"] and x["hs6"][0]["nature"] in codes
                      and sum(h["nature"] in codes for h in x["hs6"]) * 2 >= len(x["hs6"]) and x["ttm_usd"]], key=lambda x: -x["ttm_usd"])[:5]
        if not lst:
            continue
        sec.append(f"<h2>{esc(it['en'])} {pct(c)}</h2><table><tr><th>Company</th><th>Ticker</th><th>Grade</th><th>Est. Exports, 12M ($M)</th><th>Est. YoY, Latest Month</th></tr>" + "".join(
            f'<tr><td><a href="{exp_href(x["code"])}">{esc(x["name_en"])}</a></td><td>{x["code"]}</td><td>{x["grade"]}</td><td>{x["ttm_usd"] / 1e6:,.1f}</td><td>{pct(x["yoy_pct"])}</td></tr>' for x in lst) + "</table>")
    big_ = [r for r in rows[1:] if r[3] is not None and (r[1] or 0) >= 300000]
    up_ = sorted(big_, key=lambda r: -r[3])[:3]
    dn_ = [r for r in sorted(big_, key=lambda r: r[3])[:3] if r[3] < 0]
    pmn = MON[pmo % 100 - 1][:3] + ({"10": " 1 to 10", "20": " 1 to 20"}.get(sp, ""))
    tile = lambda lab, val: f'<div class="tl"><span>{lab}</span><b>{val}</b></div>'
    summary = ('<div class="tiles">' + tile("Exports", f"${tot[1] / 1e6:,.1f}B") + tile("YoY", pct(tot[3])) + tile(f"vs {pmn}", pct(MOM.get("total")))
               + tile("Top Gainers, YoY", "<br>".join(f"{esc(r[0]['en'])} {pct(r[3])}" for r in up_) or "-")
               + tile("Top Decliners, YoY", "<br>".join(f"{esc(r[0]['en'])} {pct(r[3])}" for r in dn_) or "-") + "</div>")
    def bal_txt(b):
        return f"trade surplus of ${b / 1e9:,.1f}B" if b > 0 else f"trade deficit of ${-b / 1e9:,.1f}B" if b < 0 else "balanced trade"

    def trade_table(tid, cur_, pre_, c_lab, p_lab):
        r_ = [("Exports", cur_[0], pre_[0]), ("Imports", cur_[1], pre_[1]), ("Trade Balance", cur_[2], pre_[2])]
        return (f'<table id="{tid}"><tr><th>Item</th><th>{c_lab} ($M)</th><th>{p_lab} ($M)</th><th>YoY</th></tr>' + "".join(
            f'<tr><td>{lab}</td><td>{v / 1e6:,.1f}</td><td>{q / 1e6:,.1f}</td><td>{pct((v / q - 1) * 100) if lab != "Trade Balance" and q else "-"}</td></tr>' for lab, v, q in r_)
            + f'</table><p class="sm"><button class="ex" type="button" data-copy="#{tid}">Copy Table</button></p>')
    trade_html = ""
    if tm:
        c_, p_ = tm
        trade_html = (f"<h2>Exports, Imports and Trade Balance</h2><p>Imports for {span_txt} were ${c_[1] / 1e9:,.1f}B, {(c_[1] / p_[1] - 1) * 100:+.1f}% year on year, "
                      f"for a {bal_txt(c_[2])} against a {bal_txt(p_[2])} a year earlier.</p>" + trade_table("tt", c_, p_, MON[m - 1][:3] + f" {y}", MON[m - 1][:3] + f" {y - 1}"))
    # 월간 수출 실적 (최근 13월): 같은 A 자료의 월간 값(full)으로, 확정 전 달은 * 잠정
    try:
        fin = json.load(open("docs/exports_monthly.json", encoding="utf-8"))["meta"]["final_through"]
    except Exception:
        fin = 0
    lastf = ym if sp == "full" else ym_add(ym, -1)
    getA = lambda iid: (lambda q: (A[(q, "full", iid)] * 1000) if A.get((q, "full", iid)) is not None else None)
    m13_total = m13_html(getA("total"), lastf, fin)
    m13_html_ = ""
    if m13_total:
        m13_html_ = ("<h2>Monthly Exports (Last 13 Months)</h2>" + m13_total
                     + "".join(f"<details><summary>{esc(it['en'])}</summary>{m13_html(getA(it['id']), lastf, fin)}</details>" for it in items[1:] if A.get((lastf, "full", it["id"])) is not None))
    # 국가별 (관세청 국가별 수출입실적): 가장 최근 공표 달, 전년 같은 달과 비교. 연간은 12개월이 모두 있을 때만
    geo_html = ""
    try:
        NT = json.load(open("docs/exports_nation.json", encoding="utf-8"))
    except Exception:
        NT = None
    if NT and NT["rows"]:
        NA_ = {(r[0], r[1]): r[2:] for r in NT["rows"]}
        gm_ = NT["meta"]["asof"]
        units = [{"id": "r:" + r_["id"], "en": r_["en"], "codes": r_["codes"]} for r_ in NT["meta"]["regions"]] + [{"id": cd, "en": c_["en"], "codes": [cd]} for cd, c_ in NT["meta"]["countries"].items()]

        def gsum(q, u, j):
            vals = [NA_[(q, cd)][j] for cd in u["codes"] if (q, cd) in NA_ and NA_[(q, cd)][j] is not None]
            return sum(vals) if vals else None
        tot_g = TRD.get(gm_, [None])[0]

        def gtable(tid, getv, gett, lab_c, lab_p):
            rs = []
            for u in units:
                e = getv(u, 0)
                if e:
                    rs.append((u, e, gett(u, 0), getv(u, 1), gett(u, 2)))   # 수출, 전년 수출, 수입, 무역수지
            rs.sort(key=lambda x: -x[1])
            tot_ = getv({"codes": list(NT["meta"]["countries"])}, 0)
            return (f'<table id="{tid}"><tr><th>Country or Region</th><th>Exports {lab_c} ($M)</th><th>{lab_p} ($M)</th><th>YoY</th><th>Imports {lab_c} ($M)</th><th>Trade Balance ($M)</th><th>Share of Exports</th></tr>' + "".join(
                f'<tr><td>{"<b>" + esc(u["en"]) + "</b>" if u["id"].startswith("r:") else esc(u["en"])}</td><td>{e / 1e6:,.1f}</td><td>{"-" if not p_ else f"{p_ / 1e6:,.1f}"}</td><td>{pct((e / p_ - 1) * 100) if p_ else "-"}</td>'
                f'<td>{"-" if im is None else f"{im / 1e6:,.1f}"}</td><td>{"-" if b_ is None else f"{b_ / 1e6:,.1f}"}</td><td>{e / tot_ * 100:.1f}%</td></tr>' for u, e, p_, im, b_ in rs[:15])
                + f'</table><p class="sm"><button class="ex" type="button" data-copy="#{tid}">Copy Table</button></p>')
        gy, gmo = divmod(gm_, 100)
        lag = "" if gm_ == ym and sp == "full" else f" By-country figures are published later than the monthly total, so this table shows {MON[gmo - 1]} {gy}, the latest month available."
        geo_html = (f"<h2>Exports by Destination, {MON[gmo - 1]} {gy}</h2><p>The 15 largest destinations, with ASEAN (10) and EU (27) shown as groups.{lag}</p>"
                    + gtable("gt1", lambda u, j: gsum(gm_, u, [0, 1][j]) if j in (0, 1) else None, lambda u, j: gsum(gm_ - 100, u, 0) if j == 0 else gsum(gm_, u, 2),
                             MON[gmo - 1][:3] + f" {gy}", MON[gmo - 1][:3] + f" {gy - 1}"))
        if sp == "full" and m == 12 and all((y * 100 + k) in {r[0] for r in NT["rows"]} for k in range(1, 13)):
            def ysum(yy, u, j):
                vs = [gsum(yy * 100 + k, u, j) for k in range(1, 13)]
                return None if any(v is None for v in vs) else sum(vs)
            geo_html += (f"<h2>Exports by Destination, Full Year {y}</h2>"
                         + gtable("gt2", lambda u, j: ysum(y, u, j), lambda u, j: ysum(y - 1, u, 0) if j == 0 else ysum(y, u, 2), str(y), str(y - 1)))
    year_html = ""
    if yt:
        year_html = (f"<h2>Full Year {y}</h2><p>Exports for {y} were ${yt[1] / 1e6:,.1f}B against ${yt[2] / 1e6:,.1f}B in {y - 1}, {yt[3]:+.1f}%, the sum of the twelve monthly figures.</p>"
                     + '<table id="yt"><tr><th>Item</th><th>' + str(y) + ' ($M)</th><th>' + str(y - 1) + ' ($M)</th><th>YoY</th><th>Share</th></tr>' + "".join(
                         f'<tr><td>{esc(it["en"])}</td><td>{v / 1e3:,.1f}</td><td>{p / 1e3:,.1f}</td><td>{pct(c)}</td><td>{"" if it["id"] == "total" else f"{v / yt[1] * 100:.1f}%"}</td></tr>' for it, v, p, c in yr)
                     + '</table><p class="sm"><button class="ex" type="button" data-copy="#yt">Copy Table</button></p>')
        if ty:
            year_html += (f"<p>Imports for {y} were ${ty[0][1] / 1e9:,.1f}B, {(ty[0][1] / ty[1][1] - 1) * 100:+.1f}%, for a {bal_txt(ty[0][2])} against a {bal_txt(ty[1][2])} in {y - 1}.</p>"
                          + trade_table("yq", ty[0], ty[1], str(y), str(y - 1)))
    body = (f"<h1>{esc(title)}</h1>" + summary + f"<p>Exports for {span_txt} were ${tot[1] / 1e6:,.1f}B against ${tot[2] / 1e6:,.1f}B a year earlier. "
            f"</p>"
            f'<table id="rt">{t}</table><p class="sm"><button class="ex" type="button" data-copy="#rt">Copy Table</button></p>' + m13_html_ + trade_html + year_html + geo_html + "".join(sec) +
            '<p class="sm"><a href="exports.html">All Export Data</a></p>')
    head, header, foot = shell()
    key = f"{ym // 100}-{ym % 100:02d}-{sp}"

    def html(canon):
        img = f"{canon}share.png"
        h_ = head.replace('content="https://koreanstocks.net/og-image-v2.png"', f'content="{img}"') if os.path.exists(f"docs/exports-report/{key}/share.png") else head
        return h_ + f"""<title>{esc(title)} | koreanstocks</title>
<meta name="description" content="{esc(one.replace(' The KRX stocks most exposed:', ' Top KRX stocks by estimated exports.'))}" />
<link rel="canonical" href="{canon}" />
<meta property="og:title" content="{esc(title)}" />
<meta property="og:description" content="{esc(one.replace(' The KRX stocks most exposed:', ' Top KRX stocks by estimated exports.'))}" />
<meta property="og:url" content="{canon}" />
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": one.replace(" The KRX stocks most exposed:", " Top KRX stocks by estimated exports."), "url": canon, "about": {"@type": "Thing", "name": "Korea exports"}}, ensure_ascii=False)}</script>
{CSS}</head>
<body>
<!--fv:top-->
{header.replace("__SELF__", canon.replace(SITE, ""))}
<!--/fv:top-->
<main class="rw">{body}</main>
<!--fv:foot-->
{foot}
<!--/fv:foot-->
<script src="fv.js?v=12"></script>
</body>
</html>
"""
    canon = f"{SITE}/exports-report/{key}/"
    os.makedirs(f"docs/exports-report/{key}", exist_ok=True)
    # 공유용 이미지 (영문, 한국어): 품목별 전년 대비 상위 8개(수출액 순)와 가장 큰 품목의 수출 추정 상위 5개 종목
    try:
        import sharepng
        top_items = sorted([r for r in rows[1:] if r[3] is not None and r[1]], key=lambda r: -r[1])[:8]
        lead = top_items[0][0] if top_items else None
        codes = nat.get(lead["id"], set()) if lead else set()
        lst = sorted([x for x in cos if x["hs6"] and x["hs6"][0]["nature"] in codes and sum(h["nature"] in codes for h in x["hs6"]) * 2 >= len(x["hs6"]) and x["ttm_usd"]], key=lambda x: -x["ttm_usd"])[:5]
        span_ko = {"10": f"{y}년 {m}월 1~10일", "20": f"{y}년 {m}월 1~20일", "full": f"{y}년 {m}월"}[sp]
        for lang, fn in (("en", "share.png"), ("ko", "share-ko.png")):
            if not sharepng.has_font(lang):
                continue
            out = f"docs/exports-report/{key}/{fn}"
            tmp = out + ".tmp"
            sharepng.make(tmp, lang,
                          f"Korea exports, {span_txt}" if lang == "en" else f"한국 수출, {span_ko}",
                          tot[1] * 1e3, tot[3], [((it["en"] if lang == "en" else it.get("ko") or it["en"]), c) for it, v, p, c in top_items],
                          [(x["code"], x["name_en"] if lang == "en" else x["name"], x["ttm_usd"]) for x in lst],
                          (f"Largest exporters: {lead['en']}" if lang == "en" else f"{lead.get('ko') or lead['en']} 수출 상위 종목") if lead else "")
            # 같은 그림이면 파일을 바꾸지 않음 (커밋 반복 방지)
            old = open(out, "rb").read() if os.path.exists(out) else None
            from PIL import Image, ImageChops
            same = old is not None and ImageChops.difference(Image.open(out).convert("RGB"), Image.open(tmp).convert("RGB")).getbbox() is None
            if same:
                os.remove(tmp)
            else:
                os.replace(tmp, out)
        if os.path.exists(f"docs/exports-report/{key}/share.png"):
            import shutil
            for fn in ("share.png", "share-ko.png"):
                if os.path.exists(f"docs/exports-report/{key}/{fn}"):
                    shutil.copyfile(f"docs/exports-report/{key}/{fn}", f"docs/exports-report/{fn}")
    except Exception as e:
        print("[exports_report] 공유 이미지 건너뜀:", e)
    write_if_changed(f"docs/exports-report/{key}/index.html", html(canon))
    write_if_changed("docs/exports-report/index.html", html(canon))         # 최신 = 보관 주소를 표준으로
    write_if_changed("docs/exports-report/latest.txt", f"{one} {canon}\n")
    print(f"[exports_report] {key}: {one} {canon}")


if __name__ == "__main__":
    main()
