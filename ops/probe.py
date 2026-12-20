"""ops/probe.py - WiseReport ETF 구성종목 자료"""
import json, requests, re
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
for code in ("069500", "360750", "0091L0"):
    t = ""
    for _ in range(4):
        try:
            t = S.get(f"https://navercomp.wisereport.co.kr/v2/ETF/index.aspx?cmp_cd={code}", timeout=40).text; break
        except Exception as e:
            print(code, "retry", e)
    for m in re.finditer(r"var\s+(\w+_data)\s*=\s*", t):
        seg = t[m.end():m.end() + 1500]
        print(code, m.group(1), "::", re.sub(r"\s+", " ", seg)[:1500])
    print(code, "tmpl:", re.findall(r"\$\{[^}]+\}", t)[:40])
