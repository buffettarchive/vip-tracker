"""ops/probe.py - 외부 자료 형식 점검용"""
import re, json, requests
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
r = requests.get("https://m.stock.naver.com/front-api/research/list?category=company&pageSize=100&page=1", headers=UA, timeout=20).json()
rows = r.get("result") or []
print("list rows", len(rows), "dates", rows[0]["writeDate"] if rows else None, rows[-1]["writeDate"] if rows else None)
print("brokers", sorted({x["brokerName"] for x in rows}))
for rid in [rows[0]["researchId"], rows[5]["researchId"]] if rows else []:
    t = requests.get(f"https://m.stock.naver.com/research/company/{rid}", headers=UA, timeout=20).text
    i = t.find("목표")
    print("\n===== detail", rid, len(t))
    for m in re.finditer(r"(목표[^<]{0,40})|(투자의견[^<]{0,40})|(targetPrice[^,]{0,40})|(opinion[^,]{0,60})|(goalPrice[^,]{0,40})", t):
        print("  ", m.group(0)[:120])
    j = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    if j:
        d = j.group(1)
        for k in ("targetPrice", "goalPrice", "opinion", "recommend", "pdf", "itemCode"):
            for m in re.finditer(r'"[a-zA-Z]*' + k + r'[a-zA-Z]*"\s*:\s*("?[^,"}]{0,60}"?)', d, re.I):
                print("   NEXT", m.group(0)[:150])
    else:
        print("  no NEXT_DATA; sample:", re.sub(r"\s+", " ", t[t.find("<body"):t.find("<body") + 1500]))
# 페이지 깊이: 오래된 날짜까지 내려가는지
for p in (50, 150, 300):
    rr = requests.get(f"https://m.stock.naver.com/front-api/research/list?category=company&pageSize=100&page={p}", headers=UA, timeout=20).json().get("result") or []
    print("page", p, len(rr), rr[0]["writeDate"] if rr else None)
