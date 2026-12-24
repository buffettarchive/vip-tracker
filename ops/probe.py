"""ops/probe.py - 네이버 일별 시세 (Yahoo 시세가 멈춘 신규 상장 종목 대체용)"""
import requests
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"})
for t in ("476040", "0130H0"):
    for url, p in (("https://m.stock.naver.com/api/stock/%s/price" % t, {"pageSize": 5, "page": 1}),
                   ("https://api.stock.naver.com/chart/domestic/item/%s/day" % t, {"startDateTime": "202612010000", "endDateTime": "202612242359"})):
        r = S.get(url, params=p, timeout=20)
        print(t, url.split("/")[-1], r.status_code, r.text[:700].replace("\n", " "))
