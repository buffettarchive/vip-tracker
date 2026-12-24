"""ops/probe.py - 상장일 출처 후보 점검 (Yahoo 전체 기간 자료가 없는 신규 상장 종목)"""
import requests, json
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"})
for t in ("476040", "273940", "005930"):
    for name, url in (("integration", f"https://m.stock.naver.com/api/stock/{t}/integration"), ("basic", f"https://m.stock.naver.com/api/stock/{t}/basic"),
                      ("yahoo max", f"https://query1.finance.yahoo.com/v8/finance/chart/{t}.KQ?range=max&interval=1mo")):
        try:
            r = S.get(url, timeout=20); x = r.text
            i = max(x.find("상장"), 0)
            print(f"== {t} {name}: {r.status_code} ...{x[max(0, i - 200):i + 300]}")
        except Exception as e:
            print(f"== {t} {name}: error {e}")
