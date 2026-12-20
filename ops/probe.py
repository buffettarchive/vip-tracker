"""ops/probe.py - 외부 자료 형식 점검용 (GitHub Actions에서 실행해 로그로 확인)"""
import os, re, io, zipfile, requests, datetime as dt
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
def show(name, url, n=2500, find="<table", **kw):
    try:
        r = requests.get(url, headers=UA, timeout=25, **kw)
        print(f"\n===== {name} {r.status_code} {r.headers.get('content-type')} len={len(r.content)} url={r.url}")
        enc = r.encoding
        m = re.search(rb'charset=["\']?([\w-]+)', r.content[:3000])
        if m: enc = m.group(1).decode()
        txt = r.content.decode(enc or "utf-8", "replace")
        body = re.sub(r"\s+", " ", txt)
        i = max(0, body.find(find)) if find else 0
        print(body[i:i + n])
        return txt
    except Exception as e:
        print(f"\n===== {name} ERROR {e}")
        return ""
t = show("kirs home", "https://kirs.or.kr/", 3000, find="")
for h in sorted(set(re.findall(r'href="([^"]+)"', t or "")))[:120]: print("  link", h)
show("kirs research", "https://kirs.or.kr/research/research.html", 4000, find="")
show("kirs research2", "https://kirs.or.kr/research/research01.html", 4000, find="")
show("naver m research api", "https://m.stock.naver.com/front-api/research/list?category=company&pageSize=20&page=1", 3000, find="")
show("naver research company list", "https://finance.naver.com/research/company_list.naver", 3000, find="IR")
key = os.environ.get("DART_API_KEY", "")
for ep in ["hyslrSttus", "mrhlSttus", "tesstkAcqsDspsSttus", "exctvSttus", "otrCprInvstmntSttus"]:
    r = requests.get(f"https://opendart.fss.or.kr/api/{ep}.json", params={"crtfc_key": key, "corp_code": "00126380", "bsns_year": "2026", "reprt_code": "11014"}, timeout=20).json()
    print(f"\n===== dart {ep}", r.get("status"), r.get("message"), len(r.get("list") or []))
    for x in (r.get("list") or [])[:6]: print(x)
# 사업보고서 원문 (2025 사업보고서) 섹션 구조
r = requests.get("https://opendart.fss.or.kr/api/list.json", params={"crtfc_key": key, "corp_code": "00126380", "bgn_de": "20260101", "pblntf_detail_ty": "A001", "page_count": 5}, timeout=20).json()
print("\n===== annual list", [(x["report_nm"], x["rcept_no"]) for x in r.get("list") or []])
if r.get("list"):
    z = requests.get("https://opendart.fss.or.kr/api/document.xml", params={"crtfc_key": key, "rcept_no": r["list"][0]["rcept_no"]}, timeout=60).content
    try:
        zf = zipfile.ZipFile(io.BytesIO(z)); print("files", [(n.filename, n.file_size) for n in zf.infolist()])
        x = zf.read(zf.infolist()[0]).decode("utf-8", "replace")
        for m in re.finditer(r"<TITLE[^>]*>(.*?)</TITLE>", x): print("  title", m.group(1)[:80])
        i = x.find("사업의 개요"); print(re.sub(r"<[^>]+>", " ", x[i:i + 3000])[:1500])
    except Exception as e:
        print("zip err", e, z[:300])
