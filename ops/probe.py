"""ops/probe.py - 외부 자료 형식 점검용 (GitHub Actions에서 실행해 로그로 확인)"""
import os, re, requests, datetime as dt
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
def show(name, url, n=2500, **kw):
    try:
        r = requests.get(url, headers=UA, timeout=20, **kw)
        print(f"\n===== {name} {r.status_code} {r.headers.get('content-type')} len={len(r.content)}")
        enc = r.encoding
        m = re.search(rb'charset=["\']?([\w-]+)', r.content[:3000])
        if m: enc = m.group(1).decode()
        txt = r.content.decode(enc or "utf-8", "replace")
        body = re.sub(r"\s+", " ", txt)
        i = max(0, body.find("<table"))
        print(body[i:i + n])
    except Exception as e:
        print(f"\n===== {name} ERROR {e}")
today = dt.date.today()
show("hankyung list", f"https://consensus.hankyung.com/analysis/list?sdate={today - dt.timedelta(days=7)}&edate={today}&report_type=CO&pagenum=20&now_page=1", 6000)
show("hankyung 005930", "https://consensus.hankyung.com/analysis/list?search_text=005930&report_type=CO", 4000)
show("naver research list", "https://finance.naver.com/research/company_list.naver?searchType=itemCode&itemCode=005930", 4000)
show("naver logo", "https://ssl.pstatic.net/imgstock/fn/real/logo/stock/Stock005930.svg", 300)
key = os.environ.get("DART_API_KEY", "")
r = requests.get("https://opendart.fss.or.kr/api/list.json", params={"crtfc_key": key, "bgn_de": (today - dt.timedelta(days=3)).strftime("%Y%m%d"), "end_de": today.strftime("%Y%m%d"), "page_count": 100, "corp_cls": "Y"}, timeout=20).json()
print("\n===== dart list", r.get("status"), r.get("total_count"), r.get("total_page"))
for x in (r.get("list") or [])[:15]: print(x)
