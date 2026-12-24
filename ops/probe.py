"""ops/probe.py - 네이버 integration의 시가총액, 상장주식수 항목 확인"""
import requests, json
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"})
for t in ("229640", "0131D0", "088980"):
    j = S.get(f"https://m.stock.naver.com/api/stock/{t}/integration", timeout=20).json()
    print(t, [(x.get("code"), x.get("key"), x.get("value")) for x in j.get("totalInfos") or []])
    b = S.get(f"https://m.stock.naver.com/api/stock/{t}/basic", timeout=20).json()
    print(t, "basic", {k: b.get(k) for k in ("closePrice", "marketValue", "listedStockCount", "stockExchangeType") if k in b}, [k for k in b][:40])
