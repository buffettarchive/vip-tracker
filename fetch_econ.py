"""fetch_econ.py - 경제지표 발표 일정 (홈 화면 경제지표 표, Calendar 페이지)

TradingView 경제 캘린더(공개 JSON)에서 한국(KR)과 미국(US) 지표를 지난 7일부터 앞으로 21일까지 가져옵니다.
출력: docs/econ.json  rows = [발표 시각(UTC epoch), 국가, 지표, 대상 기간, 실제, 예상, 이전, 단위, 중요도(-1 낮음, 0 보통, 1 높음), 단위 배수(K, M, B)]
"""
import datetime as dt
import json
import sys

import requests

U = "https://economic-calendar.tradingview.com/events"
now = dt.datetime.now(dt.timezone.utc)
p = {"from": (now - dt.timedelta(days=7)).strftime("%Y-%m-%dT00:00:00.000Z"), "to": (now + dt.timedelta(days=21)).strftime("%Y-%m-%dT00:00:00.000Z"), "countries": "KR,US"}
try:
    r = requests.get(U, params=p, timeout=30, headers={"User-Agent": "Mozilla/5.0", "Origin": "https://www.tradingview.com", "Referer": "https://www.tradingview.com/"})
    res = r.json().get("result") or []
except Exception as e:
    print("경제지표 일정 실패", e)
    sys.exit(0)
if not res:
    print("경제지표 일정 0건, 기존 파일 유지")
    sys.exit(0)
rows = []
for x in res:
    try:
        t = int(dt.datetime.fromisoformat(x["date"].replace("Z", "+00:00")).timestamp())
    except Exception:
        continue
    rows.append([t, x.get("country"), x.get("title"), x.get("referencePeriod") or x.get("period"), x.get("actual"), x.get("forecast"), x.get("previous"), x.get("unit") or "", x.get("importance", 0), x.get("scale") or ""])
rows.sort(key=lambda r: (r[0], -r[8]))
json.dump({"updated": now.isoformat(timespec="minutes"), "rows": rows}, open("docs/econ.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"경제지표 일정 {len(rows)}건 (KR {sum(r[1] == 'KR' for r in rows)}, US {sum(r[1] == 'US' for r in rows)})")
