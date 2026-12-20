"""ops/probe.py - 외부 자료 형식 점검용"""
import re, json, requests
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
def show(name, url, n=3000):
    try:
        r = requests.get(url, headers=UA, timeout=15)
        print(f"\n===== {name} {r.status_code} {r.headers.get('content-type')} len={len(r.content)}")
        print(re.sub(r"\s+", " ", r.text)[:n])
    except Exception as e:
        print(f"\n===== {name} ERROR {e}")
for code in ("005930", "263750"):
    show(f"annual {code}", f"https://m.stock.naver.com/api/stock/{code}/finance/annual", 6000)
    show(f"quarter {code}", f"https://m.stock.naver.com/api/stock/{code}/finance/quarter", 1500)
show("integration", "https://m.stock.naver.com/api/stock/263750/integration", 2500)
show("basic", "https://m.stock.naver.com/api/stock/263750/basic", 1500)
show("news latest", "https://m.stock.naver.com/api/news/stock/263750?pageSize=1&page=1", 800)
