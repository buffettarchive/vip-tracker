"""스크리너 DART 응답 확인용 (임시)"""
import os, json, requests
K = os.environ.get("DART_API_KEY", "")
def call(ep, **p):
    p["crtfc_key"] = K
    r = requests.get(f"https://opendart.fss.or.kr/api/{ep}", params=p, timeout=30)
    try:
        j = r.json()
    except Exception:
        print(ep, "non-json", r.status_code, r.text[:200]); return
    print("=====", ep, {k: v for k, v in p.items() if k != "crtfc_key"}, "status", j.get("status"), j.get("message"))
    lst = j.get("list")
    if isinstance(lst, list):
        print("rows", len(lst))
        for x in lst[:14]:
            print(json.dumps(x, ensure_ascii=False)[:400])
    else:
        print(json.dumps(j, ensure_ascii=False)[:600])
call("company.json", corp_code="00244783")
call("fnlttMultiAcnt.json", corp_code="00126380,00164779", bsns_year="2025", reprt_code="11011")
call("fnlttMultiAcnt.json", corp_code="00126380", bsns_year="2026", reprt_code="11014")
call("alotMatter.json", corp_code="00126380", bsns_year="2025", reprt_code="11011")
call("stockTotqySttus.json", corp_code="00126380", bsns_year="2026", reprt_code="11014")
call("hyslrSttus.json", corp_code="00126380", bsns_year="2026", reprt_code="11014")
