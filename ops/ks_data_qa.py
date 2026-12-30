"""ks_data_qa.py - docs/screener.json 정합성 점검 (스크리너 빌드 뒤 실행)

CRIT: 상장일(ipo) 빈 종목, P/E와 현재가/EPS 불일치, EPS가 0 이하인데 P/E가 있는 종목
WARN: EPS(최근 4분기 합)와 같은 4개 분기 지배주주 순이익의 부호가 다른 종목 (build_screener가 네이버 EPS로 바꾸거나 비움, 남으면 경고)
INFO: 사업연도 순이익(ni)과 EPS(최근 4분기) 부호 차이 = 기간 차이 (오류 아님, 화면 라벨은 Net Inc FY, EPS (ttm))
종료 코드: CRIT가 있으면 1
"""
import json
import sys

sys.path.insert(0, ".")
import stmtlib

sc = json.load(open("docs/screener.json", encoding="utf-8"))
F = sc["meta"]["fields"]
rows = [dict(zip(F, r)) for r in sc["rows"]]
crit, warn = [], []
sg = lambda v: None if v is None else (v > 0) - (v < 0)
for r in rows:
    if not r.get("ipo"):
        crit.append(f"ipo 없음 {r['t']} {r['name']}")
    pe, eps, price = r.get("pe"), r.get("eps"), r.get("price")
    if pe is not None and (eps is None or eps <= 0):
        crit.append(f"EPS {eps}인데 P/E {pe} {r['t']} {r['name']}")
    elif pe is not None and price and eps and abs(pe - price / eps) > max(0.02, pe * 0.01):
        crit.append(f"P/E {pe}와 현재가/EPS {price / eps:.2f} 불일치 {r['t']} {r['name']}")
stmtlib.stmt_load()
c_of = {v["stock"]: c for c, v in json.load(open("screener_cache/corps.json", encoding="utf-8")).items()}
period = 0
for r in rows:
    if not r.get("eps"):
        continue
    c = c_of.get(r["t"])
    sd = stmtlib.stmt_data(c, None, None) if c else None
    tt = ((sd or {}).get("ttm") or {}).get("v") or {}
    nio = tt.get("ni_own") if tt.get("ni_own") is not None else tt.get("ni")
    if nio and sg(nio) != sg(r["eps"]):
        warn.append(f"EPS {r['eps']:,.0f}와 최근 4분기 순이익 {nio / 1e8:,.0f}억 부호 다름 {r['t']} {r['name']}")
    elif r.get("ni") and sg(r["ni"]) != sg(r["eps"]):
        period += 1
for x in crit[:30]:
    print("CRIT", x)
for x in warn[:30]:
    print("WARN", x)
print(f"[ks_data_qa] {len(rows)}종목, CRIT {len(crit)}, WARN {len(warn)}, 사업연도 순이익과 4분기 EPS 기간 차이 {period}")
sys.exit(1 if crit else 0)
