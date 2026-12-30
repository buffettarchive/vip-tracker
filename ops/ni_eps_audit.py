"""ni_eps_audit.py - screener.json 순이익(ni)과 EPS 부호가 다른 종목 분류

ni: 직전 사업연도 당기순이익(지배+비지배, 연결 우선), eps: 최근 4분기 기본주당이익 합(TTM, 지배주주 귀속).
분류: period(사업연도와 최근 4분기 기간 차이), owner(비지배지분 손익 때문에 전체와 지배 순이익 부호가 다름),
naver(분기 공시 누락으로 네이버 EPS로 대체), error(같은 기간, 같은 귀속인데 부호가 다름), nodata
"""
import json
import sys
from collections import Counter

sys.path.insert(0, ".")
import stmtlib

stmtlib.stmt_load()
sc = json.load(open("docs/screener.json", encoding="utf-8"))
F = sc["meta"]["fields"]
rows = [dict(zip(F, r)) for r in sc["rows"]]
c_of = {v["stock"]: c for c, v in json.load(open("screener_cache/corps.json", encoding="utf-8")).items()}
sg = lambda v: None if v is None else (v > 0) - (v < 0)
out, cls = [], Counter()
for r in rows:
    if not (r.get("ni") and r.get("eps")) or sg(r["ni"]) == sg(r["eps"]):
        continue
    c = c_of.get(r["t"])
    sd = stmtlib.stmt_data(c, None, None) if c else None
    y0 = ((sd or {}).get("y") or [{}])[0].get("v") or {}
    tt = ((sd or {}).get("ttm") or {}).get("v") or {}
    rec = {"t": r["t"], "name": r["name"], "fs": r.get("fs"), "ni_fy": r["ni"], "eps_shown": r["eps"],
           "fy_ni": y0.get("ni"), "fy_own": y0.get("ni_own"), "fy_eps": y0.get("eps"),
           "ttm_ni": tt.get("ni"), "ttm_own": tt.get("ni_own"), "ttm_eps": tt.get("eps"),
           "fy_p": ((sd or {}).get("y") or [{}])[0].get("p"), "ttm_p": ((sd or {}).get("ttm") or {}).get("p")}
    if not sd or rec["ttm_eps"] is None:
        k = "nodata" if rec["fy_eps"] is None else ("period_fy_only" if sg(rec["fy_eps"]) == sg(rec["fy_own"] or rec["fy_ni"]) else "error")
    elif abs((rec["ttm_eps"] or 0) - r["eps"]) > max(1, abs(r["eps"]) * 0.01):
        k = "naver"
    elif rec["fy_own"] is not None and sg(rec["fy_own"]) != sg(r["ni"]) and sg(rec["fy_eps"]) == sg(rec["fy_own"]):
        k = "owner"
    elif sg(rec["fy_eps"]) == sg(r["ni"]) and sg(rec["ttm_eps"]) == sg(rec["ttm_own"] if rec["ttm_own"] is not None else rec["ttm_ni"]):
        k = "period"
    else:
        k = "error"
    rec["class"] = k
    cls[k] += 1
    out.append(rec)
json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else "/dev/stdout", "w"), ensure_ascii=False, indent=1)
print(len(out), dict(cls), file=sys.stderr)
