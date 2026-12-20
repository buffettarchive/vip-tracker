"""ops/probe.py - 경제지표 일정 자료 점검 2"""
import json, requests, re, datetime as dt
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
now = dt.datetime.utcnow()
f, t = (now - dt.timedelta(days=3)).strftime("%Y-%m-%dT00:00:00.000Z"), (now + dt.timedelta(days=10)).strftime("%Y-%m-%dT00:00:00.000Z")
try:
    r = S.get("https://economic-calendar.tradingview.com/events", params={"from": f, "to": t, "countries": "KR"}, headers={"Origin": "https://www.tradingview.com", "Referer": "https://www.tradingview.com/"}, timeout=20)
    print("TV", r.status_code, len(r.text)); print(r.text[:3000])
except Exception as e:
    print("TV ERR", e)
r = S.get("https://tradingeconomics.com/south-korea/calendar", timeout=20)
t = r.text
for k in ("Actual", "Consensus", "Exports", "Inflation", "Balance of Trade"):
    i = t.find(k); print(k, i, re.sub(r"\s+", " ", t[max(0, i - 300):i + 500]) if i >= 0 else "")
