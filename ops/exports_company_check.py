"""ops/exports_company_check.py - 기업별 수출 추정 데이터 계약 검증. CRIT가 하나라도 있으면 exit 1 (커밋하지 않음)

docs/exports_company.json, exports_company_map.json, exports_cache/sigungu_hs6.json, exports_cache/hs6_names.json, docs/exports_monthly.json, docs/screener.json
"""
import json
import math
import os
import re
import sys

sys.path.insert(0, ".")
CRIT, WARN = [], []
HANGUL = re.compile(r"[가-힣]")
BANNED = re.compile("[\u2014\u2013\u00b7\u201c\u201d\"]")
CONFIRM = re.compile(r"확정 수출|실측|confirmed export|actual export", re.I)


def crit(m):
    CRIT.append(m)


def warn(m):
    WARN.append(m)


def ym_add(ym, n):
    y, m = divmod(ym // 100 * 12 + ym % 100 - 1 + n, 12)
    return y * 100 + m + 1


P = "docs/exports_company.json"
if not os.path.exists(P):
    print("[exports_company_check] 파일 없음 (첫 수집 전)")
    sys.exit(0)
if os.path.getsize(P) > 2 * 1024 * 1024:
    crit("exports_company.json 2MB 초과")
D = json.load(open(P, encoding="utf-8"))
MAP = json.load(open("exports_company_map.json", encoding="utf-8"))
CACHE = json.load(open("exports_cache/sigungu_hs6.json"))
H = json.load(open("exports_cache/hs6_names.json", encoding="utf-8"))
MON = json.load(open("docs/exports_monthly.json", encoding="utf-8"))["meta"]
SC = json.load(open("docs/screener.json", encoding="utf-8"))
CODES = {r[0] for r in SC["rows"]}
SGG = json.load(open("exports_company_sgg.json", encoding="utf-8"))
SGGN = {(cd, n) for cd, v in SGG["sgg"].items() for n in v["names"]}

import fetch_exports_company as FX  # 같은 규칙으로 셀을 다시 계산

m = D["meta"]
# 1. 스키마
for k in ("updated", "unit", "sources", "fields", "start", "asof"):
    if not m.get(k):
        crit(f"meta.{k} 없음")
if m.get("unit") != "usd":
    crit("unit이 usd가 아님")
if not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}\+09:00$", m.get("updated", "")):
    crit("updated KST 형식 아님")
for r in D["rows"]:
    if len(r) != 4 or not (isinstance(r[0], str) and re.fullmatch(r"[0-9A-Z]{6}", r[0]) and all(isinstance(x, int) and not isinstance(x, bool) for x in r[1:])):
        crit(f"행 형식 {r}")
        break
# 2. 단위: 천 달러 x 1000
for r in D["rows"]:
    if r[2] % 1000 or r[2] < 0:
        crit(f"usd가 천 달러의 정수배가 아님 {r}")
        break
# 3. 월 연속성, asof
asof, start = m["asof"], m["start"]
if asof > MON["asof"]:
    crit(f"asof {asof}가 업종 월별 확정월 {MON['asof']}보다 늦음")
if ym_add(start, 23) != asof:
    crit("24개월 창이 아님")
mlist = FX.months(start, asof)
byc = {}
for code, ym, usd, cnt in D["rows"]:
    if (code, ym) in byc:
        crit(f"중복 {code} {ym}")
    byc[(code, ym)] = (usd, cnt)
cos = D["companies"]
for c in cos:
    for ym in mlist:
        if (c["code"], ym) not in byc:
            crit(f"월 결측 {c['code']} {ym}")
# 4. 매핑 무결성
active = [x for x in MAP["companies"] if x["status"] == "active"]
if len(active) != len(cos):
    crit(f"active {len(active)}곳 != 공개 {len(cos)}곳")
for c in cos:
    if c["code"] not in CODES:
        crit(f"스크리너에 없는 종목 {c['code']}")
    for h in c["hs6"]:
        if not re.fullmatch(r"\d{6}", h["hs6"]) or h["hs6"] not in H:
            crit(f"HS6 오류 {c['code']} {h['hs6']}")
    for s in c["sites"]:
        if s["sgg"] != "*" and (s["sido_cd"], s["sgg"]) not in SGGN:
            crit(f"시군구 코드표에 없음 {c['code']} {s}")
    if not (c.get("evidence") or {}).get("rcept") or not (c.get("evidence") or {}).get("routes"):
        crit(f"근거(접수번호, 원천) 없음 {c['code']}")
# 5. 산술: 셀 재계산, 같은 셀 합 <= 셀
mp = {x["code"]: x for x in active}
cell_users, cell_val = {}, {}
for x in active:
    for key in x["cells"]:
        cd, sg, h = key.split("|")
        cell_users.setdefault(key, []).append(x["code"])
        if key not in cell_val:
            cell_val[key] = FX.cell_series(CACHE, {"sido_cd": cd, "sgg": sg}, h, mlist)
for key, ser in cell_val.items():
    if any(v is None for v in ser.values()):
        crit(f"셀 자료 없음 {key}")
for ym in mlist:
    tot_c = {}
    for c in cos:
        tot_c[c["code"]] = byc[(c["code"], ym)][0]
    # 회사 값 = 그 회사가 쓰는 셀들의 배분액 합. 셀을 함께 쓰는 회사 묶음의 합 = 그 셀들의 합
    seen = set()
    for key, us in cell_users.items():
        grp = set(us)
        if frozenset(grp) in seen:
            continue
        seen.add(frozenset(grp))
    for c in cos:
        own = [k for k, us in cell_users.items() if c["code"] in us]
        solo = [k for k in own if len(cell_users[k]) == 1]
        if len(solo) == len(own):
            exp = sum(cell_val[k][ym][0] for k in own) * 1000
            if tot_c[c["code"]] != exp:
                crit(f"단독 셀 합 불일치 {c['code']} {ym}: {tot_c[c['code']]} != {exp}")
                break
    shared = {}
    for k, us in cell_users.items():
        if len(us) > 1:
            shared[k] = us
    # 공유 셀을 쓰는 회사들의 합 <= 그 회사들이 쓰는 모든 셀 합
    for k, us in shared.items():
        cells = {kk for kk, uu in cell_users.items() if set(uu) & set(us)}
        lim = sum(cell_val[kk][ym][0] for kk in cells) * 1000
        got = sum(tot_c[u] for u in us if u in tot_c)
        if got > lim + 1000 * len(cells):
            crit(f"공유 셀 합 초과 {k} {ym}: {got} > {lim}")
# 요약값 재계산
for c in cos:
    v = [byc[(c["code"], ym)][0] for ym in mlist]
    if c["latest_usd"] != v[-1] or c["ttm_usd"] != sum(v[-12:]):
        crit(f"요약값 불일치 {c['code']}")
    yoy = round((v[-1] / v[-13] - 1) * 100, 2) if v[-13] else None
    if yoy != c["yoy_pct"]:
        crit(f"YoY 불일치 {c['code']} {yoy} {c['yoy_pct']}")
    cb = c["capture_base"]
    cap = c["ttm_usd"] * cb["fx_avg"] / cb["revenue_krw"] if cb["revenue_krw"] else None
    if cap is None or abs(cap - c["capture_ratio"]) > 0.0001 + c["capture_ratio"] * 0.0002:
        crit(f"포착률 재계산 불일치 {c['code']} {cap} {c['capture_ratio']}")
# 6. 등급 규칙
for c in cos:
    rs = c.get("grade_reasons") or []
    if not rs:
        crit(f"등급 사유 없음 {c['code']}")
    if c["grade"] == "A" and (c["disclosed"]["type"] != "direct" or c["n_mapped"] > 2 or c["shared_cell"] or c["site_basis"] != "factory"):
        crit(f"A 등급 규칙 위반 {c['code']}")
    if c["grade"] == "B" and (c["n_mapped"] > 4 or c["capture_ratio"] > 1.5 or c["site_basis"] != "factory"):
        crit(f"B 등급 규칙 위반 {c['code']}")
    if c["grade"] not in "ABC":
        crit(f"등급 값 {c['code']}")
# 7. 포착률
for c in cos:
    if not (0 < c["capture_ratio"] <= 2.0):
        crit(f"포착률 범위 {c['code']} {c['capture_ratio']}")
    if c["disclosed"]["type"] != "direct" and c["capture_ratio"] > 1.5:
        crit(f"직접 수출 공시 없이 포착률 1.5 초과 {c['code']} {c['capture_ratio']}")
# 8. 2026-07 경계
for x in active:
    for q in x["sites"]:
        if q["sido_cd"] == "12":
            codes = {p["sido_cd"] for p in x["query_plan"] if p["sgg"] == q["sgg"]}
            if not {"12"} <= codes or not (codes & {"29", "46"}):
                crit(f"2026-07 개편 전후 수집 계획 없음 {x['code']} {q}")
for c in cos:
    v = {ym: byc[(c["code"], ym)][0] for ym in mlist}
    if any(s["sido_cd"] == "12" for s in c["sites"]) and 202606 in v and 202607 in v and v[202606] and v[202607]:
        r = v[202607] / v[202606]
        if r > 1.6 or r < 0.4:
            warn(f"2026-07 경계 급변 {c['code']} {v[202606]} -> {v[202607]}")
# 9. 라벨
for g in m["grades"]:
    if not g["ko"] or not g["en"] or HANGUL.search(g["en"]) or BANNED.search(g["ko"] + g["en"]):
        crit(f"등급 라벨 {g}")
for c in cos:
    for h in c["hs6"]:
        if not h.get("item_ko") or not h.get("item_en") or HANGUL.search(h["item_en"]) or BANNED.search(h["item_ko"] + h["item_en"]):
            crit(f"품목 라벨 {c['code']} {h}")
    if not c.get("name") or not c.get("name_en"):
        crit(f"회사 이름 {c['code']}")
txt = json.dumps(m, ensure_ascii=False)
if CONFIRM.search(txt):
    crit("확정, 실측 오해 문구")
# 10~11 출처
if not any("15134343" in s for s in m["sources"]):
    crit("출처에 15134343 없음")
page = open("docs/exports.html", encoding="utf-8").read()
if "exports_company.json" in page and "15134343" not in page:
    crit("페이지에 기업별 출처 각주 없음")

# 단위 앵커: 전국 HS6 854232 2026-10 수출 34,327,932,301달러 (data.go.kr 15101609 품목별, 2026-12-26 실호출). 시군구 천 달러 합 x 1000과 행 수 x 1000달러 안
tot, nrow, sid = 0, 0, set()
for k, v in CACHE.items():
    s_, h_ = k.split("|")
    if h_ == "854232" and "202610" in v.get("m", {}):
        sid.add(s_)
        tot += sum(r[1] for r in v["m"]["202610"])
        nrow += len(v["m"]["202610"])
if sid >= {"11", "12", "26", "27", "28", "30", "31", "36", "41", "43", "44", "47", "48", "50", "51", "52"}:
    if abs(tot * 1000 - 34327932301) > 1000 * max(nrow, 1):
        crit(f"단위 앵커 불일치: 854232 2026-10 시군구 합 {tot * 1000:,} vs 전국 34,327,932,301")
    else:
        print(f"[exports_company_check] 앵커 854232 2026-10: 시군구 합 {tot * 1000:,}달러, 전국과 차 {tot * 1000 - 34327932301:,}달러 ({nrow}행)")
else:
    warn("단위 앵커를 확인할 시도 자료가 부족함")

# WARN
for c in cos:
    if c["yoy_pct"] is not None and (c["yoy_pct"] > 200 or c["yoy_pct"] < -80):
        warn(f"YoY {c['yoy_pct']}% {c['code']} {c['name']}")
    if c["n_mapped"] >= 3:
        warn(f"셀 공유 {c['n_mapped']}곳 {c['code']} {c['name']}")
    if c["site_basis"] != "factory":
        warn(f"본사 주소 근거 {c['code']} {c['name']}")
    if c["capture_ratio"] < 0.02 or c["capture_ratio"] > 1.0:
        warn(f"포착률 {c['capture_ratio']:.2f} {c['code']} {c['name']}")
if asof < MON["asof"]:
    warn(f"기업 자료 {asof}가 업종 월별 {MON['asof']}보다 늦음")
gc = {g: sum(1 for c in cos if c["grade"] == g) for g in "ABC"}
print(f"[exports_company_check] 기업 {len(cos)}곳 (A {gc['A']}, B {gc['B']}, C {gc['C']}), 제외 {len(MAP['excluded'])}곳, 행 {len(D['rows'])}, "
      f"{start}~{asof}, 셀 {len(cell_val)}개, CRIT {len(CRIT)}, WARN {len(WARN)}")
for x in CRIT[:40]:
    print("CRIT", x)
for x in WARN[:60]:
    print("WARN", x)
sys.exit(1 if CRIT else 0)
