"""
ops/check_fin.py - 재무 데이터 점검 (저장소의 DART 캐시만으로, 네트워크 없이)

1) 보유 현황: 회사별 연간 손익, 재무상태, 현금흐름이 몇 년치 있는지 (5년 이상인지)
2) 내부 정합성
   - 자산총계 = 부채총계 + 자본총계 (0.5% 이내)
   - 매출액 - 매출원가 = 매출총이익 (0.5% 이내, 세 계정이 모두 있을 때)
   - 분기 3개월 값의 합 = 3분기 누적 (매출, 영업이익)
   - 같은 회계연도를 두 사업보고서가 다르게 적었으면 (정정, 재작성) 표시
3) 다른 DART 경로와 대조: 전체 재무제표(stmt)의 매출, 영업이익, 순이익 = 주요 계정(fin3) 값
4) 통화: 원화가 아닌 회사 (fin3의 통화 기록)

결과: screener_cache/fin_check.json (회사별 문제 목록), 화면에 요약
사용: python ops/check_fin.py
"""
import os, re, json, sys
from collections import Counter, defaultdict

CACHE = "screener_cache"


def load(name, default=None):
    try:
        with open(os.path.join(CACHE, name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def rel(a, b):
    if a is None or b is None:
        return None
    d = max(abs(a), abs(b))
    return 0.0 if d == 0 else abs(a - b) / d


def main():
    corps = load("corps.json", {})
    stmt = {}
    for fn in os.listdir(CACHE):
        m = re.fullmatch(r"stmt_(\d{4})_(\d{5})\.json", fn)
        if m:
            stmt[(int(m.group(1)), m.group(2))] = load(fn, {})
    fin3 = {}
    for fn in os.listdir(CACHE):
        m = re.fullmatch(r"fin3_(\d{4})_(11011)\.json", fn)
        if m:
            fin3[int(m.group(1))] = load(fn, {})
    if not stmt:
        print("stmt 캐시 없음 (fetch_stmt.py가 아직 돌지 않음)")
    ann_reports = sorted([k for k in stmt if k[1] == "11011"], reverse=True)
    issues = defaultdict(list)
    years_hist = Counter()
    cover = {"IS": Counter(), "BS": Counter(), "CF": Counter()}
    checked = Counter()
    n_have = 0
    for c, v in corps.items():
        if not any(c in stmt[k] for k in ann_reports):
            continue
        n_have += 1
        ann = {}
        restate = []
        for (y, rc) in ann_reports:
            a = (stmt[(y, rc)].get(c) or {}).get("a") or {}
            for k, vals in a.items():
                for off in (0, 1, 2):
                    if vals[off] is None:
                        continue
                    yy = y - off
                    cur = ann.setdefault(yy, {})
                    if k in cur:
                        if k in ("rev", "op", "ni", "assets", "eq") and rel(cur[k], vals[off]) and rel(cur[k], vals[off]) > 0.005:
                            restate.append((yy, k, cur[k], vals[off]))
                    else:
                        cur[k] = vals[off]
        ys = sorted(y for y in ann if ann[y].get("rev") is not None or ann[y].get("op") is not None)
        years_hist[len(ys)] += 1
        for sec, keys in (("IS", ("rev", "op", "ni")), ("BS", ("assets", "liab", "eq")), ("CF", ("cfo", "cfi", "cff"))):
            cover[sec][sum(1 for y in ann if all(ann[y].get(k) is not None for k in keys))] += 1
        if len(ys) < 5:
            issues[c].append(f"연간 손익 {len(ys)}개년만 있음 ({','.join(map(str, ys))})")
        for y, d in ann.items():
            if None not in (d.get("assets"), d.get("liab"), d.get("eq")):
                checked["bs"] += 1
                r = rel(d["assets"], d["liab"] + d["eq"])
                if r > 0.005:
                    issues[c].append(f"FY{y} 자산 {d['assets']:,.0f} != 부채+자본 {d['liab'] + d['eq']:,.0f}")
            if None not in (d.get("rev"), d.get("cogs"), d.get("gp")) and d["rev"]:
                checked["gp"] += 1
                if abs(d["rev"] - d["cogs"] - d["gp"]) / abs(d["rev"]) > 0.005:
                    issues[c].append(f"FY{y} 매출-원가 {d['rev'] - d['cogs']:,.0f} != 매출총이익 {d['gp']:,.0f}")
            # DART 주요 계정(fin3)과 대조
            f3 = (fin3.get(y + 0) or {}).get(c) or {}
            for fs in ("CFS", "OFS"):
                m = f3.get(fs)
                if not m:
                    continue
                for k3, ks in (("sales", "rev"), ("op", "op"), ("ni", "ni")):
                    a3 = (m.get(k3) or {}).get("th")
                    if a3 is not None and d.get(ks) is not None:
                        checked["fin3"] += 1
                        if rel(a3, d[ks]) > 0.001:
                            # 연결과 별도가 다를 수 있으므로 같은 기준(stmt의 fs)일 때만 문제로 봄
                            sfs = ((stmt.get((y, "11011")) or {}).get(c) or {}).get("fs")
                            if sfs == fs:
                                issues[c].append(f"FY{y} {ks} 전체재무제표 {d[ks]:,.0f} != 주요계정 {a3:,.0f} ({fs})")
                break
        for yy, k, a, b in restate[:3]:
            issues[c].append(f"FY{yy} {k} 보고서마다 다름 {a:,.0f} / {b:,.0f} (정정 또는 재작성, 최신 보고서 값을 씀)")
        # 분기 3개월 합 = 3분기 누적
        for y in sorted({y for (y, rc) in stmt}):
            q = [((stmt.get((y, rc)) or {}).get(c) or {}).get("a") or {} for rc in ("11013", "11012", "11014")]
            if all(q):
                for k in ("rev", "op"):
                    vals = [x.get(k) for x in q]
                    if all(v and v[0] is not None for v in vals) and vals[2][3] is not None:
                        checked["q"] += 1
                        s = vals[0][0] + vals[1][0] + vals[2][0]
                        if rel(s, vals[2][3]) > 0.005:
                            issues[c].append(f"{y} {k} 1~3분기 합 {s:,.0f} != 3분기 누적 {vals[2][3]:,.0f}")
        cur = None
        for y in fin3:
            for fs in ("CFS", "OFS"):
                cc = ((fin3[y].get(c) or {}).get(fs) or {}).get("_cur")
                if cc:
                    cur = cc
        if cur and cur != "KRW":
            issues[c].append(f"보고 통화 {cur} (원화 아님)")
    out = {c: {"stock": corps[c].get("stock"), "name": corps[c].get("ko"), "issues": v} for c, v in issues.items()}
    with open(os.path.join(CACHE, "fin_check.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    kinds = Counter()
    for v in issues.values():
        for x in v:
            kinds[re.sub(r"FY\d{4} |\d{4} |[\d,.-]+", "", x).split("(")[0].strip()[:40]] += 1
    print(f"상장사 {len(corps)}곳 중 전체 재무제표 보유 {n_have}곳")
    print("연간 손익 보유 연수 분포:", dict(sorted(years_hist.items())))
    for sec in cover:
        print(f"  {sec} 5년 이상 완비: {sum(n for k, n in cover[sec].items() if k >= 5)}곳")
    print("검사 횟수:", dict(checked))
    print(f"문제가 있는 회사 {len(issues)}곳, 유형별:")
    for k, n in kinds.most_common(20):
        print(f"  {n:5d}  {k}")


if __name__ == "__main__":
    main()
