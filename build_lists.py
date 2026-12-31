"""build_lists.py - 영문 종목 목록 페이지 /list/<주제>/ (stockanalysis.com/list/ 같은 정적 목록)

해외 검색어(Korean semiconductor stocks, Korea defense stocks 등)에 맞춘 업종, 주제별 목록. 스크리너 분류(docs/screener.json)와
기업별 수출 추정(docs/exports_company.json)으로 만든다. 값은 전일 종가 기준이라 하루 한 번만 바뀐다.
출력: docs/list/index.html, docs/list/<slug>/index.html
"""
import html
import json
import os
import re

from build_stocks import shell, write_if_changed, SITE, esc
import listslug

LISTS = [
    # slug, 제목, 설명 한 줄의 명사구, 조건
    ("semiconductor-stocks", "Korean Semiconductor Stocks", "semiconductor and chip equipment companies", lambda r: r["ind"] == "Semiconductors & Equipment"),
    ("battery-stocks", "Korean Battery Stocks", "battery, battery materials and electrical products companies", lambda r: r["ind"] == "Electrical Products & Batteries"),
    ("defense-stocks", "Korean Defense and Aerospace Stocks", "aerospace and defense companies", lambda r: r["ind"] == "Aerospace & Defense"),
    ("shipbuilding-stocks", "Korean Shipbuilding Stocks", "shipbuilders and ship equipment makers", lambda r: r["ind"] == "Shipbuilding"),
    ("biotech-stocks", "Korean Biotech Stocks", "biotechnology and life sciences companies", lambda r: r["ind"] in ("Biotechnology", "Life Sciences Tools & Services")),
    ("pharmaceutical-stocks", "Korean Pharmaceutical Stocks", "drug makers", lambda r: r["ind"] == "Pharmaceuticals"),
    ("medical-device-stocks", "Korean Medical Device Stocks", "medical equipment and supplies companies", lambda r: r["ind"] == "Medical Equipment & Supplies"),
    ("beauty-cosmetics-stocks", "Korean Beauty and Cosmetics Stocks", "cosmetics and personal care companies", lambda r: r["ind"] == "Personal Products"),
    ("entertainment-kpop-stocks", "Korean Entertainment and K-Pop Stocks", "entertainment, music and broadcasting companies", lambda r: r["ind"] == "Broadcasting & Entertainment"),
    ("game-stocks", "Korean Game Stocks", "video game publishers and developers", lambda r: r["ind"] == "Games"),
    ("auto-stocks", "Korean Auto and Auto Parts Stocks", "carmakers and auto parts suppliers", lambda r: r["ind"] in ("Auto Manufacturers", "Auto Parts")),
    ("steel-stocks", "Korean Steel Stocks", "steelmakers and steel product companies", lambda r: r["ind"] == "Steel"),
    ("chemical-stocks", "Korean Chemical Stocks", "chemical companies", lambda r: r["ind"] == "Chemicals"),
    ("display-stocks", "Korean Display Stocks", "display panel, equipment and component companies", lambda r: r["ind"] in ("Display Equipment & Components", "Display Panels")),
    ("bank-stocks", "Korean Bank Stocks", "banks and bank holding companies", lambda r: r["ind"] == "Banks"),
]
CSS = """<style>
.lw{width:95%;max-width:1200px;margin:0 auto;padding:16px 0 24px}
.lw h1{font-size:24px;line-height:32px;font-weight:600;margin:4px 0 6px;color:var(--tx)}
.lw .lead{font-size:14px;line-height:22px;color:var(--tx2);margin:0 0 14px}
.lw table{width:100%;border-collapse:separate;border-spacing:0;font-size:13px;font-variant-numeric:tabular-nums}
.lw th{padding:4px 6px;color:#c3c6d0;font-weight:500;text-align:right;white-space:nowrap;border-bottom:1px solid var(--line)}
.lw td{padding:5px 6px;text-align:right;white-space:nowrap;border-bottom:1px solid #2c303b}
.lw th:nth-child(-n+3),.lw td:nth-child(-n+3){text-align:left}
.lw tbody tr:hover td{background:#2c303b}
.lw .tw{overflow-x:auto}
.lw #lt td:nth-child(3){white-space:normal;min-width:130px}
.lw td.cn,.lw th.cn{white-space:normal;text-align:left;min-width:150px}
.lw .rel{margin:18px 0 0;font-size:13px;line-height:22px;color:var(--mut)}
.lw .rel a{margin-right:14px}
.lw .up{color:var(--up)}.lw .dn{color:var(--dn)}
.lw ul.li{columns:3;font-size:14px;line-height:26px;padding-left:18px}
.lw h2{font-size:12px;line-height:20px;font-weight:600;color:var(--tx);margin:16px 0 4px}
</style>
"""


def won(v):
    a = abs(v)
    return "\u20a9" + (f"{v / 1e12:,.2f}T" if a >= 1e12 else f"{v / 1e9:,.1f}B" if a >= 1e9 else f"{v / 1e6:,.0f}M")


def usd(v):
    a = abs(v)
    return "$" + (f"{v / 1e9:,.2f}B" if a >= 1e9 else f"{v / 1e6:,.0f}M")


def ld_list(title, desc, canon, body):
    """CollectionPage + ItemList (표에 있는 종목 순서대로 50개)"""
    seen, items = set(), []
    for t, nm in re.findall(r'href="stock/([0-9A-Z]{6})/">([^<]+)</a>', body):
        if t in seen or nm == t:
            continue
        seen.add(t)
        items.append({"@type": "ListItem", "position": len(items) + 1, "url": f"{SITE}/stock/{t}/", "name": html.unescape(nm)})
        if len(items) >= 50:
            break
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc, "url": canon}
    if items:
        ld["mainEntity"] = {"@type": "ItemList", "numberOfItems": len(items), "itemListElement": items}
    return json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")


def page(slug, title, desc, body, canon):
    head, header, foot = shell()
    h = head + f"""<title>{esc(title)} | koreanstocks</title>
<meta name="description" content="{esc(desc)}" />
<link rel="canonical" href="{canon}" />
<meta property="og:title" content="{esc(title)}" />
<meta property="og:description" content="{esc(desc)}" />
<meta property="og:url" content="{canon}" />
<script type="application/ld+json">{ld_list(title, desc, canon, body)}</script>
{CSS}</head>
<body>
<!--fv:top-->
{header.replace("__SELF__", canon.replace(SITE, ""))}
<!--/fv:top-->
<main class="lw">{body}</main>
<!--fv:foot-->
{foot}
<!--/fv:foot-->
<script src="fv.js?v=12"></script>
</body>
</html>
"""
    return h


def main():
    sc = json.load(open("docs/screener.json", encoding="utf-8"))
    F = sc["meta"]["fields"]
    rows = [dict(zip(F, x)) for x in sc["rows"]]
    asof = sc["meta"].get("asof") or ""
    ex = {}
    try:
        e = json.load(open("docs/exports_company.json", encoding="utf-8"))
        ex = {c["code"]: c for c in e["companies"]}
        ex_asof = e["meta"]["asof"]
    except Exception:
        ex_asof = None
    made = []

    def prev_vals(r):
        """전일 종가 기준 시가총액(원, 달러)과 P/E"""
        if not (r.get("prev") and r.get("price") and r.get("mcap")):
            return None, None, None
        k = r["prev"] / r["price"]
        pe = r["prev"] / r["eps"] if (r.get("pe") and r.get("eps") and r["eps"] > 0) else None
        return r["mcap"] * k, (r.get("mcap_usd") or 0) * k or None, pe

    def table(items, extra=None):
        th = "<tr><th>No.</th><th>Symbol</th><th>Company Name</th><th>Market Cap</th><th>Market Cap ($)</th><th>Price (\u20a9)</th><th>P/E</th><th>Revenue</th><th>1Y</th>" + (extra[0] if extra else "") + "</tr>"
        tr = []
        for i, r in enumerate(items, 1):
            mc, mu, pe = prev_vals(r)
            py = r.get("py")
            tr.append(f'<tr><td>{i}</td><td><a href="stock/{r["t"]}/">{r["t"]}</a></td><td><a href="stock/{r["t"]}/">{esc(r["name"])}</a></td>'
                      f'<td>{won(mc) if mc else "-"}</td><td>{usd(mu) if mu else "-"}</td><td>{r["prev"]:,.0f}</td><td>{f"{pe:,.2f}" if pe else "-"}</td>'
                      f'<td>{won(r["sales"]) if r.get("sales") else "-"}</td><td class="{"up" if py and py > 0 else "dn" if py and py < 0 else ""}">{f"{py:,.2f}%" if py is not None else "-"}</td>'
                      + (extra[1](r) if extra else "") + "</tr>")
        return f'<div class="tw"><table id="lt"><thead>{th}</thead><tbody>{"".join(tr)}</tbody></table></div><p class="rel"><button class="ex" type="button" data-copy="#lt">Copy Table</button></p>'

    # 지수 구성(지수 추종 ETF 보유 종목), 네이버 AI 테마, 시가총액 구간으로 만드는 주제 목록
    try:
        hb_idx = (json.load(open("docs/heldby.json", encoding="utf-8")).get("idx") or {})
    except Exception:
        hb_idx = {}
    k150 = set(hb_idx.get("KOSDAQ 150") or [])
    AI_TH = {"99", "529", "545", "543"}       # 지능형로봇/인공지능(AI), AI 챗봇, 온디바이스 AI, 의료AI
    def small_cap(r):
        mc, mu, _ = prev_vals(r)
        return mu is not None and 300e6 <= mu < 2e9
    if len(k150) == 150:
        LISTS.append(("kosdaq-150-stocks", "KOSDAQ 150 Stocks", "members of the KOSDAQ 150 index", lambda r: r["t"] in k150))
    LISTS.append(("ai-stocks", "Korean AI Stocks", "artificial intelligence, AI chip, on-device AI, chatbot and medical AI companies", lambda r: bool(AI_TH & set(r.get("th") or []))))
    LISTS.append(("small-cap-stocks", "Korean Small Cap Stocks", "small cap stocks with market cap between $300 million and $2 billion", small_cap))
    ind_map, sec_map = listslug.targets(rows)
    cur_slugs = {s for s, _, _, _ in LISTS}
    # 큐레이션 목록이 없는 업종은 자동 목록 (stockanalysis.com/stocks/industry/<업종>/ 같은 업종별 전체 목록)
    AUTO = [(sl, f"Korean {ind} Stocks", f"companies in the {ind} industry", (lambda i: lambda r: r["ind"] == i)(ind), ind)
            for ind, sl in sorted(ind_map.items()) if sl not in cur_slugs]
    SECT = [(sl, f"Korean {sec} Sector Stocks", f"companies in the {sec} sector", (lambda x: lambda r: r.get("sec") == x)(sec), sec)
            for sec, sl in sorted(sec_map.items()) if sl.endswith("-sector-stocks")]
    titles = {s: t for s, t, _, _ in LISTS}
    titles.update({s: t for s, t, _, _, _ in AUTO + SECT})
    titles["export-stocks"] = "Korean Export Stocks"
    sec_of = {r.get("ind"): r.get("sec") for r in rows if r.get("ind") and r.get("sec")}

    # 주제와 맞는 국내 ETF (순자산 큰 순서 5개)
    try:
        from build_etfs import related_list
        ej = json.load(open("docs/etf.json", encoding="utf-8"))
        ers = [dict(zip(ej["meta"]["fields"], x)) for x in ej["rows"]]
    except Exception:
        related_list, ers = None, []
    etf_by = {}
    for e in sorted(ers, key=lambda e: -(e.get("aum") or 0)):
        k_ = related_list(e) if related_list else None
        if k_ and len(etf_by.setdefault(k_, [])) < 5:
            etf_by[k_].append(e)

    def rel(me, sec=None):
        """같은 섹터의 다른 업종 목록과 섹터 목록, 주제 목록 (Finviz 종목 페이지 분류 줄처럼 상위, 같은 층 이동)"""
        out = []
        if etf_by.get(me):
            out.append('<p class="rel">Related ETFs: ' + "".join(f'<a href="stock/{e["t"]}/">{esc(e.get("name") or e["t"])}</a>' for e in etf_by[me]) + "</p>")
        if sec and sec in sec_map:
            sib = sorted({ind_map[i] for i, sc in sec_of.items() if sc == sec and i in ind_map} - {me})
            out.append(f'<p class="rel">{esc(sec)}: <a href="list/{sec_map[sec]}/">{esc(titles.get(sec_map[sec], sec))}</a>' +
                       "".join(f'<a href="list/{x}/">{esc(titles[x])}</a>' for x in sib if x in titles) + '</p>')
        out.append('<p class="rel">More lists: ' + "".join(f'<a href="list/{s}/">{esc(t)}</a>' for s, t, _, _ in LISTS if s != me) +
                   '<a href="list/export-stocks/">Korean Export Stocks</a><a href="list/">All lists</a></p>')
        return "".join(out)
    groups = {}
    for slug, title, noun, cond, *grp in [x + ("Theme",) for x in LISTS] + [x[:4] + ("Industry",) for x in AUTO] + [x[:4] + ("Sector",) for x in SECT]:
        items = sorted([r for r in rows if r.get("ind") and r.get("prev") and cond(r)], key=lambda r: -(prev_vals(r)[0] or 0))
        if len(items) < 5:
            continue
        tot = sum((prev_vals(r)[0] or 0) for r in items)
        n3 = [r["name"] for r in items[:3]]
        top3 = ", ".join(n3[:-1]) + " and " + n3[-1]
        where = "" if " index" in noun else " listed on KOSPI and KOSDAQ"
        lead = (f"{len(items)} {noun}{where}, ranked by market cap. The largest are {esc(top3)}. "
                f"Combined market cap {won(tot)}. Prices as of the {asof} close.")
        sec = sec_of.get(next((r["ind"] for r in items), None))
        body = f"<h1>{esc(title)}</h1><p class=\"lead\">{lead}</p>" + table(items) + rel(slug, sec)
        canon = f"{SITE}/list/{slug}/"
        desc = f"{title}{'' if ' index' in noun else ' on KOSPI and KOSDAQ'}: {len(items)} companies by market cap, including {top3}. Price, P/E, revenue and 1-year return."
        os.makedirs(f"docs/list/{slug}", exist_ok=True)
        write_if_changed(f"docs/list/{slug}/index.html", page(slug, f"{title}: Full List by Market Cap", desc, body, canon))
        made.append((slug, title, len(items)))
        groups.setdefault(grp[0], []).append((slug, title, len(items)))
    # 수출 상위 종목: 기업별 수출 추정 A, B 등급, 최근 12개월 추정 수출액 순
    if ex:
        items = [r for r in rows if r["t"] in ex and ex[r["t"]]["grade"] in ("A", "B") and r.get("prev")]
        items.sort(key=lambda r: -ex[r["t"]]["ttm_usd"])
        items = items[:100]
        def ex_cells(r):
            c = ex[r["t"]]
            y = f'{c["yoy_pct"]:,.2f}%' if c["yoy_pct"] is not None else "-"
            return f'<td>{usd(c["ttm_usd"])}</td><td>{y}</td><td class="cn">{esc(c["hs6"][0]["item_en"])}</td>'
        extra = ("<th>Exports, 12M ($)</th><th>Exports YoY</th><th class='cn'>Main Export</th>", ex_cells)
        ym = f"{ex_asof // 100}-{ex_asof % 100:02d}"
        lead = f"The {len(items)} Korean listed companies with the largest estimated exports over the last 12 months, through {ym}."
        body = f"<h1>Korean Export Stocks</h1><p class=\"lead\">{lead}</p>" + table(items, extra) + f'<p class="rel"><a href="exports.html?v=firm">All company export estimates</a></p>' + rel("export-stocks")
        groups.setdefault("Theme", []).append(("export-stocks", "Korean Export Stocks", len(items)))
        os.makedirs("docs/list/export-stocks", exist_ok=True)
        write_if_changed("docs/list/export-stocks/index.html", page("export-stocks", "Korean Export Stocks: Largest Exporters by Estimated Exports",
                         f"Korean listed companies ranked by estimated monthly exports, including {', '.join(r['name'] for r in items[:3])}.", body, f"{SITE}/list/export-stocks/"))
        made.append(("export-stocks", "Korean Export Stocks", len(items)))
    # 팩터 목록 (해외 투자자 검색어: high roe korean stocks, low pe korean stocks, korean dividend stocks, insider buying, buybacks)
    # 모두 전일 종가 기준, 시가총액 1천억원 이상. ROE, P/E 목록은 순이익, EPS, 자본, ROE 부호가 서로 맞는 종목만. 내부자 매수와 자사주 취득은 최근 90일 공시 합계
    big = [r for r in rows if r.get("ind") and r.get("prev") and (prev_vals(r)[0] or 0) >= 1e11]
    pct_ = lambda v: "-" if v is None else f"{v:,.2f}%"
    dy_prev = lambda r: r["dy"] * r["price"] / r["prev"] if (r.get("dy") and r.get("price") and r.get("prev")) else None
    FACT = [
        ("high-roe-korean-stocks", "Korean Stocks With the Highest ROE",
         "Korean stocks with market cap over KRW 100bn ranked by return on equity for FY {fy}",
         sorted([r for r in big if (r.get("roe") or 0) >= 15 and (r.get("ni") or 0) > 0 and (r.get("eps") or 0) > 0 and (r.get("eq") or 0) > 0], key=lambda r: -r["roe"])[:100],
         ("<th>ROE</th><th>Oper. Margin</th>", lambda r: f'<td>{pct_(r.get("roe"))}</td><td>{pct_(r.get("om"))}</td>')),
        ("low-pe-korean-stocks", "Korean Stocks With the Lowest P/E",
         "Korean stocks with market cap over KRW 100bn and positive earnings ranked by P/E, lowest first",
         sorted([r for r in big if prev_vals(r)[2] and prev_vals(r)[2] > 0 and (r.get("eq") or 0) > 0 and (r.get("roe") or 0) > 0 and (r.get("ni") or 0) > 0], key=lambda r: prev_vals(r)[2])[:100],
         ("<th>P/B</th><th>ROE</th>", lambda r: f'<td>{"-" if not r.get("pb") else f"{r["pb"] * r["prev"] / r["price"]:,.2f}"}</td><td>{pct_(r.get("roe"))}</td>')),
        ("high-dividend-korean-stocks", "Korean High Dividend Stocks",
         "Korean stocks with market cap over KRW 100bn ranked by dividend yield",
         sorted([r for r in big if (dy_prev(r) or 0) > 0], key=lambda r: -dy_prev(r))[:100],
         ("<th>Dividend %</th><th>Payout</th>", lambda r: f'<td>{pct_(dy_prev(r))}</td><td>{pct_(r.get("pay"))}</td>')),
        ("insider-buying-korean-stocks", "Korean Stocks With Insider Buying",
         "Korean stocks with market cap over KRW 100bn where officers or major shareholders reported share purchases in the last 90 days, ranked by number of buyers",
         sorted([r for r in big if (r.get("i90") or 0) > 0 and (r.get("ish90") or 0) > 0], key=lambda r: (-r["i90"], -(prev_vals(r)[0] or 0)))[:100],
         ("<th>Insiders 90D</th><th>Shares Bought 90D</th>", lambda r: f'<td>{r["i90"]}</td><td>{r["ish90"]:,.0f}</td>')),
        ("share-buyback-korean-stocks", "Korean Stocks Buying Back Shares",
         "Korean stocks with market cap over KRW 100bn that announced share repurchases in the last 90 days, ranked by amount",
         sorted([r for r in big if (r.get("bb90") or 0) > 0], key=lambda r: -r["bb90"])[:100],
         ("<th>Buyback 90D</th><th>% of Market Cap</th>", lambda r: f'<td>{won(r["bb90"])}</td><td>{pct_(r["bb90"] / prev_vals(r)[0] * 100)}</td>')),
    ]
    fy_ = sc["meta"].get("fy") or ""
    # 순현금 (현금성자산 + 단기금융상품 - 차입금, 사채): 최근 분기 재무상태표, P/C와 Debt/Eq 화면과 같은 계정
    netc = {}
    try:
        import stmtlib
        stmtlib.stmt_load()
        c_of = {v["stock"]: c for c, v in json.load(open("screener_cache/corps.json", encoding="utf-8")).items()}
        for r in big:
            if r.get("sec") == "Financial" or not c_of.get(r["t"]):
                continue
            sd_ = stmtlib.stmt_data(c_of[r["t"]], None, None)
            if not sd_:
                continue
            bs = sd_["q"][0]["v"] if sd_["q"] else (sd_["y"][0]["v"] if sd_["y"] else {})
            if bs.get("cash") is None or not any(bs.get(k) is not None for k in ("std", "cltd", "bonds", "ltd")):
                continue
            netc[r["t"]] = (bs.get("cash") or 0) + (bs.get("sti") or 0) - sum(bs.get(k) or 0 for k in ("std", "cltd", "bonds", "ltd"))
    except Exception as e:
        print("[build_lists] 순현금 건너뜀:", e)
    nonfin = [r for r in big if r.get("sec") != "Financial"]
    FACT += [
        ("net-cash-korean-stocks", "Korean Stocks With the Most Net Cash",
         "Korean non-financial stocks with market cap over KRW 100bn ranked by net cash, cash and short-term investments minus debt, from the latest quarterly balance sheet",
         sorted([r for r in nonfin if (netc.get(r["t"]) or 0) > 0], key=lambda r: -netc[r["t"]])[:100],
         ("<th>Net Cash</th><th>% of Market Cap</th>", lambda r: f'<td>{won(netc[r["t"]])}</td><td>{pct_(netc[r["t"]] / prev_vals(r)[0] * 100)}</td>')),
        ("low-debt-korean-stocks", "Korean Stocks With Low Debt",
         "Korean non-financial stocks with market cap over KRW 100bn and debt below 10% of equity, ranked by market cap",
         sorted([r for r in nonfin if r.get("de") is not None and r["de"] <= 0.1 and (r.get("eq") or 0) > 0], key=lambda r: -(prev_vals(r)[0] or 0))[:100],
         ("<th>Debt/Eq</th><th>ROE</th>", lambda r: f'<td>{r["de"]:,.2f}</td><td>{pct_(r.get("roe"))}</td>')),
        ("high-operating-margin-korean-stocks", "Korean Stocks With the Highest Operating Margin",
         "Korean non-financial stocks with market cap over KRW 100bn and revenue over KRW 50bn ranked by operating margin for FY {fy}",
         sorted([r for r in nonfin if 20 <= (r.get("om") or 0) <= 100 and (r.get("sales") or 0) >= 5e10], key=lambda r: -r["om"])[:100],
         ("<th>Oper. Margin</th><th>Profit Margin</th>", lambda r: f'<td>{pct_(r.get("om"))}</td><td>{pct_(r.get("nm"))}</td>')),
        ("fastest-growing-korean-stocks", "Fastest Growing Korean Stocks",
         "Korean stocks listed for at least two full fiscal years with market cap over KRW 100bn and revenue over KRW 50bn, ranked by revenue growth for FY {fy}",
         sorted([r for r in big if r.get("sg") is not None and r["sg"] > 0 and (r.get("sales") or 0) >= 5e10 and (r.get("ipo") or "9") < f"{int(fy_ or 2025) - 1}-01-01"], key=lambda r: -r["sg"])[:100],
         ("<th>Sales Y/Y FY</th><th>Oper. Margin</th>", lambda r: f'<td>{pct_(r.get("sg"))}</td><td>{pct_(r.get("om"))}</td>')),
    ]
    for slug_, title_, lead_, items_, extra_ in FACT:
        if len(items_) < 5:
            continue
        lead_ = lead_.format(fy=fy_)
        n3 = [r["name"] for r in items_[:3]]
        top3_ = ", ".join(n3[:-1]) + " and " + n3[-1]
        lead = f"{len(items_)} {lead_}. The top three are {esc(top3_)}. Prices as of the {asof} close."
        others = "".join(f'<a href="list/{x[0]}/">{esc(x[1])}</a>' for x in FACT if x[0] != slug_)
        body = f"<h1>{esc(title_)}</h1><p class=\"lead\">{lead}</p>" + table(items_, extra_) + f'<p class="rel">More lists: {others}<a href="screener.html">Stock Screener</a><a href="list/">All lists</a></p>'
        os.makedirs(f"docs/list/{slug_}", exist_ok=True)
        write_if_changed(f"docs/list/{slug_}/index.html", page(slug_, f"{title_}: Top {len(items_)}", f"{title_}: {top3_} and more. {lead_}, with price, P/E, revenue and 1-year return.", body, f"{SITE}/list/{slug_}/"))
        groups.setdefault("Factor", []).append((slug_, title_, len(items_)))
        made.append((slug_, title_, len(items_)))
    # ETF 목록 (해외 투자자 검색어: korean dividend etf, largest korea etf, korea etf inflows)
    def etf_table(items, cols):
        th = "<tr><th>No.</th><th>Symbol</th><th>ETF Name</th>" + "".join(f"<th>{c[0]}</th>" for c in cols) + "</tr>"
        tr = "".join(f'<tr><td>{i}</td><td><a href="stock/{e["t"]}/">{e["t"]}</a></td><td><a href="stock/{e["t"]}/">{esc(e.get("name") or e["t"])}</a></td>'
                     + "".join(f"<td>{c[1](e)}</td>" for c in cols) + "</tr>" for i, e in enumerate(items, 1))
        return f'<div class="tw"><table id="lt"><thead>{th}</thead><tbody>{tr}</tbody></table></div><p class="rel"><button class="ex" type="button" data-copy="#lt">Copy Table</button></p>'
    pc_ = lambda v: "-" if v is None else f"{v:+,.2f}%"
    pn_ = lambda v: "-" if v is None else f"{v:,.2f}%"
    au_ = lambda e: usd(e["aum_usd"]) if e.get("aum_usd") else "-"
    fee_ = lambda e: "-" if e.get("fee") is None else f'{e["fee"]:.4g}%'
    COLS = [("AUM ($)", au_), ("Expense", fee_), ("Dividend", lambda e: pn_(e.get("dy"))), ("1Y Return", lambda e: pc_(e.get("r1y"))), ("Flows 1M", lambda e: pc_(e.get("f1m")))]
    kr_eq = [e for e in ers if e.get("tab") in ("Korea Market Index", "Korea Sector and Theme") and (e.get("asset") or "") == "Equity" and (e.get("lev") in (None, 1))]
    asof_ = (ej.get("meta") or {}).get("asof") if isinstance(ej, dict) else None
    ETF_LISTS = [
        ("korean-dividend-etfs", "Korean Dividend ETFs", "Korean equity ETFs ranked by dividend yield",
         sorted([e for e in kr_eq if e.get("dy") and (e.get("aum_usd") or 0) >= 10e6], key=lambda e: -e["dy"])[:50]),
        ("largest-korean-etfs", "Largest Korean ETFs", "ETFs listed in Korea ranked by assets under management",
         sorted([e for e in ers if e.get("aum_usd")], key=lambda e: -e["aum_usd"])[:50]),
        ("korean-etf-inflows", "Korean Equity ETFs With the Biggest Inflows", "Equity ETFs listed in Korea ranked by one-month fund flows as a percent of assets",
         sorted([e for e in ers if e.get("f1m") is not None and (e.get("aum_usd") or 0) >= 50e6 and (e.get("asset") or "") == "Equity"], key=lambda e: -e["f1m"])[:50]),
        ("low-fee-korean-etfs", "Lowest Fee Korean ETFs", "Equity ETFs listed in Korea ranked by expense ratio, lowest first",
         sorted([e for e in ers if e.get("fee") is not None and e["fee"] > 0 and (e.get("asset") or "") == "Equity" and e.get("lev") in (None, 1) and (e.get("aum_usd") or 0) >= 10e6], key=lambda e: (e["fee"], -(e.get("aum_usd") or 0)))[:50]),
        ("top-return-korean-etfs", "Best Performing Korean ETFs", "ETFs listed in Korea ranked by 1-year total return, excluding leveraged and inverse funds",
         sorted([e for e in ers if e.get("r1y") is not None and e.get("lev") in (None, 1) and (e.get("aum_usd") or 0) >= 10e6], key=lambda e: -e["r1y"])[:50]),
        ("korean-bond-etfs", "Korean Bond ETFs", "Bond ETFs listed in Korea ranked by assets under management",
         sorted([e for e in ers if e.get("tab") == "Bonds" and e.get("aum_usd")], key=lambda e: -e["aum_usd"])[:50]),
    ]
    for slug_, title_, lead_, items_ in ETF_LISTS:
        if not items_:
            continue
        top3_ = ", ".join(e.get("name") or e["t"] for e in items_[:3])
        lead = f"{lead_}. The top three are {esc(top3_)}."
        body = f"<h1>{esc(title_)}</h1><p class=\"lead\">{lead}</p>" + etf_table(items_, COLS) + '<p class="rel"><a href="etf.html">ETF Screener</a><a href="list/">All lists</a>' + "".join(f'<a href="list/{x[0]}/">{esc(x[1])}</a>' for x in ETF_LISTS if x[0] != slug_) + "</p>"
        os.makedirs(f"docs/list/{slug_}", exist_ok=True)
        write_if_changed(f"docs/list/{slug_}/index.html", page(slug_, f"{title_}: {len(items_)} Funds", f"{lead_}: {top3_} and more, with AUM, expense ratio, dividend yield, 1-year return and flows.", body, f"{SITE}/list/{slug_}/"))
        groups.setdefault("ETF", []).append((slug_, title_, len(items_)))
        made.append((slug_, title_, len(items_)))
    # 질문형 허브 'Korean suppliers to X': 공급계약 공시의 계약상대방이 그 회사로 적힌 상장사만 (ops/supplier_hubs.json 규칙)
    try:
        SH = json.load(open("ops/supplier_hubs.json", encoding="utf-8"))
        CB = (json.load(open("screener_cache/contracts.json", encoding="utf-8")).get("by") or {})
    except Exception as e:
        SH, CB = {"hubs": []}, {}
        print("[build_lists] 공급사 허브 건너뜀:", e)
    def cp_norm(x):
        x = re.sub(r"\([^)]*\)|（[^）]*）", "", x or "")
        return re.sub(r"㈜|주식회사|\(주\)|[\s,.]|\b(?:Co|Ltd|Inc|Corp|Corporation|Company)\b", "", x, flags=re.I)
    rowmap = {r["t"]: r for r in rows if r.get("prev")}
    sup_made = []
    for hb in SH.get("hubs", []):
        want = {cp_norm(n).lower() for n in hb["names"]}
        hits = {}
        for t_, lst_ in CB.items():
            if t_ not in rowmap or t_ in hb.get("exclude_t", []):
                continue
            for c in lst_:
                if c.get("d", "") < SH.get("since", "2023-01-01") or not c.get("cp"):
                    continue
                full = (c.get("cp") or "")
                en_in = re.findall(r"\(([^)]*)\)", full)
                if cp_norm(full).lower() in want or any(cp_norm(e).lower() in want for e in en_in):
                    hits.setdefault(t_, []).append(c)
        if len(hits) < 3:
            continue
        items_ = sorted(sorted(hits, key=lambda t: -(prev_vals(rowmap[t])[0] or 0)), key=lambda t: max(c["d"] for c in hits[t]), reverse=True)
        def cells(r, H=hits):
            cs = sorted(H[r["t"]], key=lambda c: c["d"], reverse=True)
            tot = sum(c.get("amt") or 0 for c in cs)
            href_ = f'stock/{r["t"]}/contracts/' if os.path.isfile(f'docs/stock/{r["t"]}/contracts/index.html') else f'stock/{r["t"]}/#contracts'
            return (f'<td><a href="{href_}">{len(cs)}</a></td><td>{cs[0]["d"]}</td><td>{won(cs[0]["amt"]) if cs[0].get("amt") else "-"}</td>'
                    f'<td>{won(tot) if tot else "-"}</td><td class="cn">{esc(cs[0].get("name") or "-")}</td>')
        extra_ = ("<th>Contracts</th><th>Latest</th><th>Latest Amount</th><th>Total Amount</th><th class='cn'>Latest Contract</th>", cells)
        cust = hb["customer"]
        title_ = hb.get("title") or f"Korean Suppliers to {cust}"
        rs_ = [rowmap[t] for t in items_]
        n3 = [r["name"] for r in rs_[:3]]
        top3_ = ", ".join(n3[:-1]) + " and " + n3[-1]
        lead = (f"{len(rs_)} companies listed on KOSPI and KOSDAQ that reported supply or sales contracts with {esc(cust)} since {SH.get('since', '2023-01-01')[:4]}, "
                f"most recent first. Prices as of the {asof} close.")
        others = "".join(f'<a href="list/{x[0]}/">{esc(x[1])}</a>' for x in sup_made)
        body = f"<h1>{esc(title_)}</h1><p class=\"lead\">{lead}</p>" + table(rs_, extra_) + f'<p class="rel">More lists: {others}<a href="list/">All lists</a></p>'
        os.makedirs(f"docs/list/{hb['slug']}", exist_ok=True)
        write_if_changed(f"docs/list/{hb['slug']}/index.html", page(hb["slug"], (f"{title_}: {len(rs_)} Companies" if "Contracts" in title_ else f"{title_}: {len(rs_)} Companies With Contracts"),
                         f"{title_}: {top3_} and {len(rs_) - 3} more KRX-listed companies with reported supply contracts, with contract dates and amounts.", body, f"{SITE}/list/{hb['slug']}/"))
        sup_made.append((hb["slug"], title_, len(rs_)))
        groups.setdefault("Customer", []).append((hb["slug"], title_, len(rs_)))
        made.append((hb["slug"], title_, len(rs_)))
    # 모든 ETF 목록: 분류별 (ETF 종목 페이지가 허브에서 한 번에 연결되게)
    if ers:
        by_c = {}
        for e in ers:
            by_c.setdefault(e.get("cat") or "Other", []).append(e)
        cats_ = sorted(by_c, key=lambda c: (-len(by_c[c]), c))
        COLS2 = [("AUM ($)", au_), ("Expense", fee_), ("1Y Return", lambda e: pc_(e.get("r1y")))]
        def cat_table(items, k):
            th = "<tr><th>Symbol</th><th>ETF Name</th>" + "".join(f"<th>{c[0]}</th>" for c in COLS2) + "</tr>"
            tr = "".join(f'<tr><td><a href="stock/{e["t"]}/">{e["t"]}</a></td><td><a href="stock/{e["t"]}/">{esc(e.get("name") or e["t"])}</a></td>' + "".join(f"<td>{c[1](e)}</td>" for c in COLS2) + "</tr>" for e in items)
            return f'<table id="c{k}"><thead>{th}</thead><tbody>{tr}</tbody></table>'
        toc = '<p class="rel">' + "".join(f'<a href="list/all-korean-etfs/#c{i}">{esc(c)} ({len(by_c[c])})</a>' for i, c in enumerate(cats_)) + "</p>"
        body = (f"<h1>All Korean ETFs</h1><p class=\"lead\">All {len(ers)} ETFs listed on the Korea Exchange in {len(cats_)} categories, each ranked by assets under management.</p>" + toc
                + "".join(f"<h2>{esc(c)}</h2>" + cat_table(sorted(by_c[c], key=lambda e: -(e.get("aum_usd") or 0)), i) for i, c in enumerate(cats_))
                + '<p class="rel"><a href="etf.html">ETF Screener</a><a href="list/">All lists</a>' + "".join(f'<a href="list/{x[0]}/">{esc(x[1])}</a>' for x in ETF_LISTS) + "</p>")
        top3_ = ", ".join(e.get("name") or e["t"] for e in sorted(ers, key=lambda e: -(e.get("aum_usd") or 0))[:3])
        os.makedirs("docs/list/all-korean-etfs", exist_ok=True)
        write_if_changed("docs/list/all-korean-etfs/index.html", page("all-korean-etfs", f"All Korean ETFs: {len(ers)} Funds by Category",
                         f"All {len(ers)} ETFs listed in Korea by category, with AUM, expense ratio and 1-year return, including {top3_}.", body, f"{SITE}/list/all-korean-etfs/"))
        groups.setdefault("ETF", []).append(("all-korean-etfs", "All Korean ETFs", len(ers)))
        made.append(("all-korean-etfs", "All Korean ETFs", len(ers)))
    idx = "<h1>Korean Stock Lists</h1><p class=\"lead\">Lists of Korean stocks by theme, sector and industry, ranked by market cap.</p>" + "".join(
        f'<h2>By {g}</h2><ul class="li">' + "".join(f'<li><a href="list/{s}/">{esc(t)}</a> ({n})</li>' for s, t, n in sorted(groups[g], key=lambda x: x[1])) + "</ul>"
        for g in ("Theme", "Factor", "Customer", "ETF", "Sector", "Industry") if groups.get(g))
    os.makedirs("docs/list", exist_ok=True)
    write_if_changed("docs/list/index.html", page("", "Korean Stock Lists by Industry and Theme", "Lists of Korean stocks on KOSPI and KOSDAQ by industry and theme: semiconductors, batteries, defense, shipbuilding, biotech, beauty, K-pop and more.", idx, f"{SITE}/list/"))
    json.dump([s for s, _, _ in made], open("docs/list/lists.json", "w"))
    # 머리말 검색창의 목록 결과용 (slug, 제목, 종목 수)
    write_if_changed("docs/list/titles.json", json.dumps([[s, t, n] for s, t, n in made], ensure_ascii=False, separators=(",", ":")))
    print(f"[build_lists] 목록 {len(made)}개")


if __name__ == "__main__":
    main()
