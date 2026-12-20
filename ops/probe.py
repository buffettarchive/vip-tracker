"""ops/probe.py - ETF 스크리너용 자료 점검"""
import json, requests
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
def show(name, u, n=3000, **kw):
    try:
        r = S.get(u, timeout=20, **kw)
        print(f"\n== {name} {r.status_code} {len(r.text)}")
        print(r.text[:n].replace("\n", " "))
    except Exception as e:
        print("==", name, "ERR", e)
r = S.get("https://finance.naver.com/api/sise/etfItemList.nhn?etfType=0&targetColumn=market_sum&sortOrder=desc", timeout=20)
j = r.json()["result"]
L = j["etfItemList"]
print("etf count", len(L), "keys", list(j.keys()))
print(json.dumps(L[:2], ensure_ascii=False))
import collections
print(collections.Counter(x["etfTabCode"] for x in L))
for code in ("069500", "122630", "305720"):
    show("etfAnalysis " + code, f"https://m.stock.naver.com/api/stock/{code}/etfAnalysis", 4000)
show("integration etf", "https://m.stock.naver.com/api/stock/069500/integration", 4000)
show("basic etf", "https://m.stock.naver.com/api/stock/069500/basic", 2000)
for p in ("etfComponent", "etfComponents", "etf/component", "etfConstituent", "etfPortfolio"):
    show(p, f"https://m.stock.naver.com/api/stock/069500/{p}", 1500)
show("etf front", "https://m.stock.naver.com/front-api/etf/component?itemCode=069500", 1500)
show("etf front2", "https://m.stock.naver.com/front-api/stock/etf/069500/component", 1500)
show("yahoo etf", "https://query1.finance.yahoo.com/v8/finance/chart/069500.KS?range=5d&interval=1d", 400)
