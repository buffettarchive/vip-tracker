"""점검: 094800 네이버 현재가 기준가와 일봉"""
import datetime as dt, json, requests
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
for c in ["094800", "005930"]:
    b = S.get(f"https://m.stock.naver.com/api/stock/{c}/basic", timeout=20).json()
    print(c, {k: b.get(k) for k in ("closePrice", "compareToPreviousClosePrice", "fluctuationsRatio", "localTradedAt", "marketStatus", "tradeStopType")})
    d = S.get(f"https://api.stock.naver.com/chart/domestic/item/{c}/day", params={"startDateTime": "202612150000", "endDateTime": "202612252359"}, timeout=20).json()
    print(c, [(x["localDate"], x["closePrice"], x["openPrice"], x["accumulatedTradingVolume"]) for x in d])
    t = S.get(f"https://m.stock.naver.com/api/stock/{c}/price", params={"pageSize": 6, "page": 1}, timeout=20)
    print(c, "price", t.text[:700])
