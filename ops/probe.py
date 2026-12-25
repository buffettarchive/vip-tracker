"""점검: 네이버 통합 정보에 상장주식수가 있는지"""
import json, requests
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
j = S.get("https://m.stock.naver.com/api/stock/094800/integration", timeout=20).json()
print("TOTAL", [(x.get("code"), x.get("key"), x.get("value")) for x in j.get("totalInfos", [])])
s = json.dumps(j, ensure_ascii=False)
import re
for k in re.findall(r'"([A-Za-z]*(?:[Ss]hare|[Ss]tock[Cc]n|listed)[A-Za-z]*)"\s*:\s*("?[^,]{0,30})', s)[:20]:
    print("KEY", k)
