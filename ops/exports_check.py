"""ops/exports_check.py - 수출통계 데이터 계약 검증. CRIT가 하나라도 있으면 exit 1 (커밋하지 않음)

docs/exports_prov.json (A, 천 달러), docs/exports_monthly.json (업종, 달러), exports_cache/total_c.json (C 총괄), exports_taxonomy.json
"""
import json
import os
import re
import sys

CRIT, WARN = [], []
HANGUL = re.compile(r"[가-힣]")
BANNED = re.compile("[\u2014\u2013\u00b7\u201c\u201d\"]")   # 사이트 문구 규칙: em dash, en dash, 가운뎃점, 큰따옴표


def crit(m):
    CRIT.append(m)


def warn(m):
    WARN.append(m)


def ym_add(ym, n):
    y, m = divmod(ym // 100 * 12 + ym % 100 - 1 + n, 12)
    return y * 100 + m + 1


def load(p):
    if os.path.getsize(p) > 2 * 1024 * 1024:
        crit(f"{p} 2MB 초과")
    return json.load(open(p, encoding="utf-8"))


P = load("docs/exports_prov.json")
M = load("docs/exports_monthly.json")
C = {int(k): v for k, v in json.load(open("exports_cache/total_c.json")).items()}
TAX = json.load(open("exports_taxonomy.json", encoding="utf-8"))

# ── 1. 스키마, 형식 ────────────────────────────────────────────
for name, d, types in (("prov", P, (int, str, str, int)), ("monthly", M, (int, str, int, int))):
    m = d.get("meta") or {}
    for k in ("updated", "unit", "fields"):
        if not m.get(k):
            crit(f"{name}: meta.{k} 없음")
    if not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}\+09:00$", m.get("updated", "")):
        crit(f"{name}: updated KST 형식 아님 {m.get('updated')}")
    for r in d["rows"]:
        if len(r) != len(m["fields"]) or not all(isinstance(v, t) and not isinstance(v, bool) for v, t in zip(r, types)):
            crit(f"{name}: 행 형식 {r}")
            break
        if r[-1] < 0 or (name == "monthly" and r[2] < 0):
            crit(f"{name}: 음수 {r}")
if P["meta"]["unit"] != "thousand_usd" or M["meta"]["unit"] != "usd":
    crit("단위 표기 오류")

# ── 2~4. A 10일 잠정 ───────────────────────────────────────────
items = [x["id"] for x in P["meta"]["items"]]
A = {}
for ym, sp, it, v in P["rows"]:
    if (ym, sp, it) in A:
        crit(f"A 중복 {ym} {sp} {it}")
    A[(ym, sp, it)] = v
lt = P["meta"]["latest"]
months, ym = [], P["meta"]["start"]
while ym <= lt["ym"]:
    months.append(ym)
    ym = ym_add(ym, 1)
spans_last = {"10": ["10"], "20": ["10", "20"], "full": ["10", "20", "full"]}[lt["span"]]
for ym in months:
    for sp in (spans_last if ym == lt["ym"] else ["10", "20", "full"]):
        for it in items:
            if (ym, sp, it) not in A:
                crit(f"A 결측 {ym} {sp} {it}")
    for it in items:
        seq = [A.get((ym, sp, it)) for sp in ("10", "20", "full")]
        vals = [x for x in seq if x is not None]
        if any(b < a for a, b in zip(vals, vals[1:])):
            crit(f"A 누적 단조성 위반 {ym} {it} {seq}")
    for sp in ("10", "20", "full"):
        tot = A.get((ym, sp, "total"))
        if tot is None:
            continue
        parts = [A.get((ym, sp, it)) or 0 for it in items[1:]]
        if any(p > tot for p in parts) or sum(parts) > tot:
            crit(f"A 품목이 전체보다 큼 {ym} {sp}")
        if sp == "full" and not (2e7 <= tot <= 3e8):
            crit(f"A 월간 전체 규모 이상 (천 달러 단위 확인) {ym} {tot:,}")
        if sp == "20" and (ym, "10", "total") in A:
            if A[(ym, "20", "total")] - A[(ym, "10", "total")] < 0:
                warn(f"A 11~20일 단독값 음수 {ym}")

# ── 5~6. 업종 월별 ─────────────────────────────────────────────
inds = [x["id"] for x in M["meta"]["industries"]]
B = {}
for ym, ind, usd, kg in M["rows"]:
    if (ym, ind) in B:
        crit(f"B 중복 {ym} {ind}")
    B[(ym, ind)] = usd
mm, ym = [], M["meta"]["start"]
while ym <= M["meta"]["asof"]:
    mm.append(ym)
    ym = ym_add(ym, 1)
if M["meta"]["start"] != 201001:
    warn(f"월별 시작 월 {M['meta']['start']}")
for ym in mm:
    if (ym, "total") not in B:
        crit(f"B 총계 결측 {ym}")
        continue
    for ind in inds:
        if (ym, ind) not in B:
            crit(f"B 결측 {ym} {ind}")
    tot = B[(ym, "total")]
    if not (1.5e10 <= tot <= 3e11):
        crit(f"B 월간 총수출 규모 이상 (달러 단위 확인) {ym} {tot:,}")
    if sum(B.get((ym, i)) or 0 for i in inds) > tot:
        crit(f"B 업종 합이 총계보다 큼 {ym}")

# ── 7~8. 단위, 교차검증: 확정월은 A 월간 = B1 전체 합 = C 총계 ─────────────
final = M["meta"]["final_through"]
prov_ids = {x["id"]: x.get("prov") for x in TAX["industries"]}
checked = 0
for ym in mm:
    b = B.get((ym, "total"))
    a = A.get((ym, "full", "total"))
    c = C.get(ym)
    if b is None:
        continue
    if a is not None and b and not (0.9 <= a * 1000 / b <= 1.1):
        crit(f"단위 또는 정의 불일치 {ym}: A {a:,} 천 달러, B {b:,} 달러")
    if ym <= final:
        if c is None:
            crit(f"C 총계 없음 {ym}")
        elif c != b:
            crit(f"확정월 B1 합 {b:,} != C 총계 {c:,} ({ym})")
        if a is not None:
            checked += 1
            if abs(a * 1000 - b) > 1000:
                crit(f"확정월 A 월간 {a:,} 천 달러 != B1 합 {b:,} 달러 ({ym}, 차 {a * 1000 - b:,})")
            for ind, k in prov_ids.items():
                if k:
                    av, bv = A.get((ym, "full", ind)), B.get((ym, ind))
                    if av is not None and bv is not None and abs(av * 1000 - bv) > 1000:
                        crit(f"확정월 품목 불일치 {ym} {ind}: A {av:,} 천 달러, B {bv:,} 달러")
for ym in C:
    if ym > M["meta"]["asof"]:
        crit(f"C에 asof 이후 달 {ym} (진행 중인 달 차단 실패)")

# ── 8b. 수출입총괄 (수출, 수입, 무역수지 원자료) ─────────────────
if os.path.exists("docs/exports_trade.json"):
    TR = load("docs/exports_trade.json")
    if TR["meta"].get("fields") != ["ym", "exp", "imp", "bal"]:
        crit(f"수출입 필드 {TR['meta'].get('fields')}")
    seen_t = set()
    for r in TR["rows"]:
        ym, ex, im, bal = r
        if ym in seen_t:
            crit(f"수출입 중복 {ym}")
        seen_t.add(ym)
        if None in (ex, im, bal) or ex <= 0 or im <= 0:
            crit(f"수출입 값 없음 또는 0 이하 {ym}: {r}")
            continue
        if abs(ex - im - bal) > 1:
            crit(f"무역수지 != 수출 - 수입 {ym}: {bal:,} vs {ex - im:,}")
        if C.get(ym) is not None and C[ym] != ex:
            crit(f"수출입총괄 수출 {ex:,} != C 총계 {C[ym]:,} ({ym})")
        a = A.get((ym, "full", "total"))
        if a is not None and abs(a * 1000 - ex) > ex * 0.02:
            warn(f"수출입총괄 수출과 A 월간 차 2% 초과 {ym}: {ex:,} vs {a * 1000:,}")
    if TR["rows"] and TR["meta"]["asof"] != max(seen_t):
        crit(f"수출입 asof {TR['meta']['asof']} != 마지막 달 {max(seen_t)}")
    if P["meta"]["latest"]["span"] == "full" and P["meta"]["latest"]["ym"] not in seen_t:
        warn(f"A 월간 {P['meta']['latest']['ym']}의 수출입총괄 값이 아직 없음")
else:
    warn("docs/exports_trade.json 없음")

# ── 8c. 국가별 (나라 합 = 수출입총괄, 무역수지 = 수출 - 수입) ─────────
if os.path.exists("docs/exports_nation.json"):
    NT = load("docs/exports_nation.json")
    if NT["meta"].get("fields") != ["ym", "cd", "exp", "imp", "bal"]:
        crit(f"국가별 필드 {NT['meta'].get('fields')}")
    TRm = {r[0]: r for r in TR["rows"]} if os.path.exists("docs/exports_trade.json") else {}
    se, si, keys = {}, {}, set()
    for ym, cd, ex, im, bal in NT["rows"]:
        if (ym, cd) in keys:
            crit(f"국가별 중복 {ym} {cd}")
        keys.add((ym, cd))
        if cd not in NT["meta"]["countries"]:
            crit(f"국가 이름 없음 {cd}")
        elif HANGUL.search(NT["meta"]["countries"][cd]["en"]):
            crit(f"국가 영문명에 한글 {cd}")
        if ex is not None and im is not None and bal is not None and abs(ex - im - bal) > 1:
            crit(f"국가별 무역수지 != 수출 - 수입 {ym} {cd}")
        se[ym] = se.get(ym, 0) + (ex or 0)
        si[ym] = si.get(ym, 0) + (im or 0)
    for ym in se:
        t = TRm.get(ym)
        if t is None:
            warn(f"국가별 {ym}의 수출입총괄 값 없음")
        elif abs(se[ym] - t[1]) > 1000 or abs(si[ym] - t[2]) > 1000:
            crit(f"국가별 합 != 수출입총괄 {ym}: 수출 {se[ym]:,} vs {t[1]:,}, 수입 {si[ym]:,} vs {t[2]:,}")
    for rg in NT["meta"].get("regions", []):
        if not rg.get("ko") or not rg.get("en") or HANGUL.search(rg["en"]) or len(set(rg["codes"])) != len(rg["codes"]):
            crit(f"지역 정의 {rg.get('id')}")
    if se and NT["meta"]["asof"] != max(se):
        crit(f"국가별 asof {NT['meta']['asof']} != 마지막 달 {max(se)}")

# ── 9~10. 분류, 라벨 ──────────────────────────────────────────
seen = {}
for d in TAX["industries"]:
    for c in d["codes"]:
        if c in seen:
            crit(f"성질 코드 겹침 {c}: {seen[c]}, {d['id']}")
        seen[c] = d["id"]
nat = json.load(open("exports_cache/nature.json"))
allcodes = {c for m in nat.values() for c in m}
for c in seen:
    if c not in allcodes:
        crit(f"분류 코드 {c}가 원자료에 한 번도 없음")
for lst in (P["meta"]["items"], M["meta"]["industries"]):
    for x in lst:
        if not x.get("ko") or not x.get("en") or HANGUL.search(x["en"]) or BANNED.search(x["en"] + x["ko"] + x.get("note_en", "") + x.get("note_ko", "")):
            crit(f"라벨 {x}")
        if x.get("note_en") and HANGUL.search(x["note_en"]):
            crit(f"영문 메모에 한글 {x['id']}")

# ── 11. HS 품목 (B2) ─────────────────────────────────────────
H = load("docs/exports_hs.json")
hv, prods = {}, H["meta"]["products"]
for r in H["rows"]:
    ym, pid, usd, kg = r
    if (ym, pid) in hv:
        crit(f"HS 중복 {ym} {pid}")
    hv[(ym, pid)] = usd
    if usd < 0 or kg < 0:
        crit(f"HS 음수 {r}")
    if ym > M["meta"]["asof"]:
        crit(f"HS에 asof 이후 달 {ym}")
for d in prods:
    have = sorted(ym for ym, p in hv if p == d["id"])
    if not have:
        crit(f"HS 자료 없음 {d['id']}")
        continue
    if have != [m for m in mm if have[0] <= m <= have[-1]] or have[-1] != M["meta"]["asof"]:
        crit(f"HS 중간 결측 또는 최신 달 없음 {d['id']} {have[0]}~{have[-1]} {len(have)}개월")
    if have[0] != 201001:
        warn(f"HS {d['id']} 시작 {have[0]}")
    if HANGUL.search(d["en"] + d["note_en"]) or BANNED.search(d["en"] + d["ko"] + d["note_en"] + d["note_ko"]):
        crit(f"HS 라벨 {d['id']}")
# 상위 분류보다 클 수 없음: 메모리 <= 반도체, 리튬이온 <= 축전기 및 전지
for ym in mm:
    for a, b in (("hs_memory", "semi"), ("hs_liion", "battery")):
        if (ym, a) in hv and hv[(ym, a)] > B.get((ym, b), 0):
            crit(f"HS {a} {hv[(ym, a)]:,} > 업종 {b} {B.get((ym, b)):,} ({ym})")
    if (ym, "hs_cosmetics") in hv and hv[(ym, "hs_cosmetics")] > (nat[str(ym)].get("4Z001") or [0])[0]:
        warn(f"화장품이 성질 4Z001보다 큼 {ym}")

# ── WARN: 기저효과, 신선도 ─────────────────────────────────────
for (ym, ind), v in B.items():
    p = B.get((ym_add(ym, -12), ind))
    if p and abs(v / p - 1) > 2:
        warn(f"|YoY| > 200% {ym} {ind} {v / p * 100 - 100:.0f}%")

print(f"[exports_check] A {len(P['rows'])}행 {months[0]}~{lt['ym']} {lt['span']}, B {len(M['rows'])}행 {mm[0]}~{mm[-1]} 확정 {final}, "
      f"확정월 3자 대조 {checked}개월, CRIT {len(CRIT)}, WARN {len(WARN)}")
for m in CRIT[:40]:
    print("CRIT", m)
for m in WARN[:15]:
    print("WARN", m)
sys.exit(1 if CRIT else 0)
