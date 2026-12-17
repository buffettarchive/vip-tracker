import os, json, requests
K = os.environ.get("DART_API_KEY", "")
corps = json.load(open("screener_cache/corps.json", encoding="utf-8"))
by = {v["stock"]: c for c, v in corps.items()}
for t in ("241560", "036630", "950130", "000300"):
    c = by.get(t)
    j = requests.get("https://opendart.fss.or.kr/api/fnlttMultiAcnt.json", params={"crtfc_key": K, "corp_code": c, "bsns_year": "2025", "reprt_code": "11011"}, timeout=60).json()
    lst = j.get("list") or []
    print("==", t, c, j.get("status"), "keys", sorted(lst[0].keys()) if lst else None)
    for x in lst[:12]:
        if x["account_nm"] in ("자본총계", "매출액", "당기순이익", "당기순이익(손실)"):
            print("  ", x["fs_div"], x["account_nm"], x["thstrm_amount"], x.get("currency"))
    for y, rc in (("2026", "11014"), ("2026", "11012"), ("2025", "11011")):
        s = requests.get("https://opendart.fss.or.kr/api/stockTotqySttus.json", params={"crtfc_key": K, "corp_code": c, "bsns_year": y, "reprt_code": rc}, timeout=60).json().get("list") or []
        print("  shares", y, rc, [(x["se"], x["isu_stock_totqy"], x["istc_totqy"], x["tesstk_co"]) for x in s])
