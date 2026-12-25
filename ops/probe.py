"""점검: Yahoo 봉 이상으로 걸린 종목의 깨진 봉과 네이버 일봉 응답"""
import datetime as dt, requests
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
KST = dt.timezone(dt.timedelta(hours=9))
for sym in ["011810.KS", "001470.KS", "066790.KQ", "000120.KS", "207940.KS", "412540.KS"]:
    try:
        j = S.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"range": "1y", "interval": "1d"}, timeout=20).json()["chart"]["result"][0]
        q = j["indicators"]["quote"][0]
        rows = list(zip(j["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"]))[-60:]
        for t, o, h, l, c, v in rows:
            if c is not None and (abs(c - round(c)) > 0.01 or (h and l and not (l * 0.999 <= c <= h * 1.001))):
                print(sym, dt.datetime.fromtimestamp(t, KST).date(), o, h, l, c, v)
    except Exception as e:
        print(sym, "yahoo err", e)
    code = sym[:6]
    end = dt.datetime.now(KST)
    r = S.get(f"https://api.stock.naver.com/chart/domestic/item/{code}/day",
              params={"startDateTime": (end - dt.timedelta(days=372)).strftime("%Y%m%d") + "0000", "endDateTime": end.strftime("%Y%m%d") + "2359"}, timeout=20)
    print(sym, "naver", r.status_code, len(r.text), r.text[:160])
