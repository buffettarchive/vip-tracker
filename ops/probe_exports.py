"""수출통계 1단계 프로브 (키 확보 직후, 코드 작성 전). 사실만 출력하고 판정은 사람이 한다. 키 값은 출력하지 않는다.

실행: probe.yml (env DATA_GO_KR_KEY) 에서 `python ops/probe_exports.py`
"""
import os
import sys
import time
import xml.etree.ElementTree as ET

import requests

KEY = os.environ.get("DATA_GO_KR_KEY", "")
if not KEY:
    sys.exit("DATA_GO_KR_KEY 없음")
BASE = "https://apis.data.go.kr/1220000"
S = requests.Session()
CALLS = [0]
A_PATH = "prlstMmUtPrviExpAcrs/getPrlstMmUtPrviExpAcrs"
B1_PATH = "Idfytempertrade/getIdfytempertradeList"
B2_PATH = "Itemtrade/getItemtradeList"
C_PATH = "Newtrade/getNewtradeList"
ITEMS = ["total", "semi", "steel", "car", "oil", "wireless", "ship", "autoparts", "computer", "precision", "appliance"]


def call(path, **params):
    CALLS[0] += 1
    time.sleep(0.3)
    t0 = time.time()
    r = S.get(f"{BASE}/{path}", params={"serviceKey": KEY, **params}, timeout=90)
    txt = r.text
    meta = {"http": r.status_code, "bytes": len(txt), "sec": round(time.time() - t0, 1)}
    try:
        root = ET.fromstring(txt)
    except ET.ParseError:
        return dict(meta, code="PARSE", msg=txt[:200].replace(KEY, "***")), []
    if root.tag == "OpenAPI_ServiceResponse":
        return dict(meta, code="GW" + (root.findtext(".//returnReasonCode") or "?"), msg=root.findtext(".//returnAuthMsg") or ""), []
    items = [{c.tag: (c.text or "").strip() for c in it} for it in root.iter("item")]
    return dict(meta, code=root.findtext(".//resultCode"), msg=root.findtext(".//resultMsg"), total=root.findtext(".//totalCount")), items


def num(s):
    s = (s or "").replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def head(no, title, params, meta, items, sample=3):
    print(f"\n## {no}. {title}")
    print(f"- 요청 {params}")
    print(f"- {meta}, item {len(items)}개")
    if items:
        print(f"- 필드 {list(items[0].keys())}")
        for it in items[:sample]:
            print(f"  - {it}")
        if len(items) > sample:
            print(f"  - (마지막) {items[-1]}")


# ── A 10일 잠정 ──────────────────────────────────────────────
A = {}
for no, s, e in (("1", "201601", "202512"), ("1b", "202601", "202612")):
    meta, items = call(A_PATH, strtYymm=s, endYymm=e)
    head(no, f"A 10일 잠정 {s}~{e}", {"strtYymm": s, "endYymm": e}, meta, items)
    for it in items:
        A[(it.get("priodMon"), it.get("priodDt"))] = [num(it.get(f"itemUsdAmt{i:02d}")) for i in range(11)]
meta, items = call(A_PATH, strtYymm="201601", endYymm="202612")
head("2", "A 10년 초과 요청", {"strtYymm": "201601", "endYymm": "202612"}, meta, items, 1)
meta, items = call(A_PATH, strtYymm="201501", endYymm="201512")
head("2b", "A 2015년 (최초 월 확인)", {"strtYymm": "201501", "endYymm": "201512"}, meta, items, 1)

if A:
    print("\n## A 점검")
    print("- priodDt 값:", sorted({k[1] for k in A}, key=lambda x: (len(x or ""), x or ""))[:40])
    months = sorted({k[0] for k in A})
    print(f"- 월 {months[0]} ~ {months[-1]}, {len(months)}개월")
    by = {}
    for (ym, dtv), v in A.items():
        span = "10" if dtv.endswith("~10") else "20" if dtv.endswith("~20") else "full"
        if (ym, span) in by:
            print(f"  - 중복 span {ym} {span} {dtv}")
        by[(ym, span)] = v
    miss = [(ym, sp) for ym in months for sp in ("10", "20", "full") if (ym, sp) not in by]
    print("- 빠진 (월, 구간):", miss)
    bad = []
    for ym in months:
        for i in range(11):
            seq = [by.get((ym, sp), [None] * 11)[i] for sp in ("10", "20", "full")]
            vals = [x for x in seq if x is not None]
            if any(b < a for a, b in zip(vals, vals[1:])):
                bad.append((ym, ITEMS[i], seq))
    print(f"- 누적 단조성 위반 {len(bad)}건", bad[:10])
    over = [(ym, sp) for (ym, sp), v in by.items() if v[0] is not None and any(x is not None and x > v[0] for x in v[1:])]
    print("- 품목 > 전체:", over[:10])
    s10 = [(ym, sp, round(sum(x or 0 for x in v[1:]) / v[0] * 100, 1)) for (ym, sp), v in by.items() if v[0] and sp == "full" and ym >= "202601"]
    print("- 10대 품목 합 / 전체 (%), 2026 월간:", s10)
    for k in sorted(by):
        if k[0] in ("202610", "202611", "202612"):
            print(f"  - {k} " + ", ".join(f"{n}={v:,.0f}" if v is not None else f"{n}=None" for n, v in zip(ITEMS, by[k])))

# ── B1 성질별 ────────────────────────────────────────────────
B1 = {}
for no, s, e in (("5", "201001", "201012"), ("5b", "201501", "201512"), ("6", "201601", "201612"), ("6b", "202601", "202612")):
    meta, items = call(B1_PATH, strtYymm=s, endYymm=e, imexTpcd="1")
    head(no, f"B1 성질별 수출 {s}~{e}", {"strtYymm": s, "endYymm": e, "imexTpcd": "1"}, meta, items)
    codes = {}
    for it in items:
        codes.setdefault(it.get("godsCd"), it.get("godsKor"))
        B1[(it.get("year"), it.get("godsCd"))] = num(it.get("dlr"))
    if codes:
        print(f"- 코드 {len(codes)}개, 자릿수 {sorted({len(k or '') for k in codes})}, 월 {sorted({it.get('year') for it in items})[:2]}..{sorted({it.get('year') for it in items})[-1:]}")
        print("- 코드:", "; ".join(f"{k} {v}" for k, v in sorted(codes.items(), key=lambda x: x[0] or "")))
meta, items = call(B1_PATH, strtYymm="202501", endYymm="202601", imexTpcd="1")
head("6c", "B1 13개월 요청", {"strtYymm": "202501", "endYymm": "202601"}, meta, items, 1)
print("- 13개월 요청이 돌려준 월:", sorted({it.get("year") for it in items}))

# 10대 품목 후보 정의: A 월간 값과 B1 합계 비교 (천 달러 vs 달러)
CAND = {
    "semi": {"44301~07": ["44301", "44302", "44303", "44304", "44305", "44306", "44307"], "+웨이퍼": ["44301", "44302", "44303", "44304", "44305", "44306", "44307", "44308"]},
    "steel": {"421~427": ["42101", "42201", "42301", "42401", "42501", "42601", "42701"], "+42901,42A01": ["42101", "42201", "42301", "42401", "42501", "42601", "42701", "42901", "42A01"],
              "나.철강 전체": ["42101", "42201", "42301", "42401", "42501", "42601", "42701", "42801", "42901", "42A01", "42B01"]},
    "car": {"45101": ["45101"]},
    "oil": {"216xx": ["21601", "21602", "21603", "21604"]},
    "wireless": {"44205": ["44205"]},
    "ship": {"45501": ["45501"]},
    "autoparts": {"45301": ["45301"]},
    "computer": {"44202": ["44202"], "44201+44202": ["44201", "44202"]},
    "precision": {"43501": ["43501"], "+시계": ["43501", "43601"]},
    "appliance": {"441xx": ["44101", "44102", "44103", "44104", "44105", "44106", "44107", "44108"]},
}
EXTRA = {"의약품 41401": ["41401"], "축전기 및 전지 44403": ["44403"], "디스플레이 패널 44A01+02": ["44A01", "44A02"],
         "합성수지 416~419": ["41601", "41701", "41801", "41901"], "기초유화 스티렌+TPA": ["41101", "41201"], "기타 유기무기화합물 41301": ["41301"],
         "반도체 제조장비 43A01+02": ["43A01", "43A02"], "기타(화장품 포함) 4Z001": ["4Z001"]}
if A and B1:
    print("\n## B1 합계 / A 월간 (%) — 100에 가까우면 같은 정의")
    yms = sorted({k[0] for k in B1 if k[0] and k[0].startswith("2026")})
    for it_id, cands in CAND.items():
        i = ITEMS.index(it_id)
        for name, cs in cands.items():
            out = []
            for y in yms:
                a = (by.get((y.replace(".", ""), "full")) or [None] * 11)[i]
                b = sum(B1.get((y, c)) or 0 for c in cs)
                out.append(f"{y} {b / (a * 1000) * 100:.1f}" if a else f"{y} -")
            print(f"- {it_id} [{name}]: " + ", ".join(out))
    tot = {y: sum(v or 0 for (yy, c), v in B1.items() if yy == y) for y in yms}
    print("- B1 전 코드 합 / A 전체: " + ", ".join(f"{y} {tot[y] / ((by.get((y.replace('.', ''), 'full')) or [0])[0] * 1000) * 100:.1f}" for y in yms if (by.get((y.replace('.', ''), 'full')) or [0])[0]))
    print("\n## 추가 후보 규모 (B1, 억 달러)")
    for name, cs in EXTRA.items():
        row = []
        for y in ("2010.10", "2015.10", "2016.10", "2026.01", yms[-1] if yms else ""):
            v = sum(B1.get((y, c)) or 0 for c in cs) if any((y, c) in B1 for c in cs) else None
            row.append(f"{y} {v / 1e8:.2f}" if v is not None else f"{y} 없음")
        print(f"- {name}: " + ", ".join(row))

# ── B2 품목별 ────────────────────────────────────────────────
for no, s, e, hs in (("3", "201001", "201012", "8542"), ("4", "202601", "202612", "8542"), ("8", "202610", "202610", "85"),
                     ("8b", "202001", "202012", "8524"), ("8c", "202610", "202610", "3304"), ("8d", "202610", "202610", "8507")):
    meta, items = call(B2_PATH, strtYymm=s, endYymm=e, hsSgn=hs)
    head(no, f"B2 품목별 {s}~{e} hsSgn={hs}", {"strtYymm": s, "endYymm": e, "hsSgn": hs}, meta, items, 2)
    if items:
        rows = [x for x in items if x.get("year") != "총계"]
        tot = [x for x in items if x.get("year") == "총계"]
        print(f"- 일반 행 {len(rows)}, 월 {sorted({x.get('year') for x in rows})[:1]}..{sorted({x.get('year') for x in rows})[-1:]}, hsCode 자릿수 {sorted({len(x.get('hsCode', '')) for x in rows})}")
        s_exp = sum(num(x.get("expDlr")) or 0 for x in rows)
        print(f"- 일반 행 expDlr 합 {s_exp:,.0f}, 총계 행 {tot}")
meta, items = call(B2_PATH, strtYymm="202601", endYymm="202612", hsSgn="8542", numOfRows="5", pageNo="1")
head("4b", "B2 numOfRows=5", {"numOfRows": 5}, meta, items, 1)

# ── C 수출입총괄 ─────────────────────────────────────────────
meta, items = call(C_PATH, strtYymm="202601", endYymm="202612")
head("7", "C 수출입총괄 2026", {"strtYymm": "202601", "endYymm": "202612"}, meta, items, 12)
if items and A:
    for it in items:
        y = (it.get("year") or "").replace(".", "")
        a = (by.get((y, "full")) or [None])[0]
        c = num(it.get("expDlr"))
        if a and c:
            print(f"  - {y} C expDlr {c / 1e8:,.1f}억 달러, A 월간 {a / 1e5:,.1f}억 달러, C/A {c / (a * 1000) * 100:.2f}%")

print(f"\n총 호출 {CALLS[0]}회")
