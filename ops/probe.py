"""ops/probe.py - 상장일이 2026년 12월로 나오는 종목의 최근 공시 제목 (신규, 이전 상장 확인)"""
import os, requests
K = os.environ["DART_API_KEY"]
for t, c in {'273940': '01135039', '0012G0': '01706509', '480200': '01860700', '0159M0': '00566418'}.items():
    j = requests.get("https://opendart.fss.or.kr/api/list.json", params={"crtfc_key": K, "corp_code": c, "bgn_de": "20250101", "page_count": 100}, timeout=30).json()
    names = [(x["rcept_dt"], x["report_nm"].strip()) for x in j.get("list") or []]
    hit = [n for n in names if any(k in n[1] for k in ("상장", "증권신고서", "투자설명서", "합병"))]
    print(t, c, j.get("status"), len(names), hit[:8], names[-3:])
