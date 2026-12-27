"""
ops/smoke_test.py - 배포 전 정상 작동 점검 (모든 페이지 열기, 자바스크립트 오류, 핵심 요소와 클릭 동작)

사용: python3 ops/smoke_test.py            (docs 폴더를 임시 서버로 띄워 검사)
      python3 ops/smoke_test.py --live     (https://koreanstocks.net 실제 사이트 검사, 네트워크가 열린 환경에서)
워커(차트, 뉴스, 애널리스트) 응답은 로컬 검사에서 가짜 데이터로 대신함. 실패가 하나라도 있으면 종료 코드 1.
"""
import sys, json, time, threading, functools, http.server, socketserver, os
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright

LIVE = "--live" in sys.argv
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def series(r):
    n, step = {"1d": (78, 300), "5d": (130, 900)}.get(r, (200, 86400))
    t0 = int(time.time()) // 86400 * 86400 if r == "1d" else int(time.time()) - n * step
    o = {"t": [], "o": [], "h": [], "l": [], "c": [], "v": [], "prev": 100.0, "i": {"1d": "5m", "5d": "15m"}.get(r, "1d")}
    p = 100.0
    for k in range(n):
        q = p * (1 + (0.002 if k % 3 else -0.003))
        o["t"].append(t0 + k * step); o["o"].append(p); o["c"].append(q); o["h"].append(max(p, q) * 1.002); o["l"].append(min(p, q) * 0.998); o["v"].append(1000 + k)
        p = q
    return o


def worker(route):
    u = urlparse(route.request.url)
    if u.path == "/news":
        body = {"items": [{"t": "Test headline", "ko": "테스트", "u": "https://example.com", "s": "연합뉴스", "d": int(time.time()) - 3600}]}
    elif u.path == "/analyst":
        body = {"tmean": 1000, "rmean": 4.0, "reps": [{"d": int(time.time()), "f": "키움증권", "t": "Report", "ko": "리포트", "u": "https://example.com"}]}
    else:
        body = series(parse_qs(u.query).get("r", ["2y"])[0])
    route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps(body))


def main():
    base = "https://koreanstocks.net"
    if not LIVE:
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
        http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
        srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.route("**/*googletagmanager*", lambda r: r.abort())
        pg.route("**/fonts.g*/**", lambda r: r.abort())
        pg.route("**/cdn.jsdelivr.net/**", lambda r: r.abort())
        if not LIVE:
            pg.route("**/*workers.dev/**", worker)

        def open_(path, wait=1500):
            errs.clear(); pg.goto(base + path); pg.wait_for_timeout(wait)

        def count(sel):
            return pg.locator(sel).count()

        # Home
        open_("/", 2500)
        check("home: no script errors", not errs, "; ".join(errs[:2]))
        check("home: signal tables", count("#sigL tbody tr") >= 15 and count("#sigR tbody tr") >= 15)
        check("home: breadth bars", count("#stats .ms") == 4)
        check("home: insider tables", count("#insL tbody tr") >= 1)
        check("home: heatmap drawn", pg.evaluate("document.getElementById('hm').width > 0"))
        check("home: index charts", pg.evaluate("document.getElementById('ix0').width > 0"))
        # Search
        pg.fill(".fv-search input", "hyundai"); pg.wait_for_timeout(800)
        check("search: results", count(".fv-sr a") >= 5)
        pg.keyboard.press("Enter"); pg.wait_for_timeout(1500)
        check("search: enter opens stock page", "/stock/" in pg.url, pg.url)

        # Screener
        open_("/screener.html", 2500)
        check("screener: no script errors", not errs, "; ".join(errs[:2]))
        check("screener: 20 rows", count("#res tbody tr") == 20)
        before = pg.text_content("#total")
        pg.select_option("#f-exch", index=1); pg.wait_for_timeout(400)
        check("screener: filter changes total", pg.text_content("#total") != before)
        nf = count("#fgrid select")
        check("screener: Finviz-level filter count", nf >= 60, f"{nf} filters")
        bad = pg.evaluate("""() => { const out = []; for (const s of document.querySelectorAll('#fgrid select')) { const prev = s.value;
            for (let i = 1; i < s.options.length; i++) { s.selectedIndex = i; try { s.dispatchEvent(new Event('change')); } catch (e) { out.push(s.id + ':' + e.message); } }
            s.value = ''; s.dispatchEvent(new Event('change')); } return out; }""")
        check("screener: every filter option runs", not bad and not errs, "; ".join((bad or errs)[:3]))
        pg.click("#res th[data-k=chg]"); pg.wait_for_timeout(300)
        check("screener: sort by change", "-chg" in pg.url or "o=chg" in pg.url, pg.url)
        for v in ["val", "fin", "own", "perf", "tech", "custom"]:
            pg.click(f"#vtabs button[data-v={v}]"); pg.wait_for_timeout(300)
            check(f"screener: view {v}", count("#res tbody tr") >= 1 and not errs)
        for v, sel in [("charts", "#alt .cc"), ("tickers", "#alt .tgrid a"), ("maps", "#alt canvas"), ("stats", "#alt tbody tr")]:
            pg.click(f"#vtabs button[data-v={v}]"); pg.wait_for_timeout(700)
            check(f"screener: view {v}", count(sel) >= 1 and not errs)
        open_("/screener.html?v=999&f=zzz_9&s=nope", 2500)
        check("screener: bad address still loads", count("#res tbody tr") == 20 and not errs)

        # Stock screener has only finviz.com filters and signals; Korean extras live on the VIP screener
        open_("/screener.html", 2500)
        check("screener: no VIP filters", count("#f-k_tsy") == 0 and count("#f-k_ins30") == 0)
        sig = pg.evaluate("[...document.querySelectorAll('#signal option')].map(o => o.textContent)")
        check("screener: finviz signal list", "Recent Insider Buying" in sig and "Insider Buying Cluster" not in sig, str(len(sig)))
        open_("/vip.html", 2500)
        check("vip: no script errors", not errs, "; ".join(errs[:2]))
        check("vip: VIP filters", count("#f-k_tsy") == 1 and count("#f-k_ins30") == 1 and count("#f-k_frown") == 1)
        pg.evaluate("() => { const s = document.querySelector('#f-k_ins90'); s.selectedIndex = 1; s.dispatchEvent(new Event('change')); }"); pg.wait_for_timeout(400)
        check("vip: insider filter narrows", count("#res tbody tr") >= 1 and "/ 2,5" not in (pg.text_content("#total") or ""))
        pg.click("#vtabs button[data-v=vip]"); pg.wait_for_timeout(300)
        check("vip: VIP view", count("#res tbody tr") >= 1 and not errs)

        # ETF screener (same page, ETF data and filters)
        open_("/etf.html", 2500)
        check("etf: no script errors", not errs, "; ".join(errs[:2]))
        check("etf: 20 rows", count("#res tbody tr") == 20)
        check("etf: English names", pg.evaluate("[...document.querySelectorAll('#res tbody td.co')].every(td => !/[\\uac00-\\ud7a3]/.test(td.textContent))"))
        before = pg.text_content("#total")
        pg.evaluate("() => { const s = document.querySelector('#f-etf_lev'); s.selectedIndex = 3; s.dispatchEvent(new Event('change')); }"); pg.wait_for_timeout(400)
        check("etf: inverse filter changes total", pg.text_content("#total") != before)
        bad = pg.evaluate("""() => { const out = []; for (const s of document.querySelectorAll('#fgrid select')) {
            for (let i = 1; i < s.options.length; i++) { s.selectedIndex = i; try { s.dispatchEvent(new Event('change')); } catch (e) { out.push(s.id + ':' + e.message); } }
            s.value = ''; s.dispatchEvent(new Event('change')); } return out; }""")
        check("etf: every filter option runs", not bad and not errs, "; ".join((bad or errs)[:3]))
        for v in ["an", "perf", "tech", "custom"]:
            pg.click(f"#vtabs button[data-v={v}]"); pg.wait_for_timeout(300)
            check(f"etf: view {v}", count("#res tbody tr") >= 1 and not errs)
        for v, sel in [("tickers", "#alt .tgrid a"), ("maps", "#alt canvas"), ("stats", "#alt tbody tr")]:
            pg.click(f"#vtabs button[data-v={v}]"); pg.wait_for_timeout(700)
            check(f"etf: view {v}", count(sel) >= 1 and not errs)

        # ETF page (same quote layout as stocks)
        open_("/stock/069500/", 2500)
        check("etf page: no script errors", not errs, "; ".join(errs[:2]))
        check("etf page: price filled", (pg.text_content("#price") or "").strip() not in ("", "\xa0"))
        check("etf page: top holdings", count("#holdings .th tbody tr") >= 5)
        check("etf page: snapshot from quote file", pg.evaluate("[...document.querySelectorAll('.snapw td[data-k]')].filter(td => td.textContent.trim() !== '-').length") >= 15)
        check("etf page: fund flows", count("#flows .fr") >= 3)
        pg.fill(".fv-search input", "kodex"); pg.wait_for_timeout(800)
        check("search: finds ETFs", count(".fv-sr a") >= 3)
        open_("/etf.html", 2500)
        check("etf screener: ticker links to ETF page", "/stock/" in (pg.get_attribute("#res tbody tr:first-child td:nth-child(2) a", "href") or ""))

        # Held by (ETF holdings)
        open_("/stock/005930/", 2000)
        check("stock page: held by ETFs", pg.locator(".lnk .row a.tk[href^='/stock/']").count() >= 3)
        open_("/screener.html?ft=etf", 2500)
        nopt = pg.evaluate("document.querySelector('#f-etf_heldby') ? document.querySelector('#f-etf_heldby').options.length : 0")
        check("screener: Held By filter options", nopt > 50, str(nopt))
        open_("/screener.html?f=idx_0", 2500)
        tot = pg.text_content("#total") or ""
        check("screener: Index filter KOSPI 200", "/ 19" in tot or "/ 20" in tot, tot)

        # Charts workspace
        open_("/charts.html", 3000)
        check("charts: no script errors", not errs, "; ".join(errs[:2]))
        check("charts: four panes with data", count(".pn") == 4 and pg.evaluate("[...document.querySelectorAll('.pn .lg')].filter(l => l.textContent.includes('O ')).length") >= 3)
        pg.click("#lay button[data-l='6']"); pg.wait_for_timeout(1500)
        check("charts: six-pane layout", count(".pn") == 6 and not errs)

        # Calendar
        for v, sel in [("earnings", "#days a"), ("dividends", "#days a"), ("economic", "table.ct.ec")]:
            open_("/calendar.html?v=" + v, 2000)
            check(f"calendar {v}: no script errors", not errs, "; ".join(errs[:2]))
            check(f"calendar {v}: rendered", count(sel) >= 5 and count("#out table") >= 1)
        open_("/calendar.html?v=dividends&w=2026-12-28&d=2026-12-31", 2000)
        check("calendar: dividend rows on a record date", count("#out tbody tr:not(.none)") >= 1)

        # Watchlist and portfolio (browser storage)
        open_("/watchlist.html", 2500)
        check("watchlist: no script errors", not errs, "; ".join(errs[:2]))
        pg.click("#mag"); pg.wait_for_timeout(400)
        check("watchlist: sample list of 7", count("table.wl tbody tr") == 7)
        pg.fill("#tin", "KODEX 200, 035720"); pg.click("#addb"); pg.wait_for_timeout(400)
        check("watchlist: add stock and ETF by name", count("table.wl tbody tr") == 9, pg.text_content("#msg") or "")
        pg.reload(); pg.wait_for_timeout(2000)
        check("watchlist: kept after reload", count("table.wl tbody tr") == 9)
        open_("/portfolio.html", 2500)
        check("portfolio: no script errors", not errs, "; ".join(errs[:2]))
        pg.click("#new"); pg.wait_for_timeout(300)
        pg.fill("#tin", "005930"); pg.dispatch_event("#tin", "change"); pg.fill("#qin", "10"); pg.click("#addb"); pg.wait_for_timeout(300)
        pg.fill("#tin", "SK hynix"); pg.fill("#qin", "5"); pg.fill("#pin", "100000"); pg.click("#addb"); pg.wait_for_timeout(300)
        check("portfolio: holdings and total", count("table.wl tbody tr.tot") == 1 and count("table.wl:first-of-type tbody tr") >= 3, pg.text_content("#msg") or "")
        pg.click("#ccy"); pg.wait_for_timeout(300)
        check("portfolio: dollar view", "$" in (pg.text_content(".sumb") or ""))

        # Map, groups, insider
        open_("/map.html", 2500)
        check("map: drawn, no errors", not errs and pg.evaluate("document.getElementById('hm').width > 0"))
        pg.select_option("#tf", "w"); pg.wait_for_timeout(500)
        check("map: timeframe switch", "tf=w" in pg.url)
        open_("/groups.html", 2500)
        check("groups: performance chart bars (default view)", count(".pa .rc") >= 50 and not errs)
        open_("/groups.html?g=sector&v=110&o=name", 2000)
        check("groups: table rows", count("table.gt tbody tr") >= 5 and not errs)
        check("groups: names shown", "-" not in (pg.text_content("table.gt tbody tr td:nth-child(2)") or "-"))
        open_("/groups.html?g=industry&v=140&o=-perf1w", 2000)
        check("groups: industry rows", count("table.gt tbody tr") >= 40 and not errs)
        open_("/groups.html?g=sector&v=310", 2000)
        check("groups: spectrum", count("#view canvas") == 1 and not errs)
        open_("/groups.html?g=sector&v=510", 2000)
        check("groups: map", count("#gmap") == 1 and not errs)
        open_("/exports.html", 2500)
        check("exports: provisional table (total and 10 items)", count("table.gt tbody tr") >= 11 and count("#cv") == 1 and not errs)
        open_("/exports.html?v=ind", 2500)
        check("exports: 15 industries and total", count("table.gt tbody tr") >= 16 and not errs)
        open_("/exports.html?v=firm", 3000)
        if pg.evaluate("!!document.querySelector('#tabs a[data-v=firm]')"):
            check("exports firm: company table and detail chart", count("table.gt tbody tr") >= 30 and count("#cv") == 1 and not errs)
            pg.fill("#fq", "000660"); pg.wait_for_timeout(400)
            check("exports firm: search filters rows", count("table.gt tbody tr") >= 1 and not errs)
        open_("/ko/exports.html?v=ind", 2500)
        check("exports ko: table and language", count("table.gt tbody tr") >= 16 and pg.evaluate("document.documentElement.lang") == "ko" and not errs)
        open_("/insider.html", 2500)
        check("insider: rows", count("#tbl tbody tr") >= 20 and not errs)
        pg.click("#views a:nth-child(2)"); pg.wait_for_timeout(1500)
        check("insider: top week view", count("#tbl tbody tr") >= 1 and "v=top" in pg.url)
        open_("/insider.html?tab=managers", 2000)
        check("insider: managers tab", count("#tbl tbody tr") >= 10 and not errs)
        open_("/insider.html?tab=buybacks", 2000)
        check("insider: buybacks tab", count("#tbl tbody tr") >= 10 and not errs)

        # Stock page
        open_("/stock/005930/", 3000)
        check("stock: no script errors", not errs, "; ".join(errs[:2]))
        filled = pg.evaluate("[...document.querySelectorAll('.snapw td[data-k]')].filter(td => td.textContent.trim() !== '-').length")
        check("stock: snapshot filled", filled >= 50, f"{filled} cells")
        check("stock: snapshot is 6 tables x 14 rows", count(".snapw table") == 6 and count(".snapw tr") == 84)
        drawn = lambda sel: pg.evaluate("(()=>{const c=document.querySelector('" + sel + "'); if(!c||!c.width) return false; const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; for(let i=3;i<d.length;i+=4) if(d[i]) return true; return false;})()")
        check("stock: price chart drawn", drawn("#cv"))
        check("stock: EPS, sales, shares charts", count("#fa canvas") == 3 and drawn("#fa canvas[data-f=rev]"))
        check("stock: statements table", count("#stt tr") >= 5)
        check("stock: sankey drawn", drawn("#skc"))
        # pan and zoom: dragging moves the window, wheel changes it
        before = pg.evaluate("document.getElementById('cleg').textContent")
        box = pg.query_selector("#pane").bounding_box()
        pg.mouse.move(box["x"] + 600, box["y"] + 200); pg.mouse.down(); pg.mouse.move(box["x"] + 900, box["y"] + 200, steps=5); pg.mouse.up()
        pg.mouse.move(box["x"] + 1, box["y"] + 399); pg.wait_for_timeout(200)
        pg.mouse.wheel(0, 400); pg.wait_for_timeout(200)
        check("stock: chart drag and zoom work", not errs)
        for v in ["i", "w", "m", "d"]:
            pg.click(f".ch .tf[data-v={v}]"); pg.wait_for_timeout(500)
            check(f"stock: chart {v}", not errs and drawn("#cv"))
        for sec in ["bs", "cf", "is"]:
            pg.click(f".stc a[data-s={sec}]"); pg.wait_for_timeout(150)
            check(f"stock: statements {sec}", count("#stt tr") >= 3 and not errs)
        for sel in ['.seg[data-g="dm"] button[data-v="p"]', '.seg[data-g="tf"] button[data-v="q"]', '.seg[data-g="fa"] button[data-v="q"]']:
            pg.click(sel); pg.wait_for_timeout(150)
        check("stock: growth and quarterly toggles", not errs)
        check("stock: analyst upside filled", pg.evaluate("!document.getElementById('upside') || document.getElementById('upside').textContent.trim() !== '-'"))

        # Korean pages and redirects
        for path in ["/ko/", "/ko/screener.html", "/ko/map.html", "/ko/groups.html", "/ko/insider.html"]:
            open_(path, 2000)
            check(f"{path}: loads in Korean, no errors", not errs and pg.evaluate("document.documentElement.lang") == "ko")
        open_("/dashboard.html?view=insider", 1500)
        check("old dashboard link redirects", pg.url.endswith("/insider.html"), pg.url)
        b.close()
    print(f"\n{len(fails)} failed" if fails else "\nall passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
