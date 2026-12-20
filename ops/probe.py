"""ops/probe.py - 스크리너 Not available 필터용 자료 점검"""
import json, requests
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
def show(name, u, n=1800, **kw):
    try:
        r = S.get(u, timeout=20, **kw)
        print(f"\n== {name} {r.status_code} {len(r.text)}")
        print(r.text[:n].replace("\n", " "))
    except Exception as e:
        print("==", name, "ERR", e)
j = S.get("https://m.stock.naver.com/api/stock/005930/integration", timeout=20).json()
print("integration keys", list(j.keys()))
for k in j:
    if k not in ("researches", "industryCompareInfo", "consensusInfo"):
        print("  ", k, json.dumps(j[k], ensure_ascii=False)[:400])
print("  consensusInfo", json.dumps(j.get("consensusInfo"), ensure_ascii=False)[:600])
show("trend", "https://m.stock.naver.com/api/stock/005930/trend?pageSize=3")
show("finance annual", "https://m.stock.naver.com/api/stock/005930/finance/annual", 2500)
show("theme list", "https://m.stock.naver.com/api/stocks/theme?page=1&pageSize=5")
show("theme 1", "https://m.stock.naver.com/api/stocks/theme/1?page=1&pageSize=3", 800)
show("etf list", "https://finance.naver.com/api/sise/etfItemList.nhn?etfType=0&targetColumn=market_sum&sortOrder=desc", 1500)
show("etf analysis", "https://m.stock.naver.com/api/stock/069500/etfAnalysis", 1500)
show("krx otp", "http://data.krx.co.kr/comm/bldAttendant/getJsonData.cmd", 800, params={"bld": "dbms/MDC/STAT/standard/MDCSTAT01901", "mktId": "ALL", "share": "1", "csvxls_isNo": "false"}, headers={"Referer": "http://data.krx.co.kr/contents/MDC/MDI/mdiLoader/index.cmd"})
show("short balance", "https://m.stock.naver.com/api/stock/005930/shortSelling", 800)
show("price max", "https://query1.finance.yahoo.com/v8/finance/chart/005930.KS?range=max&interval=1mo", 300)
