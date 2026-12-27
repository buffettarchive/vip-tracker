"""build_export_co.py - 종목별 수출 추적 (docs/exports_co.json)

종목의 주력 품목(exports_companies.json)의 전국 수출액(관세청, HS)과 그 종목의 DART 분기 매출을 맞대어 본다.
수출액은 그 품목을 수출한 국내 모든 기업의 합이다. 기업 한 곳의 수출액이 아니며, 화면에도 그렇게 적는다.
공개 기준(값을 보기 전에 정함): 분기 매출과의 상관 0.7 이상이면서 전년 대비 증가율끼리의 상관 0.5 이상, 겹치는 분기 8개 이상.
매출: DART 주요계정 누적값의 차. 최근 두 해는 스크리너의 fin3, 그 전(2015~2024)은 backfill_rev.py의 rev3.
"""
import datetime as dt
import html
import json
import os
import re

C = "screener_cache"
MIN_R, MIN_RY, MIN_Q = 0.7, 0.5, 8


def load(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def corr(a, b):
    n = len(a)
    if n < 4:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    sa, sb = sum((x - ma) ** 2 for x in a) ** .5, sum((y - mb) ** 2 for y in b) ** .5
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) if sa and sb else None


def revenue():
    """{고유번호: {(연, 분기): 매출}} 연결(없으면 별도). 같은 재무제표 구분끼리만 뺌"""
    out = {}
    files = {}
    for pre in ("rev3", "fin3"):          # rev3: backfill_rev.py의 과거 보고서(2015~2024), fin3: 스크리너의 최근 보고서. 같은 보고서면 fin3가 이김
        for fn in os.listdir(C):
            m = re.fullmatch(pre + r"_(\d{4})_(11013|11012|11014|11011)\.json", fn)
            if m:
                k = (int(m.group(1)), {"11013": 1, "11012": 2, "11014": 3, "11011": 4}[m.group(2)])
                d = load(f"{C}/{fn}", {})
                files[k] = {**files.get(k, {}), **{c: v for c, v in d.items() if not v.get("_empty")}}
    for c in {c for d in files.values() for c in d}:
        best = {}
        for fs in ("CFS", "OFS"):
            cum = {}
            for (y, q), d in sorted(files.items()):          # 나중 보고서가 우선 (2025년 값은 2025년 보고서, 2024년은 전년 비교치)
                s = ((d.get(c) or {}).get(fs) or {}).get("sales") or {}
                th, fr = (s.get("th"), s.get("fr")) if q == 4 else (s.get("th_add"), s.get("fr_add"))
                if q == 1:
                    th, fr = th if th is not None else s.get("th"), fr if fr is not None else s.get("fr")
                if fr is not None:
                    cum.setdefault((y - 1, q), fr)
                if th is not None:
                    cum[(y, q)] = th
            r = {}
            for (y, q), v in cum.items():
                p = 0 if q == 1 else cum.get((y, q - 1))
                if p is not None and v - p > 0:
                    r[(y, q)] = v - p
            if len(r) > len(best):
                best = r
        out[c] = best
    return out


def static_table(doc):
    """exports.html 원문에 종목별 표를 넣음 (스크립트 전에도, 검색 로봇에도 보이게). 화면의 표는 스크립트가 다시 그림"""
    p = "docs/exports.html"
    s = open(p, encoding="utf-8").read()
    S = {(r[1], r[0]): r[2] for r in doc["rows"]}
    pr = {x["id"]: x["en"] for x in doc["meta"]["products"]}
    a = doc["meta"]["asof"]
    f = lambda v: "-" if v is None else f"{v * 100:.2f}%"
    tr = ""
    for i, c in enumerate(doc["cos"], 1):
        v, o = S.get((c["p"], a)), S.get((c["p"], a - 100))
        tr += (f'<tr><td>{i}</td><td><a href="stock/{c["t"]}/">{c["t"]}</a></td><td>{html.escape(c["en"])}</td><td>{html.escape(pr[c["p"]])}</td>'
               f'<td>{f"{v / 1e6:,.1f}" if v else "-"}</td><td>{f(v / o - 1 if v and o else None)}</td><td>{c["r"]:.2f}</td></tr>')
    t = (f'<table class="gt"><thead><tr><th>No.</th><th>Ticker</th><th>Company</th><th>Export Item</th><th>Exports {a // 100}-{a % 100:02d} ($M)</th><th>YoY</th><th>Correlation</th></tr></thead><tbody>{tr}</tbody></table>')
    n = re.sub(r"<!--co-->.*?<!--/co-->", lambda m: f"<!--co-->{t}<!--/co-->", s, flags=re.S)
    if n != s:
        open(p, "w", encoding="utf-8").write(n)


def main():
    maps = load("exports_companies.json")["items"]
    raw = load("exports_cache/hs.json", {})
    mon = load("docs/exports_monthly.json")["meta"]
    sc = load("docs/screener.json")
    rows = {r["t"]: r for r in (dict(zip(sc["meta"]["fields"], a)) if isinstance(a, list) else a for a in sc["rows"])}
    corp = {v["stock"]: k for k, v in load(f"{C}/corps.json").items() if v.get("stock")}
    rev = revenue()
    ser = {}
    for d in maps:
        s = {}
        for q, yms in raw.items():
            for ym, codes in yms.items():
                v = [x[0] or 0 for c, x in codes.items() if c.startswith(tuple(d["hs"])) and int(ym) >= 201601]
                if v:
                    s[int(ym)] = s.get(int(ym), 0) + sum(v)
        ser[d["id"]] = s
    cos, drop = [], []
    for d in maps:
        s = ser[d["id"]]
        qe = {}
        for y in range(2016, dt.date.today().year + 1):
            for q in range(1, 5):
                ms = [y * 100 + m for m in range(q * 3 - 2, q * 3 + 1)]
                if all(m in s for m in ms):
                    qe[(y, q)] = sum(s[m] for m in ms)
        for co in d["co"]:
            t = co["t"]
            r = rev.get(corp.get(t), {})
            ks = sorted(k for k in r if k in qe)
            a, b = [qe[k] for k in ks], [r[k] for k in ks]
            ky = [k for k in ks if (k[0] - 1, k[1]) in r and (k[0] - 1, k[1]) in qe]
            ry = corr([qe[k] / qe[(k[0] - 1, k[1])] for k in ky], [r[k] / r[(k[0] - 1, k[1])] for k in ky])
            rl = corr(a, b)
            ok = rl is not None and ry is not None and len(ks) >= MIN_Q and rl >= MIN_R and ry >= MIN_RY and t in rows
            (cos if ok else drop).append({"t": t, "p": d["id"], "r": rl and round(rl, 2), "ry": ry and round(ry, 2), "n": len(ks), "ny": len(ky),
                                          "q": [[f"{k[0]}Q{k[1]}", qe[k], round(r[k])] for k in ks]})
            if t in rows:
                (cos if ok else drop)[-1].update(en=rows[t]["name"], ko=rows[t].get("ko") or rows[t]["name"], x=rows[t]["x"])
    used = {c["p"] for c in cos}
    cos.sort(key=lambda c: -(rows[c["t"]].get("mcap") or 0))
    doc = {"meta": {"schema": 1, "source": "Korea Customs Service exports by HS code (data.go.kr), DART quarterly revenue", "unit": "usd", "asof": mon["asof"],
                    "tested": len(cos) + len(drop), "max_n": max(c["n"] for c in cos), "rule": {"r": MIN_R, "ry": MIN_RY, "n": MIN_Q},
                    "products": [{"id": d["id"], "ko": d["ko"], "en": d["en"], "hs": d["hs"]} for d in maps if d["id"] in used]},
           "cos": cos, "rows": [[ym, i, v] for i in sorted(used) for ym, v in sorted(ser[i].items()) if ym <= mon["asof"]]}
    json.dump(doc, open("docs/exports_co.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    static_table(doc)
    print(f"[export_co] 공개 {len(cos)}종목, 기준 미달 {len(drop)}종목")
    for c in cos:
        print("  O", c["t"], c.get("en"), c["p"], c["r"], c["ry"], c["n"], c["ny"])
    for c in drop:
        print("  X", c["t"], c.get("en"), c["p"], c["r"], c["ry"], c["n"], c["ny"])


if __name__ == "__main__":
    main()
