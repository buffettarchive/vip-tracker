"""ops/probe.py - 경제지표 일정 자료 점검"""
import json, requests, re
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
def show(name, u, n=1500, method="get", **kw):
    try:
        r = getattr(S, method)(u, timeout=20, **kw)
        t = r.text
        print(f"\n== {name} {r.status_code} {len(t)}")
        i = max(0, t.find(kw.pop("mark", "")) if False else 0)
        print(t[:n].replace("\n", " "))
        return t
    except Exception as e:
        print("==", name, "ERR", e)
t = show("tradingeconomics kr", "https://tradingeconomics.com/south-korea/calendar", 300)
if t:
    i = t.find("<table"); print("TABLE AT", i); print(re.sub(r"\s+", " ", t[i:i+6000]))
for u in ("https://m.stock.naver.com/front-api/calendar/economic?nationType=KOR",
          "https://m.stock.naver.com/api/calendar/economic",
          "https://m.stock.naver.com/front-api/economic/calendar",
          "https://finance.naver.com/marketindex/economicCalendar.naver"):
    show(u, u, 600)
show("investing", "https://www.investing.com/economic-calendar/Service/getCalendarFilteredData", 600, method="post",
     data={"country[]": "11", "timeZone": "88", "timeFilter": "timeRemain", "currentTab": "thisWeek", "limit_from": "0"},
     headers={"X-Requested-With": "XMLHttpRequest", "Referer": "https://www.investing.com/economic-calendar/"})
