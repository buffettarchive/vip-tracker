"""ops/probe.py - 스크리너에서 빠지는 신규 상장 종목의 Yahoo 일봉 확인"""
import requests, datetime as dt
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0"})
for s in ("0159M0.KQ", "435570.KQ", "459510.KQ", "476040.KQ", "489460.KQ", "0130H0.KQ"):
    r = S.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}", params={"range": "1y", "interval": "1d", "includePrePost": "false"}, timeout=20)
    try:
        j = r.json()["chart"]["result"][0]; q = j["indicators"]["quote"][0]
        rows = [(dt.datetime.utcfromtimestamp(t + 32400).date().isoformat(), c, v) for t, c, v in zip(j["timestamp"], q["close"], q["volume"])]
        print(s, r.status_code, len(rows), rows[-12:])
    except Exception as e:
        print(s, r.status_code, "error", e, r.text[:200])
