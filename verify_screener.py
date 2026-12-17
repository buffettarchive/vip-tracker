"""스크리너 숫자 검증 (임시): 표본 회사의 DART 원문 값과 Yahoo 종가로 독립 계산해 screener.json과 대조"""
import os, json, random, requests
K = os.environ.get("DART_API_KEY", "")
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
d = json.load(open("docs/screener.json", encoding="utf-8")); F = d["meta"]["fields"]
rows = {r[0]: dict(zip(F, r)) for r in d["rows"]}
corps = json.load(open("screener_cache/corps.json", encoding="utf-8"))
by_stock = {v["stock"]: c for c, v in corps.items()}
random.seed(17)
pick = ["005930", "000660", "204620", "035420"] + random.sample([t for t in rows if rows[t]["mcap"] and rows[t]["pe"]], 6)
def dart(ep, **p):
    p["crtfc_key"] = K
    return S.get(f"https://opendart.fss.or.kr/api/{ep}", params=p, timeout=60).json().get("list", []) or []
def amt(x):
    x = (x or "").replace(",", "")
    return float(x) if x not in ("", "-") else None
def acc(lst, names, fs):
    for r in lst:
        if r["fs_div"] == fs and any(r["account_nm"].replace(" ", "").startswith(n) for n in names):
            return amt(r["thstrm_amount"])
for t in pick:
    r = rows[t]; c = by_stock[t]
    a = dart("fnlttMultiAcnt.json", corp_code=c, bsns_year="2025", reprt_code="11011")
    q = dart("fnlttMultiAcnt.json", corp_code=c, bsns_year="2026", reprt_code="11014")
    fs = "CFS" if any(x["fs_div"] == "CFS" for x in a) else "OFS"
    ni, sales, eqa = acc(a, ["당기순이익"], fs), acc(a, ["매출액", "수익(매출액)", "영업수익"], fs), acc(a, ["자본총계"], fs)
    eqq = acc(q, ["자본총계"], "CFS" if any(x["fs_div"] == "CFS" for x in q) else "OFS")
    sh = None
    for y, rc in (("2026", "11014"), ("2026", "11012"), ("2025", "11011")):
        for x in dart("stockTotqySttus.json", corp_code=c, bsns_year=y, reprt_code=rc):
            if x.get("se") == "보통주" and amt(x.get("istc_totqy")):
                sh = amt(x["istc_totqy"]); break
        if sh: break
    dps = None
    for x in dart("alotMatter.json", corp_code=c, bsns_year="2025", reprt_code="11011"):
        if x["se"].replace(" ", "").startswith("주당현금배당금") and x.get("stock_knd") == "보통주":
            dps = amt(x["thstrm"])
    sym = t + (".KS" if r["x"] == "KOSPI" else ".KQ")
    ch = S.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"range": "5d", "interval": "1d"}, timeout=20).json()["chart"]["result"][0]
    closes = [x for x in ch["indicators"]["quote"][0]["close"] if x]
    px = closes[-1]
    mine = {"price": px, "shs": sh, "mcap": px * sh if sh else None, "pe": px * sh / ni if (sh and ni and ni > 0) else None,
            "pb": px * sh / eqq if (sh and eqq) else None, "ps": px * sh / sales if (sh and sales) else None,
            "roe": ni / eqa * 100 if (ni is not None and eqa) else None, "dy": dps / px * 100 if dps else None}
    out = []
    for k, v in mine.items():
        s = r.get(k)
        ok = (v is None and s is None) or (v is not None and s is not None and abs(v - s) <= max(abs(v) * 0.006, 0.011))
        out.append(f"{k}: site={s} check={round(v, 2) if v is not None else None} {'OK' if ok else 'DIFF'}")
    print("==", t, r["ko"], r["name"], "|", " | ".join(out))
