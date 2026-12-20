"""ops/probe.py - 외부 자료 형식 점검용"""
import re, json, requests
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
def show(name, url, n=1500):
    try:
        r = requests.get(url, headers=UA, timeout=15)
        print(f"\n===== {name} {r.status_code} {r.headers.get('content-type')} len={len(r.content)} url={r.url}")
        print(re.sub(r"\s+", " ", r.text)[:n])
        return r
    except Exception as e:
        print(f"\n===== {name} ERROR {e}")
B = "https://m.stock.naver.com/front-api/research"
show("list brokerCode", f"{B}/list?category=company&pageSize=5&page=1&brokerCode=74")
show("list broker", f"{B}/list?category=company&pageSize=5&page=1&broker=74")
show("list keyword", f"{B}/list?category=company&pageSize=5&page=1&keyword=%ED%95%9C%EA%B5%ADIR%ED%98%91%EC%9D%98%ED%9A%8C")
show("brokers", f"{B}/brokers")
show("broker list", f"{B}/broker/list")
for u in [f"{B}/detail?researchId=98855", f"{B}/company/98855", f"{B}/98855", f"{B}/detail?category=company&researchId=98855", "https://m.stock.naver.com/research/company/98855"]:
    r = show("detail " + u, u, 1200)
    if r is not None:
        print("  pdf links:", set(re.findall(r'https?://[^"\'\s]+\.pdf', r.text))[:5] if False else list(set(re.findall(r'https?://[^"\'\s\\]+\.pdf', r.text)))[:5])
r = show("stock.naver research page", "https://stock.naver.com/research/company", 300)
if r is not None:
    for m in sorted(set(re.findall(r'"(/[a-z\-/]*api[^"]{0,120})"', r.text)))[:60]: print("  api", m)
    for m in sorted(set(re.findall(r'(https://[a-z\.]*naver\.com/[^"\']*research[^"\']{0,100})', r.text)))[:40]: print("  url", m)
    print("  broker names:", sorted(set(re.findall(r'brokerName\\?":\\?"([^"\\]+)', r.text)))[:50])
    print("  broker codes:", sorted(set(re.findall(r'brokerCode\\?":\\?"?(\w+)', r.text)))[:80])
