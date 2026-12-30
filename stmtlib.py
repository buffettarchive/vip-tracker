"""
stmtlib.py - DART 전체 재무제표 캐시(stmt_*.json)를 연간, 분기, TTM 표로 정리 (종목 페이지와 스크리너가 함께 씀)
값은 원 단위. 연간은 최근 사업보고서 값이 우선 (정정, 재작성 반영).
"""
import os, re, json

STMT = {}
SHS = {}
IS_K = ["rev", "cogs", "gp", "sga", "rnd", "op", "oth_inc", "oth_exp", "fin_inc", "fin_cost", "int_exp", "assoc", "pbt", "tax", "ni", "ni_own", "eps", "deps"]
BS_K = ["cash", "sti", "recv", "inv", "ca", "ppe", "intang", "nca", "assets", "pay", "std", "cltd", "cl", "bonds", "ltd", "ncl", "liab", "capstock", "re", "tsy", "eq_own", "nci", "eq"]
CF_K = ["cfo", "dep", "amort", "capex", "capex_i", "cfi", "div_paid", "buyback", "cff"]


def _load(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


RATE = {}      # 원화가 아닌 통화로 보고하는 회사: 고유번호 → 원 환산율 (두산밥캣, 아남전자 USD, 중국 기업 CNY, JTC JPY)


def load_rates(cache_dir="screener_cache", market="docs/market.json"):
    """주요계정 캐시(fin3)의 보고 통화와 홈 화면 환율(market.json)로 환산율 표를 만듦. DART 전체 재무제표 값은 보고 통화 그대로라
    원화 시가총액과 섞으면 P/E 13,315 같은 값이 나왔음 (두산밥캣은 미국 달러로 보고)"""
    try:
        q = json.load(open(market, encoding="utf-8")).get("quotes", {})
        fx = {"USD": (q.get("USD/KRW") or {}).get("price"), "CNY": (q.get("CNY/KRW") or {}).get("price"), "JPY": (q.get("JPY/KRW") or {}).get("price"), "EUR": (q.get("EUR/KRW") or {}).get("price")}
    except Exception:
        return
    for fn in sorted(os.listdir(cache_dir)):
        if not re.fullmatch(r"fin3_\d{4}_\d{5}\.json", fn):
            continue
        for c, v in (_load(os.path.join(cache_dir, fn)) or {}).items():
            for fs in ("CFS", "OFS"):
                cur = ((v or {}).get(fs) or {}).get("_cur") if isinstance(v, dict) else None
                if cur and cur != "KRW" and fx.get(cur):
                    RATE[c] = fx[cur]
                    break


def stmt_load(cache_dir="screener_cache"):
    for fn in os.listdir(cache_dir):
        m = re.fullmatch(r"stmt_(\d{4})_(\d{5})\.json", fn)
        if m:
            STMT[(int(m.group(1)), m.group(2))] = _load(os.path.join(cache_dir, fn))
        m = re.fullmatch(r"shs_(\d{4})_(\d{5})\.json", fn)
        if m:
            SHS[(int(m.group(1)), m.group(2))] = _load(os.path.join(cache_dir, fn))


def stmt_data(c, ft=None, shares=None):
    """재무제표 표와 Sankey, 막대 차트용 자료 (원 단위). 연간 최대 6개년, 분기 최대 8개 분기, TTM.
    DART 전체 재무제표(stmt) 캐시가 없으면 실적표(ft)의 주요 계정만으로 대신함"""
    rep = lambda y, rc: (((STMT.get((y, rc)) or {}).get(c) or {}).get("a") or {})
    ann = {}
    for (y, rc) in sorted((k for k in STMT if k[1] == "11011"), reverse=True):
        for k, v in rep(y, rc).items():
            for off in (0, 1, 2):
                if v[off] is not None:
                    ann.setdefault(y - off, {}).setdefault(k, v[off])
    q = {}
    years = sorted({y for (y, rc) in STMT})
    for y in years:
        r1, r2, r3, fa = rep(y, "11013"), rep(y, "11012"), rep(y, "11014"), rep(y, "11011")
        prev_cf = {}
        for qn, r in ((1, r1), (2, r2), (3, r3)):
            if not r:
                prev_cf = {}
                continue
            d = {}
            for k in IS_K:
                if r.get(k):
                    d[k] = r[k][0]
            for k in BS_K:
                if r.get(k):
                    d[k] = r[k][0]
            for k in CF_K:
                if r.get(k) and r[k][0] is not None:
                    cum = r[k][0]
                    if qn == 1:
                        d[k] = cum
                    elif k in prev_cf:
                        d[k] = cum - prev_cf[k]
            prev_cf = {k: r[k][0] for k in CF_K if r.get(k) and r[k][0] is not None}
            q[(y, qn)] = d
        if fa and r3:
            d = {}
            for k in IS_K:
                if fa.get(k) and fa[k][0] is not None and r3.get(k):
                    cum9 = r3[k][3] if r3[k][3] is not None else (r3[k][0] if k in ("eps", "deps") else None)
                    if cum9 is not None and k not in ("eps", "deps"):
                        d[k] = fa[k][0] - cum9
                    elif k in ("eps", "deps") and r3[k][3] is not None:
                        d[k] = fa[k][0] - r3[k][3]
            for k in BS_K:
                if fa.get(k) and fa[k][0] is not None:
                    d[k] = fa[k][0]
            for k in CF_K:
                if fa.get(k) and fa[k][0] is not None and r3.get(k) and r3[k][0] is not None:
                    d[k] = fa[k][0] - r3[k][0]
            q[(y, 4)] = d
    if not ann and ft:
        # 전체 재무제표를 아직 받지 못한 회사: 실적표의 연간 값
        for col in ft["cols"]:
            if col["kind"] != "y":
                continue
            d = col["d"]
            ann[int(col["label"][2:])] = {k2: d.get(k1) for k1, k2 in (("sales", "rev"), ("op", "op"), ("ni", "ni"), ("ni_own", "ni_own"), ("eps", "eps"),
                                                                       ("assets", "assets"), ("liab", "liab"), ("equity", "eq"), ("ca", "ca"), ("cl", "cl"),
                                                                       ("inv", "inv"), ("re", "re"), ("eq_own", "eq_own")) if d.get(k1) is not None}
    if not ann:
        return None
    shs = {}
    for y in range(min(ann) - 1, max(ann) + 2):
        for rc, qn in (("11011", 4), ("11014", 3), ("11012", 2), ("11013", 1)):
            sh = SHS.get((y, rc), {}).get(c) or ((shares(y, rc) if shares else {}) or {})
            if sh.get("issued"):
                shs[(y, qn)] = sh["issued"] - (sh.get("treasury") or 0)
    fye = "12"
    out = {"y": [], "q": [], "ttm": None}
    for y in sorted(ann, reverse=True)[:6]:
        out["y"].append({"p": f"FY {y}", "end": f"12/31/{y}", "v": {k: v for k, v in ann[y].items() if v is not None}, "shs": shs.get((y, 4))})
    qs = sorted(q, reverse=True)[:8]
    for (y, qn) in qs:
        end = {1: f"3/31/{y}", 2: f"6/30/{y}", 3: f"9/30/{y}", 4: f"12/31/{y}"}[qn]
        out["q"].append({"p": f"{qn}Q {y}", "end": end, "v": {k: v for k, v in q[(y, qn)].items() if v is not None}, "shs": shs.get((y, qn))})
    # TTM: 최근 4개 분기 합 (손익, 현금흐름), 최근 분기말 (재무상태)
    if len(qs) >= 4 and all((qs[i][0] * 4 + qs[i][1]) - (qs[i + 1][0] * 4 + qs[i + 1][1]) == 1 for i in range(3)):
        last4 = [q[k] for k in qs[:4]]
        t = {}
        for k in IS_K + CF_K:
            vals = [d.get(k) for d in last4]
            if all(v is not None for v in vals):
                t[k] = sum(vals)
        for k in BS_K:
            if last4[0].get(k) is not None:
                t[k] = last4[0][k]
        latest_annual_year = max(ann)
        if (qs[0][0], qs[0][1]) != (latest_annual_year, 4):
            out["ttm"] = {"p": "TTM", "end": "", "v": t, "shs": shs.get(qs[0])}
    if RATE.get(c):                      # 보고 통화를 원으로 환산 (금액과 주당이익 모두, 비율은 그대로)
        r_ = RATE[c]
        for part in out["y"] + out["q"] + ([out["ttm"]] if out["ttm"] else []):
            part["v"] = {k: (v * r_ if isinstance(v, (int, float)) else v) for k, v in part["v"].items()}
        out["fx"] = r_
    return out




def cagr(a, b, n):
    if a is None or b is None or a <= 0 or b <= 0 or n <= 0:
        return None
    return ((b / a) ** (1 / n) - 1) * 100


def growth(a, b):
    """b 대비 a 증가율(%). 기준이 0 이하면 계산하지 않음"""
    if a is None or b is None or b <= 0:
        return None
    return (a / b - 1) * 100


def metrics(c, mcap, shares=None):
    """스크리너용 재무 지표: TTM 기준 (TTM이 없으면 최근 사업연도)"""
    sd = stmt_data(c, None, shares)
    if not sd:
        return {}
    y = sd["y"]
    base = sd["ttm"]["v"] if sd.get("ttm") else (y[0]["v"] if y else {})
    last_bs = (sd["q"][0]["v"] if sd["q"] else (y[0]["v"] if y else {}))
    g = lambda d, k: d.get(k)
    out = {}
    cash = (g(last_bs, "cash") or 0) + (g(last_bs, "sti") or 0) if g(last_bs, "cash") is not None else None
    debt = sum(g(last_bs, k) or 0 for k in ("std", "cltd", "bonds", "ltd")) if any(g(last_bs, k) is not None for k in ("std", "cltd", "bonds", "ltd")) else None
    ltd = sum(g(last_bs, k) or 0 for k in ("bonds", "ltd")) if any(g(last_bs, k) is not None for k in ("bonds", "ltd")) else None
    eq = g(last_bs, "eq")
    rev, op, ni = g(base, "rev"), g(base, "op"), g(base, "ni")
    ebitda = op + (g(base, "dep") or 0) + (g(base, "amort") or 0) if op is not None and g(base, "dep") is not None else None
    fcf = g(base, "cfo") - abs(g(base, "capex") or 0) if g(base, "cfo") is not None else None
    if mcap:
        if cash and cash > 0:
            out["pc"] = mcap / cash
        if fcf and fcf > 0:
            out["pfcf"] = mcap / fcf
        if debt is not None and cash is not None:
            ev = mcap + debt - cash
            if ebitda:
                out["evebitda"] = ev / ebitda
            if rev:
                out["evsales"] = ev / rev
    if eq and eq > 0:
        if debt is not None:
            out["de"] = debt / eq
        if ltd is not None:
            out["ltde"] = ltd / eq
        if op is not None and debt is not None:
            ic = eq + debt - (cash or 0)
            if ic > 0:
                out["roic"] = op * 0.78 / ic * 100   # 세후 영업이익(법인세율 22% 가정) / 투하자본
    gb = base if (g(base, "gp") is not None or g(base, "cogs") is not None) else (y[0]["v"] if y else {})
    grev = g(gb, "rev")
    # 매출총이익률은 손익계산서에 매출총이익을 적은 회사만 (FnGuide, 네이버증권과 같이). 영업수익, 영업비용 한 줄로 적는 회사
    # (바이오, 금융)는 영업비용이 매출원가 계정에 잡혀 -438,151% 같은 값이 나왔음
    if grev and grev > 0 and g(gb, "gp") is not None:
        out["gm"] = g(gb, "gp") / grev * 100
    # Finviz의 EPS (ttm): 최근 4개 분기 기본주당이익 합, TTM이 없으면 최근 사업연도
    if g(base, "eps") is not None:
        out["eps_ttm"] = g(base, "eps")
    # 같은 기간 지배주주 순이익 (없으면 전체 순이익): EPS 부호 점검용 (build_screener가 쓰고 버림). 4분기 합 EPS가 없어도 넣음
    nio = g(base, "ni_own") if g(base, "ni_own") is not None else g(base, "ni")
    if nio is not None:
        out["ni_ttm_chk"] = nio
    ys = [x["v"] for x in y]
    if len(ys) >= 4:
        out["s3"] = cagr(ys[3].get("rev"), ys[0].get("rev"), 3)
        out["eps3"] = cagr(ys[3].get("eps"), ys[0].get("eps"), 3)
    if len(ys) >= 6:
        out["s5"] = cagr(ys[5].get("rev"), ys[0].get("rev"), 5)
        out["eps5"] = cagr(ys[5].get("eps"), ys[0].get("eps"), 5)
    q = sd["q"]
    if len(q) >= 5:
        out["epsq"] = growth(q[0]["v"].get("eps"), q[4]["v"].get("eps"))
    if sd.get("ttm") and len(q) < 8:
        # 8개 분기가 없어도 보고서의 전년 동기 누적 열로 직전 TTM을 만듦:
        # TTM = 올해 n분기 누적 + 지난해 연간 - 지난해 n분기 누적, 직전 TTM = 지난해 n분기 누적 + 재작년 연간 - 재작년 n분기 누적
        p0 = (q[0].get("p") or "") if q else ""
        m = re.fullmatch(r"([1-3])Q (\d{4})", p0)
        if m:
            n, Y = int(m.group(1)), int(m.group(2))
            rc = {1: "11013", 2: "11012", 3: "11014"}[n]
            rep = lambda y, r: (((STMT.get((y, r)) or {}).get(c) or {}).get("a") or {})
            cur, last = rep(Y, rc), rep(Y - 1, rc)
            fy1, fy2 = rep(Y - 1, "11011"), rep(Y, "11011")
            def cum(row, prior):
                if not row:
                    return None
                if n == 1:
                    return row[4] if prior else row[0]
                return row[5] if prior else row[3]
            def ttm_pair(k):
                a1 = (fy1.get(k) or [None])[0]                    # 지난해 연간
                a2 = (fy1.get(k) or [None, None])[1]              # 재작년 연간 (지난해 사업보고서의 전기 열)
                c0, c1 = cum(cur.get(k), False), cum(cur.get(k), True)
                c2 = cum(last.get(k), True)
                now = c0 + a1 - c1 if None not in (c0, a1, c1) else None
                prev = c1 + a2 - c2 if None not in (c1, a2, c2) else None
                return now, prev
            for k, key in (("rev", "stt"), ("eps", "epst")):
                now, prev = ttm_pair(k)
                g_ = growth(now, prev)
                if g_ is not None:
                    out[key] = g_
    if sd.get("ttm") and len(q) >= 8:
        prev = {}
        for k in ("rev", "eps"):
            vals = [x["v"].get(k) for x in q[4:8]]
            prev[k] = sum(vals) if all(v is not None for v in vals) else None
        out["stt"] = growth(base.get("rev"), prev["rev"])
        out["epst"] = growth(base.get("eps"), prev["eps"])
    return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in out.items() if v is not None}


def mask(sd, bad):
    """교차 대조(xcheck)에서 어긋난 값은 원인을 고칠 때까지 비움. bad: [[YYYYMM, 항목, DART, 네이버], ...]
    TTM은 그 분기를 포함하면 같은 항목을 비움"""
    if not sd or not bad:
        return sd
    for key, k, *_ in bad:
        y, mm = int(key[:4]), int(key[4:6])
        for p in sd["y"]:
            if p["p"] == f"FY {y}" and mm == 12:
                p["v"].pop(k, None)
        qn = mm // 3
        for i, p in enumerate(sd["q"]):
            if p["p"] == f"{qn}Q {y}":
                p["v"].pop(k, None)
                if sd.get("ttm") and i < 4:
                    sd["ttm"]["v"].pop(k, None)
    return sd
