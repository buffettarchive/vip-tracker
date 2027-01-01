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
</style>
"""


def pct(v):
    return "-" if v is None else f'<span class="{"up" if v > 0 else "dn" if v < 0 else ""}">{v:+.1f}%</span>'


def exp_href(code):
    """종목의 수출 화면으로 바로: 수출 하위 페이지가 있으면 그곳, 없으면 종목 페이지의 수출 칸"""
    return f"stock/{code}/exports/" if os.path.isfile(f"docs/stock/{code}/exports/index.html") else f"stock/{code}/#exports"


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
            f'<table id="rt">{t}</table><p class="sm"><button class="ex" type="button" data-copy="#rt">Copy Table</button></p>' + trade_html + year_html + "".join(sec) +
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
