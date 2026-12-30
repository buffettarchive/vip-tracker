"""점검: 네이버 증권 API의 상장주식수, 시가총액 필드 (대형주 시가총액 대조)"""
import json, re, requests
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
for t in ("005930", "000660", "207940"):
    for ep in ("integration", "basic"):
        try:
            j = S.get(f"https://m.stock.naver.com/api/stock/{t}/{ep}", timeout=20).json()
        except Exception as e:
            print(t, ep, "ERR", e); continue
        if ep == "integration":
            print(t, ep, "TOTAL", [(x.get("code"), x.get("key"), x.get("value")) for x in j.get("totalInfos", [])])
        s = json.dumps(j, ensure_ascii=False)
        print(t, ep, "KEYS", sorted(set(re.findall(r'"([A-Za-z]+)"\s*:', s)))[:200])
        for k in re.findall(r'"([A-Za-z]*(?:[Ss]hare|[Ss]tock[Cc]|[Ll]isted|[Cc]ount|[Mm]arketValue|closePrice)[A-Za-z]*)"\s*:\s*("?[^,]{0,40})', s)[:30]:
            print(t, ep, "KV", k)
