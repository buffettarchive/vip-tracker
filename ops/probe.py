"""ops/probe.py - ETF 구성종목 자료 점검"""
import json, requests, re
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
def show(name, u, n=1500, **kw):
    try:
        r = S.get(u, timeout=20, **kw); t = r.text
        print(f"\n== {name} {r.status_code} {len(t)}"); print(re.sub(r"\s+", " ", t[:n])); return t
    except Exception as e:
        print("==", name, "ERR", e); return ""
t = show("wise etf", "https://navercomp.wisereport.co.kr/v2/ETF/index.aspx?cmp_cd=069500", 300)
for k in ("구성종목", "CU", "Top", "비중", ".aspx", "ajax", "url:"):
    for m in list(re.finditer(re.escape(k), t))[:4]:
        print(k, "::", re.sub(r"\s+", " ", t[max(0, m.start() - 200):m.start() + 300]))
for p in ("etfComponentList", "component", "etfHoldings", "holdings", "etfTopHoldings", "etfConstituents"):
    show(p, f"https://m.stock.naver.com/api/stock/069500/{p}", 300)
