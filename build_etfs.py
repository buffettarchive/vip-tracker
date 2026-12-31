#!/usr/bin/env python3
"""
build_etfs.py - ETF 종목 페이지 (docs/stock/<코드>/index.html), Finviz ETF 화면 구성

주식 종목 페이지와 같은 주소, 같은 틀(stock.css, stock.js)을 씀:
  머리말과 가격, 차트, 같은 분류 ETF, 스냅숏 표, 구성 비중(Holdings Breakdown, Top 10 Holdings), 자금 유입, 뉴스, ETF 설명.
시세 칸(가격, 등락, 52주 고저, 기술적 지표)은 stock.js가 docs/stock/q/etf.json에서 채우고,
ETF 고유 항목(운용사, 기초지수, 총보수, 순자산, 자금 유입, 수익률)은 여기서 바로 씀.
자료: docs/etf.json, screener_cache/etf_raw.json, screener_cache/etf_en.json (fetch_etf.py가 만듦)
"""
import json
import os
import re
from urllib.parse import quote

from build_stocks import shell, esc, write_if_changed, SITE, QF, OUT_DIR, Q_DIR, LOGO, nodash, en_only
from build_shell import ADS_HEAD

MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
HANGUL = re.compile(r"[가-힣]")
SECT_LABEL = {"IT": "Technology", "INDUSTRIALS": "Industrials", "FINANCIALS": "Financial", "HEALTHCARE": "Healthcare", "CONSUMER_DISCRETIONARY": "Consumer Cyclical",
              "CONSUMER_STAPLES": "Consumer Defensive", "COMMUNICATION": "Communication Services", "UTILITIES": "Utilities", "REAL_ESTATE": "Real Estate",
              "MATERIALS": "Basic Materials", "ENERGY": "Energy", "UNCLASSIFIED": "Unclassified"}
ASSET_LABEL = {"EQUITY": "Stocks", "BOND": "Bonds", "DERIVATIVES": "Derivatives", "CASH": "Cash and Equivalents", "OTHERS": "Other", "COMMODITY": "Commodities", "REITS": "REITs"}
CTRY_LABEL = {"KR": "South Korea", "US": "United States", "CN": "China", "JP": "Japan", "HK": "Hong Kong", "IN": "India", "VN": "Vietnam", "TW": "Taiwan", "DE": "Germany",
              "GB": "United Kingdom", "FR": "France", "MISC": "Other"}
HOLD_FIXED = {"원화예금": "KRW Deposits", "원화현금": "KRW Cash", "현금": "Cash", "설정현금액": "Creation Cash", "미국달러": "US Dollar", "달러": "US Dollar", "예금": "Deposits"}


def load(p, d=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return d


def n0(v):
    return "-" if v is None else f"{v:,.0f}"


def f2(v):
    return "-" if v is None else f"{v:,.2f}"


def pcs(v):
    if v is None:
        return "-"
    return f'<span class="{"up" if v > 0 else "dn" if v < 0 else ""}">{v:,.2f}%</span>'


def big(v, cur=""):
    if v is None:
        return "-"
    a = abs(v)
    return cur + (f"{v / 1e12:,.2f}T" if a >= 1e12 else f"{v / 1e9:,.2f}B" if a >= 1e9 else f"{v / 1e6:,.2f}M" if a >= 1e6 else f"{v:,.0f}")


def date_en(s):
    s = re.sub(r"\D", "", str(s or ""))
    return f"{MON[int(s[4:6]) - 1]} {int(s[6:8])}, {s[:4]}" if len(s) == 8 else "-"


def main():
    E = load("docs/etf.json")
    R = (load("screener_cache/etf_raw.json", {}) or {}).get("etfs", {})
    D = load("screener_cache/etf_en.json", {}) or {}
    scr = load("docs/screener.json", {}) or {}
    if not E:
        raise SystemExit("docs/etf.json 없음")
    fl = E["meta"]["fields"]
    rows = [dict(zip(fl, x)) for x in E["rows"]]
    # 구성종목 이름 → 국내 상장 종목 (영문명, 코드)
    ko_t, ko_en = {}, {}
    if scr:
        sf = scr["meta"]["fields"]
        for x in scr["rows"]:
            o = dict(zip(sf, x))
            ko_t[re.sub(r"\s+", "", o.get("ko") or "")] = (o["t"], o.get("name"))
            ko_en[re.sub(r"\s+", "", o.get("ko") or "")] = o.get("name")
            TNAME[o["t"]] = o.get("name")
        import fetch_etf
        for o in (dict(zip(sf, x)) for x in scr["rows"]):
            fetch_etf.KO_TICK[re.sub(r"\s+", "", o.get("ko") or "")] = o["t"]
            fetch_etf.EN_TICK[re.sub(r"[^A-Z0-9&]", "", (o.get("name") or "").upper())] = o["t"]
    # 1) 시세 묶음 (stock.js가 머리말 가격과 시세 칸을 채움)
    meta = {"updated": E["meta"].get("asof"), "asof": (E["meta"].get("asof") or "")[:10], "intraday": False, "fx": E["meta"].get("fx"), "counts": {"KOSPI": len(rows)}}
    q = []
    for r in rows:
        o = dict(r)
        o.update({"x": "KOSPI", "mcap": r.get("aum"), "mcap_usd": r.get("aum_usd"), "rank": None})
        q.append([o.get(k) for k in QF])
    write_if_changed(f"{Q_DIR}/etf.json", json.dumps({"meta": dict(meta, fields=QF), "rows": q}, ensure_ascii=False, separators=(",", ":")))

    head, header, footer = shell()
    by_cat = {}
    for r in rows:
        by_cat.setdefault(r.get("cat"), []).append(r)
    changed = 0
    for r in rows:
        changed += write_if_changed(f"{OUT_DIR}/{r['t']}/index.html", en_only(nodash(page(r, R.get(r["t"]) or {}, D, ko_t, ko_en, by_cat, head, header, footer, meta))))
    print(f"[build_etfs] ETF 페이지 {len(rows)}개 중 {changed}개 갱신")


LIST_KW = [("semiconductor-stocks", r"semiconductor|chip"), ("battery-stocks", r"battery|2nd battery|secondary"), ("defense-stocks", r"defen[cs]e|aerospace"),
           ("shipbuilding-stocks", r"shipbuild|shipping|ship"), ("biotech-stocks", r"bio"), ("pharmaceutical-stocks", r"pharma|healthcare"), ("beauty-cosmetics-stocks", r"cosmetic|beauty"),
           ("entertainment-kpop-stocks", r"entertainment|k-pop|media|content"), ("game-stocks", r"game"), ("auto-stocks", r"auto|car|vehicle|mobility"), ("steel-stocks", r"steel|metal"),
           ("chemical-stocks", r"chemical"), ("display-stocks", r"display"), ("bank-stocks", r"bank|financ")]


_ETF_LIST_OF = None


def etf_lists_of(t):
    """ETF 목록 페이지(/list/*-etfs/)에 든 ETF -> [(slug, 제목)]. 목록 페이지의 표에서 읽음"""
    global _ETF_LIST_OF
    if _ETF_LIST_OF is None:
        _ETF_LIST_OF = {}
        try:
            for slug, title, _n in json.load(open("docs/list/titles.json", encoding="utf-8")):
                if not slug.endswith("-etfs"):
                    continue
                h = open(f"docs/list/{slug}/index.html", encoding="utf-8").read()
                for c in dict.fromkeys(re.findall(r'href="stock/([0-9A-Z]{6})/"', h)):
                    _ETF_LIST_OF.setdefault(c, []).append((slug, title))
        except Exception as e:
            print("[build_etfs] ETF 목록 읽기 건너뜀:", e)
    return _ETF_LIST_OF.get(t, [])


def related_list(r):
    """국내 주식 ETF의 테마, 섹터와 맞는 종목 목록 페이지 (/list/)"""
    if (r.get("region") or "").lower() not in ("south korea", "korea", ""):
        return None
    txt = " ".join(str(r.get(k) or "") for k in ("sect", "tag", "name", "idx")).lower()
    for slug_, rx in LIST_KW:
        if re.search(rx, txt) and os.path.exists(f"docs/list/{slug_}/index.html"):
            return slug_
    return None


def holding_name(nm, D, ko_t, ko_en):
    """구성종목 이름: 국내 상장 종목이면 영문명과 주식 페이지 링크, 아니면 규칙과 번역 사전"""
    from fetch_etf import hold_rule, tick_of
    t = tick_of(nm)
    if t and t in TNAME:
        return f'<a href="/stock/{t}/">{esc(TNAME[t] or nm)}</a>', t
    en = hold_rule(nm, ko_en) or (D.get("hold") or {}).get(nm)
    if en:
        return esc(en), None
    return None, None


TNAME = {}


def bars(items, label):
    items = [(k, v) for k, v in items if v and v > 0.005]
    if not items:
        return ""
    mx = max(v for _, v in items)
    rows = "".join(f'<div class="hb"><span class="l">{esc(label.get(k, k))}</span><span class="b"><i style="width:{min(100, v / mx * 100):.1f}%"></i></span><span class="v">{v:.1f}%</span></div>'
                   for k, v in sorted(items, key=lambda kv: -kv[1]))
    return rows


def page(r, raw, D, ko_t, ko_en, by_cat, head, header, footer, meta):
    t, name, ko = r["t"], r.get("name") or r.get("ko"), r.get("ko")
    w = raw.get("wise") or {}
    idx = r.get("idx")
    title = f"{name} ({t}.KS) ETF Price, Holdings and Fund Flows | koreanstocks"
    summ = (D.get("summary") or {}).get((raw.get("summary") or "").strip())
    # 검색 설명문: 숫자 먼저 (순자산 달러, 보수, 1년 수익률, 분배율), 180자 이내
    nums_ = ([f"AUM {big(r.get('aum_usd'), '$')}"] if r.get("aum_usd") else []) + ([f"expense ratio {r['fee']:.4g}%"] if r.get("fee") is not None else []) + \
            ([f"1-year return {r['r1y']:+.2f}%"] if r.get("r1y") is not None else []) + ([f"dividend yield {r['dy']:.2f}%"] if r.get("dy") else [])
    desc = f"{name} ({t}.KS) ETF: " + ", ".join(nums_) + "." + (f" Tracks the {idx}." if idx else "") + " Holdings and fund flows in English."
    if len(desc) > 180:
        desc = f"{name} ({t}.KS) ETF: " + ", ".join(nums_) + ". Holdings and fund flows in English."
    if len(desc) > 180:
        desc = f"{name} ({t}.KS) ETF: " + ", ".join(nums_) + "."
    lev = r.get("lev")
    hedge = "Hedged" if re.search(r"\(H\)|\(합성 H\)|H\)$", ko or "") else "-"
    cu = w.get("cu") or []
    top10 = [h for h in cu[:10] if h[2] is not None]
    top10w = sum(h[2] for h in top10) if len(top10) == min(10, len(cu)) and top10 else None
    flows = raw.get("flows") or {}
    aum = r.get("aum")
    S = lambda v: ("static", v)
    cells = [
        ("Category", S(esc(r.get("cat") or "-"))), ("Asset Type", S(esc(r.get("asset") or "-"))), ("Sponsor", S(esc(r.get("iss") or "-"))),
        ("Index", S(esc(idx or "-"))), ("ETF Type", S(esc(r.get("typ") or "-"))), ("Active/Passive", S("Active" if r.get("act") else "Passive")),
        ("Inverse/Leveraged", S("-" if lev in (None, 1) else f"{lev:g}x")), ("Currency Hedge", S(hedge)), ("Tax Treatment", S(esc(r.get("tax") or "-"))),
        ("Inception", S(date_en(raw.get("listed")))), ("Market Makers", S(str(r["lp"]) if r.get("lp") else "-")),
        ("Tags", S(esc(r.get("tag") or "-"))), ("Sector/Theme", S(esc(r.get("sect") or "-"))), ("Region", S(esc(r.get("region") or "-"))),
        ("Total Holdings", S(n0(r.get("nh")) if r.get("nh") else "-")), ("Top 10 Weight", S(f"{top10w:.2f}%" if top10w else "-")),
        ("Expense", S(f'{r["fee"]:.4g}%' if r.get("fee") is not None else "-")), ("Dividend TTM", S(f'{r["dy"]:.2f}%' if r.get("dy") else "-")),
        ("AUM", S(big(aum, "&#8361;"))), ("AUM ($)", S(big(r.get("aum_usd"), "$"))), ("NAV/sh", S(f2(r.get("nav")))),
        ("Prem/Disc to NAV", S(pcs(r.get("dev")))),
        ("Tracking Error", S(f'{r["te"]:.2f}%' if r.get("te") is not None else "-")),
        ("Return% 1Y", S(pcs(r.get("r1y")))), ("Return% 3Y", S(pcs(r.get("r3y")))), ("Return% 5Y", S(pcs(r.get("r5y")))), ("Return% 10Y", S(pcs(r.get("r10y")))),
        ("Return% YTD", S(pcs(r.get("rytd")))), ("Flows% 1W", S(pcs(r.get("f1w")))), ("Flows% 1M", S(pcs(r.get("f1m")))), ("Flows% 3M", S(pcs(r.get("f3m")))),
        ("Flows% YTD", S(pcs(r.get("fytd")))), ("Flows% 1Y", S(pcs(r.get("f1y")))), ("Shs Outstand", S(big(r.get("shs")))), ("Foreign Own", S(f'{r["frg"]:.2f}%' if r.get("frg") is not None else "-")),
        ("52W High", "h52"), ("52W Low", "l52"), ("Volatility", "volw"), ("ATR (14)", "atr"), ("RSI (14)", "rsi"), ("Beta", "beta"),
        ("SMA20", "sma20"), ("SMA50", "sma50"), ("SMA200", "sma200"), ("Rel Volume", "relvol"), ("Avg Volume", "avgvol"),
        ("Volume", "vol"), ("Trading Value", "tval"), ("Perf Week", "pw"), ("Perf Month", "pm"), ("Perf MTD", S(pcs(r.get("pmtd")))), ("Perf Quarter", "pq"),
        ("Perf Half Y", "ph"), ("Perf YTD", "pytd"), ("Perf Year", "py"), ("Perf 3Y", S(pcs(r.get("p3y")))), ("Perf 5Y", S(pcs(r.get("p5y")))), ("Perf 10Y", S(pcs(r.get("p10y")))),
        ("Prev Close", "prev"), ("Open", "open"), ("Day Range", "range"), ("Gap", "gap"), ("Change from Open", "open_chg"), ("Price", "price"), ("Change %", "chg"),
    ]
    per = -(-len(cells) // 6)
    snap = '<div class="snapw">' + "".join(
        "<table><tbody>" + "".join(
            (f'<tr><td class="l">{esc(lab)}</td><td class="v"><span class="tx" title="{re.sub(r"<[^>]+>", "", k[1])}">{k[1]}</span></td></tr>' if isinstance(k, tuple) else f'<tr><td class="l">{esc(lab)}</td><td class="v" data-k="{k}">-</td></tr>')
            for lab, k in cells[i * per:(i + 1) * per]) + "</tbody></table>" for i in range(6)) + "</div>"
    # 구성 비중과 상위 종목
    asset_b = bars((raw.get("asset") or {}).items(), ASSET_LABEL)
    sect_b = bars([(k, v) for k, v in (raw.get("sector") or {}).items() if k != "UNCLASSIFIED"], SECT_LABEL)
    ctry_b = bars((raw.get("country") or {}).items(), CTRY_LABEL)
    hb = "".join(f'<div class="hg"><div class="hh">{h}</div>{b}</div>' for h, b in (("Sectors", sect_b), ("Asset Class", asset_b), ("Countries", ctry_b)) if b)
    trs, weighted = [], any(h[2] is not None for h in cu[:10])
    if not weighted and any((h[1] or 0) <= 0 for h in cu[:10]):
        cu = []                 # 비중도 수량도 없는 목록(단기 자금, 채권 일부)은 보여 주지 않음
    for h in cu[:10]:
        nm, tk = holding_name(h[0], D, ko_t, ko_en)
        if not nm:
            continue
        trs.append(f'<tr><td class="ell2">{nm}</td><td class="r">{f"{h[2]:.2f} %" if h[2] is not None else "-"}</td><td class="r">{f"{h[1]:,.2f}".rstrip("0").rstrip(".") if h[1] is not None else "-"}</td></tr>')
    asof = w.get("cu_dt")
    top_html = ""
    if trs:
        top_html = ('<div class="th"><div class="hh">' + ("Top 10 Holdings" if weighted else "Holdings, Largest by Shares per CU") + '</div><table class="st bd"><colgroup><col><col style="width:22%"><col style="width:24%"></colgroup>'
                    '<thead><tr><th>Name</th><th class="r">% Holdings</th><th class="r">Shares per CU</th></tr></thead><tbody>' + "".join(trs) + "</tbody></table>"
                    + (f'<p class="hn">{"Percent of portfolio in top 10 holdings " + format(top10w, ".2f") + " %. " if top10w else ""}{n0(r.get("nh"))} holdings in total. '
                       '</p>') + "</div>")
    hold_html = f'<div class="blk eh" id="holdings"><div class="hbk"><div class="hh0">Holdings Breakdown</div>{hb or "<p class=hn>No breakdown published.</p>"}</div>{top_html}</div>' if (hb or top_html) else ""
    # 자금 유입 (네이버 누적 순유입, 기간별)
    per_f = [("1W", "1w"), ("1M", "1m"), ("3M", "3m"), ("6M", "6m"), ("YTD", "Ytd"), ("1Y", "1y")]
    fv = [(lab, flows.get(k)) for lab, k in per_f if flows.get(k) is not None]
    flow_html = ""
    if fv:
        mx = max(abs(v) for _, v in fv) or 1
        fr = "".join(f'<div class="fr"><span class="l">{lab}</span><span class="z"><i class="{"p" if v >= 0 else "n"}" style="width:{abs(v) / mx * 50:.1f}%"></i></span>'
                     f'<span class="v {"up" if v > 0 else "dn" if v < 0 else ""}">{big(v, "&#8361;")}</span><span class="v2">{f"{v / aum * 100:+.2f}% of AUM" if aum else ""}</span></div>' for lab, v in fv)
        flow_html = (f'<div class="blk ef" id="flows"><div class="hh0">Fund Flows</div><p class="hn">Net creations minus redemptions, cumulative over each period, as of {esc(raw.get("flows_asof") or "-")}. '
                     f'Net assets {big(aum, "&#8361;")}.</p>{fr}</div>')
    # 같은 분류 ETF (순자산 순)
    peers = [[p["t"], p.get("name") or p.get("ko")] for p in sorted(by_cat.get(r.get("cat"), []), key=lambda p: -(p.get("aum") or 0)) if p["t"] != t][:8]
    cats = (f'<a href="etf.html?f=etf_cat_{0}">{esc(r.get("cat") or "")}</a>' if False else f'<span>{esc(r.get("cat") or "")}</span>') + \
           (f'<span>{esc(r.get("region"))}</span>' if r.get("region") else "") + f'<span>{esc(r.get("asset") or "")}</span><a href="etf.html">KOSPI</a>'
    facts = [("ETF", esc(name) + (f' <span lang="ko">{esc(ko)}</span>' if ko and ko != name else "")), ("Listing", f"KOSPI: {t}"), ("Sponsor", esc(r.get("iss") or "-")), ("Index", esc(idx or "-")),
             ("Inception", date_en(raw.get("listed")))]
    rl = related_list(r)
    if rl:
        facts.append(("Related Stocks", f'<a href="/list/{rl}/">{esc(rl.replace("-stocks", "").replace("-", " ").title())} stocks</a>'))
    el_all = etf_lists_of(t)
    el = [x for x in el_all if x[0] != "all-korean-etfs"][:2] + [x for x in el_all if x[0] == "all-korean-etfs"]
    if el:
        facts.append(("ETF Lists", ", ".join(f'<a href="/list/{a}/">{esc(b)}</a>' for a, b in el)))
    url = (w.get("url") or "").strip()
    if url:
        u = re.sub(r"^(https?)/+", r"\1://", url)                 # 원문에 콜론이 빠진 주소 (http//www.kodex.com/)
        u = u if re.match(r"https?://", u) else "https://" + u.lstrip("/")
        facts.append(("Website", f'<a href="{esc(u)}" target="_blank" rel="noopener nofollow">{esc(re.sub(r"^https?://(www\\.)?", "", u).rstrip("/"))}</a>'))
    if summ:
        # 운용사 설명 번역문 정리: 원문의 <br> 줄바꿈 표시, 'Please note that' 같은 안내문 투
        summ = re.sub(r"(\s*,?\s*<br\s*/?>\s*)+,?\s*", " ", summ, flags=re.I)
        summ = re.sub(r"\bPlease note that\s+(\w)", lambda m: m.group(1).upper(), summ)
        summ = re.sub(r"\s{2,}", " ", summ).strip()
    about = f'<p class="ed">{esc(summ)}</p>' if summ else (f'<p class="ed">{esc(name)} is an exchange traded fund listed on the Korea Exchange that tracks the {esc(idx)}.</p>' if idx else "")
    prof = (f'<div class="blk" id="profile"><div class="hh0">ETF Description</div>{about}<div class="lnk" style="height:auto;flex-wrap:wrap;justify-content:flex-start;gap:4px 24px;margin-top:8px;color:var(--mut)">'
            + "".join(f'<span>{k}: <span style="color:var(--tx2)">{v}</span></span>' for k, v in facts) + "</div></div>")
    tabs = [("overview", "Overview")] + ([("holdings", "Holdings")] if hold_html else []) + ([("flows", "Fund Flows")] if flow_html else []) + [("news", "News"), ("profile", "Profile")]
    tabs_html = "".join(f'<a href="/stock/{t}/#{k}"{" class=on" if k == "overview" else ""}>{v}</a>' for k, v in tabs)
    logo = f'<span class="logo" style="position:relative">{esc((name or t)[0])}</span>'
    ld = {"@context": "https://schema.org", "@type": "InvestmentFund", "name": name, "alternateName": ko, "tickerSymbol": f"KOSPI:{t}", "url": f"{SITE}/stock/{t}/"}
    # Peers written into the page as plain links, same markup stock.js used to add
    peer_tk = "".join(f'<a class="tk" href="stock/{p}/" title="{esc(nm or "")}"><i>{p[0]}<img src="https://ssl.pstatic.net/imgstock/fn/real/logo/stock/Stock{p}.svg" alt="" width="14" height="14" loading="lazy" onerror="this.remove()"></i>{p}</a>' for p, nm in peers)
    data = {"peers": peers, "fil": []}
    body = f"""<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}" />
<link rel="canonical" href="{SITE}/stock/{t}/" />
<meta property="og:title" content="{esc(name)} ({t}) ETF | koreanstocks" />
<meta property="og:description" content="{esc(desc)}" />
<meta property="og:url" content="{SITE}/stock/{t}/" />
<link rel="stylesheet" href="stock/stock.css?v=6" />
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
{ADS_HEAD}</head>
<body data-t="{t}" data-sym="{t}.KS" data-en="{esc(re.sub(r"[^A-Za-z0-9 .&'-]", "", name or "").strip())}" data-q="etf" data-ind="" data-x="KOSPI" data-etf="1">
{header.replace("__SELF__", f"/stock/{t}/").replace('class="nl" href="etf.html"', 'class="nl on" href="etf.html"')}
<main class="qp" id="overview">
  <div class="qh">
    <div class="ql">{logo}<h1>{t}</h1><span class="co">{esc(name)}</span>{f'<span class="ko" lang="ko">{esc(ko)}</span>' if ko and ko != name else ""}</div>
    <div class="qr"><span class="px" id="price">&nbsp;</span><div class="pi"><span class="d" id="asof"></span><span class="c" id="chg"></span></div></div>
  </div>
  <div class="qtabs"><nav aria-label="Sections">{tabs_html}</nav><div class="cats">{cats}</div></div>
  <div class="why" id="why" hidden></div>
  <section class="ch" id="chart">
    <div class="tb">
      <div class="grp"><a class="btn" href="etf.html?t={t}" rel="nofollow" title="Open in the ETF screener"><svg width="16" height="16" viewBox="0 0 16 16"><path d="M2 3h12v1.5H2zm2 4.25h8v1.5H4zm2 4.25h4V13H6z"/></svg>Screen</a><a class="btn" href="watchlist.html?add={t}" rel="nofollow" title="Add to watchlist"><svg width="16" height="16" viewBox="0 0 16 16"><path d="M8 1.5l1.9 4 4.4.5-3.3 3 .9 4.4L8 11.2l-3.9 2.2.9-4.4-3.3-3 4.4-.5z"/></svg>Watchlist</a></div>
      <div class="grp"><button class="btn ol" type="button" id="ctype">Candle</button>{''.join(f'<button type="button" class="tf" data-v="{v}">{l}</button>' for v, l in (("i", "Intraday"), ("d", "Daily"), ("w", "Weekly"), ("m", "Monthly")))}</div>
      <div class="grp"><button class="btn ic" type="button" id="creset" title="Reset zoom"><svg width="16" height="16" viewBox="0 0 16 16"><path d="M8 2a6 6 0 1 1-5.66 8h1.6A4.5 4.5 0 1 0 4.6 4.6L6.5 6.5H1.5v-5l2.03 2.03A5.98 5.98 0 0 1 8 2z"/></svg></button></div>
    </div>
    <div class="pane" id="pane"><canvas id="cv"></canvas><div class="leg" id="cleg"></div><div class="zm"><button type="button" data-z="-1" title="Zoom out">&minus;</button><button type="button" data-z="1" title="Zoom in">+</button></div></div>
  </section>
  <div class="ad" data-ad="leader" hidden style="margin-bottom:16px"></div>
  <div class="lnk"><div class="row" id="peers"{"" if peer_tk else " hidden"}><a href="etf.html">Peers</a>{peer_tk}</div><a class="to" href="#holdings">Scroll to Holdings &darr;</a></div>
  {snap}
  {hold_html}
  {flow_html}
  <div class="blk nw cut" id="news" hidden><div class="l"><table><tbody id="nws"></tbody></table></div><div class="r"><div class="ad" data-ad="rect" hidden style="margin-bottom:10px"></div></div></div>
  <button class="more" type="button" id="newsmore" hidden><svg width="16" height="16" viewBox="0 0 16 16"><path d="M4.5 6l3.5 3.5L11.5 6z"/></svg>Show Previous News</button>
  {prof}
  <div class="ad" data-ad="wide" hidden style="margin-top:16px"></div>
  <script type="application/json" id="qd">{json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}</script>
</main>
{footer}
<script src="fv.js?v=12"></script>
<script src="stock/stock.js?v=12"></script>
</body>
</html>
"""
    return head + body


if __name__ == "__main__":
    main()
