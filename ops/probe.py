"""ops/probe.py - 주식의 총수(stockTotqySttus) 구분명 확인: 시가총액이 비는 종목"""
import os, requests
K = os.environ["DART_API_KEY"]
for c in ['00105271', '00117212', '00111722', '00102432']:
    for y, rc in (("2026", "11014"), ("2025", "11011")):
        j = requests.get("https://opendart.fss.or.kr/api/stockTotqySttus.json", params={"crtfc_key": K, "corp_code": c, "bsns_year": y, "reprt_code": rc}, timeout=30).json()
        print(c, y, rc, j.get("status"), [(r.get("se"), r.get("istc_totqy")) for r in j.get("list") or []])
