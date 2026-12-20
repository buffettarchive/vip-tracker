"""ops/probe.py - 네이버 업종 분류 경로 점검"""
import re, requests
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
for u in ["https://m.stock.naver.com/api/stock/005930/integration",
          "https://m.stock.naver.com/api/stock/005930/basic",
          "https://m.stock.naver.com/api/stocks/industry/278?page=1&pageSize=5",
          "https://m.stock.naver.com/api/stocks/industry?page=1&pageSize=5",
          "https://m.stock.naver.com/front-api/industry/list",
          "https://m.stock.naver.com/api/industry/list"]:
    try:
        r = S.get(u, timeout=15)
        t = r.text
        print("\n==", u, r.status_code, len(t))
        for k in ("industry", "Industry", "upjong", "업종"):
            for m in list(re.finditer(k, t))[:4]:
                print("   ..", t[max(0, m.start() - 120):m.start() + 200].replace("\n", " "))
        print("   head", t[:600].replace("\n", " "))
    except Exception as e:
        print("==", u, "ERR", e)
r = S.get("https://finance.naver.com/sise/sise_group.naver?type=upjong", timeout=15)
r.encoding = "utf-8"
t = r.text
print("\n== desktop", r.status_code, len(t))
for m in list(re.finditer("반도체", t))[:3]:
    print("   ..", t[max(0, m.start() - 300):m.start() + 300].replace("\n", " "))
for m in re.finditer(r'"(/[^"]*(?:api|upjong|industry)[^"]*)"', t):
    print("   path", m.group(1)[:150])
