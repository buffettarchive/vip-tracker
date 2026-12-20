"""ops/probe.py - 시간외(넥스트레이드 애프터마켓) 시세 필드"""
import json, requests
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
for code in ("005930", "035420"):
    j = S.get(f"https://m.stock.naver.com/api/stock/{code}/basic", timeout=20).json()
    print(code, json.dumps({k: v for k, v in j.items() if k not in ("imageCharts", "stockItemTotalInfos")}, ensure_ascii=False)[:2500])
    j = S.get(f"https://m.stock.naver.com/api/stock/{code}/integration", timeout=20).json()
    print(code, "integration keys", list(j.keys()))
    for k in j:
        if "over" in k.lower() or "nxt" in k.lower() or "after" in k.lower():
            print("  ", k, json.dumps(j[k], ensure_ascii=False)[:800])
