"""fetch_exports_company.py - 기업별 월간 수출 추정 (수출통계 2단계)

원자료 (모두 공식 공공 원천)
  관세청 15134343 시군구별 품목별 수출입실적: 시도 x HS6 요청 1회 = 시군구별 월간 수출 (천 달러). 수출은 제조장소 기준
  DART 사업보고서: 생산 및 설비(공장 소재지), 주요 제품 글 (exports_cache/biz_sites.json), 지역별 매출 (screener_cache/biz_seg.json)
  관세청 HS부호와 HSK별 성질 분류 파일 (data.go.kr 15049722, 15049720 -> exports_cache/hs6_names.json)

계산
  1. 공장 시군구: 생산 및 설비 글에서 시도와 시군구 이름을 찾음 (exports_company_sgg.json 코드표). 공장을 못 찾으면 본사 주소 (등급 최대 C)
  2. HS6 후보: 주요 제품 글에 exports_hs_rules.RULES를 적용
  3. 셀 = (시도, 시군구, HS6). 셀의 최근 12개월 합이 회사 연간 매출(달러 환산)의 1%~150%인 HS6만 채택
  4. 같은 셀에 여러 회사가 채택되면 셀 금액을 회사 매출 비율로 천 달러 단위로 나눔 (최대 나머지 방식, 합 = 셀 금액)
  5. 등급 A/B/C (아래 grade), 포착률 = 추정 12개월 합 x 기간 평균 원/달러 / 연간 매출

출력
  exports_cache/sigungu_hs6.json   (시도|HS6) 월별 시군구 원자료 [시군구, 천 달러, 건수]
  exports_company_map.json          전수 매핑 테이블 (active, excluded와 사유)
  docs/exports_company.json         공개용 (active만), usd = 천 달러 x 1000

0 과 결측: 확정월(asof) 이하의 달은 전국 자료가 공표된 달이다. 그 달 응답에 어떤 시군구 행이 없으면 그 시군구의 그 HS6 수출이 없던 달(0)로 본다.
진행 중인 달과 확정 전 달은 쓰지 않는다. 값을 추정해 채우지 않는다.
"""
from build_stocks import SIDO_EN, sgg_en
import datetime as dt
import json
import math
import os
import re
import sys
import time

import exports_api as A
from exports_hs_rules import RULES

KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)
MAX_CALLS = int(os.environ.get("MAX_CALLS", "8500"))
FORCE = bool(os.environ.get("FORCE"))
REFORM = 202607                      # 2026-07-01 광주(29), 전남(46) -> 전남광주통합특별시(12)
OLD_OF = {"12": ["29", "46"]}
MAX_HS_PER_CO = 8


def log(*a):
    print("[exports_co]", *a, flush=True)


def load(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def ym_add(ym, n):
    y, m = divmod(ym // 100 * 12 + ym % 100 - 1 + n, 12)
    return y * 100 + m + 1


def months(a, b):
    out, m = [], a
    while m <= b:
        out.append(m)
        m = ym_add(m, 1)
    return out


# ── 1. 공장 시군구 찾기 ─────────────────────────────────────────
SGG = load("exports_company_sgg.json", {})
SIDO_NAMES = {cd: v["names"] for cd, v in (SGG.get("sido") or {}).items()}
# 시군구 이름만으로 찾지 않는 이름 (일반 낱말과 같거나 여러 시도에 같은 이름이 있는 것)
STEM_BLOCK = {"양산", "광주", "고성", "음성", "진도", "영광", "보은", "중구", "동구", "서구", "남구", "북구", "강서", "강남", "강동", "강북", "화성시", "성주", "부여", "청양"}
# 산업단지 이름 -> (시도, 시군구)
ESTATES = {"반월": ("41", "안산시"), "시화": ("41", "시흥시"), "오창": ("43", "청주시"), "오송": ("43", "청주시"), "대산": ("44", "서산시"), "온산": ("31", "울주군"),
           "녹산": ("26", "강서구"), "남동공단": ("28", "남동구"), "남동산단": ("28", "남동구"), "남동국가": ("28", "남동구"), "명지": ("26", "강서구"), "송도": ("28", "연수구"),
           "탕정": ("44", "아산시"), "기흥": ("41", "용인시"), "판교": ("41", "성남시"), "동탄": ("41", "화성시"), "여수산단": ("12", "여수시"), "여수국가": ("12", "여수시"),
           "광양제철": ("12", "광양시"), "포항제철": ("47", "포항시"), "창원국가": ("48", "창원시"), "마산자유": ("48", "창원시"), "구미국가": ("47", "구미시"), "울산미포": ("31", "*"),
           "대불": ("12", "영암군"), "석문": ("44", "당진시"), "성서산단": ("27", "달서구"), "성서공단": ("27", "달서구"), "달성산단": ("27", "달성군"), "테크노폴리스": ("27", "달성군")}
SUFFIX = r"(?:공장|사업장|캠퍼스|산업단지|산단|공단|사업소|제조소|생산기지|생산공장|플랜트|단지|센터|제[0-9]?공장)"


def sgg_lists():
    """시도 코드 -> 시군구 이름 목록. 광주, 전남은 현재 코드 12로 묶고 옛 코드는 수집 계획에서 씀"""
    cur = {}
    for cd, v in (SGG.get("sgg") or {}).items():
        if cd in ("29", "46", "28_old"):
            continue
        cur[cd] = v["names"]
    old = {cd: (SGG.get("sgg") or {}).get(cd, {}).get("names", []) for cd in ("29", "46", "28_old")}
    return cur, old


CUR, OLD = sgg_lists()


def stem(n):
    return re.sub(r"(시|군|구)$", "", n)


def _pats():
    """(정규식, 시도, 시군구, 방식) 목록"""
    out = []
    all_names = {}
    for cd, names in list(CUR.items()) + [("29", OLD.get("29", [])), ("46", OLD.get("46", []))]:
        for n in names:
            all_names.setdefault(n, set()).add(cd)
    for cd, names in CUR.items():
        al = SIDO_NAMES.get(cd, [])
        if not names:                     # 세종: 시군구가 없어 시도 전체가 한 셀
            out.append((re.compile("|".join(re.escape(a) for a in sorted(al, key=len, reverse=True))), cd, "*", "sido"))
            continue
        if cd == "12":
            al = al + SIDO_NAMES.get("29", []) + SIDO_NAMES.get("46", []) + ["광주시", "전라남도", "전남"]
        sido_rx = "|".join(re.escape(a) for a in sorted(set(al), key=len, reverse=True))
        for n in names:
            parts = n.split()
            last = parts[-1]
            s = stem(last)
            # 시도 + 시군구 (가장 확실)
            out.append((re.compile(rf"(?:{sido_rx})\s*{re.escape(last)}"), cd, n, "sido+sgg"))
            if len(s) >= 2:
                out.append((re.compile(rf"(?:{sido_rx})\s*{re.escape(s)}(?![가-힣])"), cd, n, "sido+sgg"))
            # 시군구 전체 이름 (시, 군만, 전국에 하나뿐인 이름)
            if last.endswith(("시", "군")) and len(all_names.get(n, ())) == 1 and last not in STEM_BLOCK and len(s) >= 2:
                out.append((re.compile(rf"(?<![가-힣]){re.escape(last)}(?![가-힣])"), cd, n, "sgg"))
                if s not in STEM_BLOCK:
                    out.append((re.compile(rf"(?<![가-힣]){re.escape(s)}\s*{SUFFIX}"), cd, n, "stem+site"))
    for k, (cd, n) in ESTATES.items():
        out.append((re.compile(re.escape(k)), cd, n, "estate"))
    return out


PATS = _pats() if CUR else []


def find_sites(text):
    """글에서 (시도, 시군구) 목록. 같은 곳은 한 번만, 시군구를 모르는 시도 단위('*')는 빼지 않고 표시"""
    found = {}
    for rx, cd, n, how in PATS:
        m = rx.search(text or "")
        if m and (cd, n) not in found:
            found[(cd, n)] = {"sido_cd": cd, "sgg": n, "how": how, "at": m.group(0)[:30]}
    # 시군구를 아는 곳이 있으면 같은 시도의 '*'는 버림
    known = {cd for (cd, n) in found if n != "*"}
    return [v for (cd, n), v in found.items() if not (n == "*" and cd in known)]


# ── 2. HS6 후보 ────────────────────────────────────────────────
from exports_hs_rules import bounded
RX = [(rid, re.compile(bounded(rx), re.I), hs, ko, en) for rid, rx, hs, ko, en in RULES]


def hs_candidates(prod, text):
    score = []
    # 제품 표(prod)에 한 번은 나오거나, 사업 개요 본문에 두 번 이상 나와야 함.
    # 본문에 한 번 스친 말은 고객사나 용도(자동차, 선박, 제동 등)인 경우가 많아 제외.
    for rid, rx, hs, ko, en in RX:
        np_, nt = len(rx.findall(prod or "")), len(rx.findall((text or "")[:1500]))
        if not np_ and nt < 2:
            continue
        n = 2 * np_ + nt
        if n:
            score.append((n, rid, hs, ko, en))
    score.sort(key=lambda x: -x[0])
    out, seen = [], set()
    for n, rid, hs, ko, en in score[:4]:
        for h in hs:
            if h not in seen and len(out) < MAX_HS_PER_CO:
                seen.add(h)
                out.append({"hs6": h, "rule": rid, "ko": ko, "en": en, "hits": n})
    return out


# ── 3. 수집 ───────────────────────────────────────────────────
def fetch_pair(cache, sido, hs6, wins, asof):
    """(시도, HS6)의 창들을 받아 캐시에 넣음. 받은 달은 통째로 바꾸고 받지 못한 옛 달은 그대로"""
    key = f"{sido}|{hs6}"
    ent = cache.setdefault(key, {"m": {}})
    for a, b in wins:
        rows = A.call(A.SGG_HS, strtYymm=str(a), endYymm=str(b), HsSgn=hs6, sidoCd=sido)
        got = {}
        for r in rows:
            ym = A.ym_int(r.get("priodTitle"))
            if ym is None or ym > asof:
                continue                      # 총계 행, 확정 전 달
            name = (r.get("sggNm") or "").strip()
            got.setdefault(str(ym), []).append([name, A.kusd(r.get("expUsdAmt")) or 0, int((r.get("expCnt") or "0").replace(",", "") or 0)])
        for ym in months(a, min(b, asof)):
            ent["m"][str(ym)] = got.get(str(ym), [])      # 창 안의 확정월에 행이 없으면 그 시도 수출 없음
    ent["asof"] = asof


def strip_sido(full, cd):
    s = full.strip()
    names = SIDO_NAMES.get(cd, []) + (SIDO_NAMES.get("29", []) + SIDO_NAMES.get("46", []) if cd == "12" else [])
    for a in sorted(names, key=len, reverse=True):
        if s.startswith(a):
            return s[len(a):].strip()
    return s.split(" ", 1)[1].strip() if " " in s else s


def cell_series(cache, site, hs6, mlist):
    """셀(시도, 시군구, HS6)의 월별 (천 달러, 건수). 2026-07 전은 옛 코드(광주 29, 전남 46)에서 같은 시군구 이름으로 찾음"""
    cd, n = site["sido_cd"], site["sgg"]
    out = {}
    for ym in mlist:
        codes = OLD_OF.get(cd, [cd]) if ym < REFORM and cd in OLD_OF else [cd]
        tot, cnt, seen = 0, 0, False
        for c in codes:
            ent = (cache.get(f"{c}|{hs6}") or {}).get("m", {})
            if str(ym) not in ent:
                continue
            seen = True
            for name, k, ct in ent[str(ym)]:
                b = strip_sido(name, c)
                if n == "*" or b == n:
                    tot += k
                    cnt += ct
        out[ym] = (tot, cnt) if seen else None
    return out


# ── 4. 등급 ───────────────────────────────────────────────────
def grade(c):
    """A 단독, 과점: 직접 수출 공시, 공시 수출 / 셀 12개월 >= 0.5, 셀 공유 기업 2곳 이하(공유 없음), 포착률 <= 1.2, 6개월 포착률 변동계수 < 0.35, 공장 근거
       B 주요: 셀 공유 4곳 이하, 추정이 셀 12개월의 15% 이상 또는 공시 비율 >= 0.15, 포착률 <= 1.5, 공장 근거
       C 참고: 그 밖. 공시 수출의 1.5배를 넘거나 셀 12개월이 매출의 1.5배를 넘으면 C"""
    r = []
    cap, imp, nm, cv = c["capture_ratio"], c.get("implied_share"), c["n_mapped"], c.get("cv6")
    fac = c["site_basis"] == "factory"
    over_disc = c.get("disclosed_usd") and c["ttm_usd"] > 1.5 * c["disclosed_usd"]
    big_cell = c["cell_ttm_usd"] > 1.5 * c["sales_usd"] if c.get("sales_usd") else False
    if (c["tier"] == "direct" and imp is not None and imp >= 0.5 and nm <= 2 and not c["shared_cell"] and cap is not None and cap <= 1.2
            and cv is not None and cv < 0.35 and fac and not over_disc and not big_cell):
        return "A", ["direct_export_disclosed", f"implied_share {imp:.2f}", f"n_mapped {nm}", f"capture {cap:.2f}", f"cv6 {cv:.2f}", "factory_site"]
    share_ok = c["ttm_usd"] >= 0.15 * c["cell_ttm_usd"] if c["cell_ttm_usd"] else False
    if nm <= 4 and (share_ok or (imp is not None and imp >= 0.15)) and cap is not None and cap <= 1.5 and fac and not over_disc and not big_cell:
        r = [f"n_mapped {nm}", f"cell_share {c['ttm_usd'] / c['cell_ttm_usd']:.2f}" if c["cell_ttm_usd"] else "", f"capture {cap:.2f}", "factory_site"]
        if c["shared_cell"]:
            r.append("shared_cell")
        return "B", [x for x in r if x]
    why = []
    if not fac:
        why.append("hq_address_only")
    if c["shared_cell"]:
        why.append("shared_cell")
    if nm > 4:
        why.append(f"n_mapped {nm}")
    if over_disc:
        why.append("above_1.5x_disclosed_exports")
    if big_cell:
        why.append("cell_above_1.5x_revenue")
    if cap is not None and cap > 1.5:
        why.append(f"capture {cap:.2f}")
    if not share_ok and not (imp is not None and imp >= 0.15):
        why.append("small_share_of_cell")
    return "C", why or ["reference_only"]


def alloc(total, weights):
    """천 달러 정수 total을 가중치 비율로 나눔 (최대 나머지 방식, 합 = total)"""
    s = sum(weights)
    if total <= 0 or s <= 0:
        return [0] * len(weights)
    raw = [total * w / s for w in weights]
    base = [int(math.floor(x)) for x in raw]
    rest = total - sum(base)
    for i in sorted(range(len(raw)), key=lambda i: -(raw[i] - base[i]))[:rest]:
        base[i] += 1
    return base


def plan(sites, hs6s, start, asof):
    """수집 계획: 광주, 전남(현재 코드 12) 사업장은 2026-06까지 옛 코드 29, 46, 2026-07부터 12"""
    out = []
    for s in sites:
        for h in hs6s:
            if s["sido_cd"] in OLD_OF:
                out += [{"sido_cd": o, "sgg": s["sgg"], "hs6": h, "from": start, "to": REFORM - 1} for o in OLD_OF[s["sido_cd"]]]
                out.append({"sido_cd": s["sido_cd"], "sgg": s["sgg"], "hs6": h, "from": REFORM, "to": asof})
            else:
                out.append({"sido_cd": s["sido_cd"], "sgg": s["sgg"], "hs6": h, "from": start, "to": asof})
    return out


def fx_avg(a, b):
    """docs/market.json 원/달러 종가의 기간 평균 (a~b 월). 자료가 기간을 다 덮지 못하면 None"""
    m = load("docs/market.json", {})
    s = (m.get("daily_long") or {}).get("USD/KRW") or (m.get("daily") or {}).get("USD/KRW")
    if not s:
        return None
    vals = []
    first = None
    for t, c in zip(s["t"], s["c"]):
        d = dt.datetime.fromtimestamp(t, KST)
        ym = d.year * 100 + d.month
        first = ym if first is None else min(first, ym)
        if a <= ym <= b and c:
            vals.append(c)
    if not vals or first is None or first > a:
        return None
    return sum(vals) / len(vals)


def main():
    mon = load("docs/exports_monthly.json")["meta"]
    asof = mon["asof"]
    # 매 실행 다시 계산한다. API는 이번 확정월 자료가 캐시에 없는 (시도, HS6) 쌍만 부른다 (FORCE면 전부, 정정 반영)
    if not A.KEY:
        sys.exit("DATA_GO_KR_KEY 없음")
    start = ym_add(asof, -23)
    mlist = months(start, asof)
    wins = [(start, ym_add(start, 11)), (ym_add(start, 12), asof)]
    ttm = mlist[-12:]

    sc = load("docs/screener.json")
    F = sc["meta"]["fields"]
    rows = {r[0]: dict(zip(F, r)) for r in sc["rows"]}
    sites_raw = load("exports_cache/biz_sites.json", {})
    seg = load("screener_cache/biz_seg.json", {})
    text = load("screener_cache/biz_text.json", {})
    H = load("exports_cache/hs6_names.json", {})
    tax = load("exports_taxonomy.json", {})
    nat2ind = {c: d["id"] for d in tax.get("industries", []) for c in d["codes"]}
    fx = fx_avg(ttm[0], ttm[-1])
    log(f"확정월 {asof}, 창 {wins}, 원/달러 평균 {fx}")

    # 후보 만들기
    cand, excluded = {}, []
    for t, v in sorted(sites_raw.items()):
        r = rows.get(t)
        if not r:
            continue
        # 서울 주소는 본사나 영업소인 경우가 대부분 (한세예스24홀딩스: 서울시 강남구가 공장으로 잡혀 강남구 자동차 부품 수출 전체가 붙음).
        # 서울은 찾은 글에 공장, 제조, 생산이 있을 때만 사업장으로 씀
        fac = [f_ for f_ in find_sites(v.get("fac")) if f_["sido_cd"] != "11" or re.search(r"공장|제조|생산|플랜트", f_.get("at") or "")]
        basis = "factory"
        if not fac:
            fac = find_sites(v.get("adres"))
            basis = "hq"
        hs = [h for h in hs_candidates(v.get("prod"), text.get(t)) if h["hs6"] in H]
        if not fac:
            excluded.append({"code": t, "name": r["ko"], "reason": "site_not_found"})
            continue
        if not hs:
            excluded.append({"code": t, "name": r["ko"], "reason": "hs6_not_matched"})
            continue
        if not r.get("sales") or r["sales"] <= 0:
            excluded.append({"code": t, "name": r["ko"], "reason": "no_revenue"})
            continue
        cand[t] = {"sites": fac, "basis": basis, "hs": hs, "rcept": v.get("rcept"), "fy": v.get("fy")}
    pairs = set()
    for t, c in cand.items():
        for s in c["sites"]:
            for h in c["hs"]:
                pairs.add((s["sido_cd"], h["hs6"]))
                if s["sido_cd"] in OLD_OF and start < REFORM:
                    for oc in OLD_OF[s["sido_cd"]]:
                        pairs.add((oc, h["hs6"]))
    log(f"후보 {len(cand)}곳, 제외 {len(excluded)}곳, (시도, HS6) 쌍 {len(pairs)}개")

    cache = load("exports_cache/sigungu_hs6.json", {}) or {}
    todo = [p for p in sorted(pairs) if FORCE or (cache.get(f"{p[0]}|{p[1]}") or {}).get("asof") != asof]
    t0 = time.time()
    done = [0]
    def wins_for(sido):
        if sido in ("29", "46"):
            return [(a, min(b, REFORM - 1)) for a, b in wins if a < REFORM]
        if sido == "12":
            return [(max(a, REFORM), b) for a, b in wins if b >= REFORM]
        return wins
    budget = sum(len(wins_for(p[0])) for p in todo)
    if A.CALLS["n"] + budget > MAX_CALLS:
        keep, n = [], A.CALLS["n"]
        for p in todo:
            if n + len(wins_for(p[0])) > MAX_CALLS:
                break
            keep.append(p)
            n += len(wins_for(p[0]))
        log(f"호출 상한 {MAX_CALLS}: 이번에 {len(keep)}쌍, 남은 {len(todo) - len(keep)}쌍은 다음 실행")
        todo = keep
    stop, fails = [], []
    def job(p):
        if stop:
            return
        try:
            fetch_pair(cache, p[0], p[1], wins_for(p[0]), asof)
        except A.ApiError as e:
            log("수집 실패", e)
            if "게이트웨이" in str(e):
                stop.append(str(e))          # 한도 초과 등: 남은 쌍은 다음 실행
            fails.append(1)
            if len(fails) >= 6:
                stop.append("연결 실패가 이어짐")   # 서버 장애: 남은 쌍은 다음 실행 (받은 캐시는 저장)
            return
        fails.clear()
        done[0] += 1
        if done[0] % 300 == 0:
            log(f"{done[0]}/{len(todo)} 쌍, 호출 {A.CALLS['n']}, {time.time() - t0:.0f}초")
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(job, todo))
    done = done[0]
    json.dump(cache, open("exports_cache/sigungu_hs6.json", "w"), separators=(",", ":"), sort_keys=True)
    missing = [p for p in pairs if (cache.get(f"{p[0]}|{p[1]}") or {}).get("asof") != asof]
    log(f"수집 {done}쌍, 호출 {A.CALLS['n']}회, 이번 확정월 자료 없는 쌍 {len(missing)}개")

    # 셀 계산, HS6 채택
    sales_usd = {t: rows[t]["sales"] / fx if fx else None for t in cand}
    picked = {}
    for t, c in cand.items():
        if any((s["sido_cd"], h["hs6"]) in set(missing) for s in c["sites"] for h in c["hs"]):
            excluded.append({"code": t, "name": rows[t]["ko"], "reason": "data_pending"})
            continue
        cells = []
        for h in c["hs"]:
            for s in c["sites"]:
                ser = cell_series(cache, s, h["hs6"], mlist)
                if any(v is None for v in ser.values()):
                    continue
                cttm = sum(ser[m][0] for m in ttm) * 1000
                cells.append({"key": f"{s['sido_cd']}|{s['sgg']}|{h['hs6']}", "site": s, "hs": h, "ser": ser, "ttm": cttm})
        su = sales_usd.get(t)
        keep = [x for x in cells if su and 0.01 * su <= x["ttm"] <= 1.5 * su]
        if not keep:
            why = "no_export_in_mapped_cells" if all(x["ttm"] == 0 for x in cells) else "cell_not_matching_revenue"
            excluded.append({"code": t, "name": rows[t]["ko"], "reason": why if cells else "no_cell_data"})
            continue
        picked[t] = keep

    # 공시 수출
    def disclosed(t):
        g = (seg.get(t) or {}).get("reg") or {}
        items = g.get("items") or []
        d = sum(v for k, v in items if re.search(r"수출|직수출", k) and not re.search(r"간접|내수", k))
        b = sum(v for k, v in items if re.search(r"해외|국외|미주|북미|남미|유럽|구주|아시아|중국|일본|미국|중동|아프리카|동남아|대만|베트남|인도", k))
        if d > 0:
            return "direct", d, g.get("total"), (seg.get(t) or {}).get("fy"), (seg.get(t) or {}).get("rcept")
        if b > 0:
            return "broad", b, g.get("total"), (seg.get(t) or {}).get("fy"), (seg.get(t) or {}).get("rcept")
        return "none", None, g.get("total"), None, None

    # 같은 셀을 여러 회사가 쓰면 매출 비율로 나눔. 나눈 뒤 포착률이 기준을 넘거나 0이 된 회사는 빼고 다시 나눔
    def allocate(act):
        users = {}
        for t in act:
            for x in picked[t]:
                users.setdefault(x["key"], []).append(t)
        comp_m = {t: {m: [0, 0] for m in mlist} for t in act}
        for key, ts in users.items():
            w = [rows[t]["sales"] for t in ts]
            ser = next(x["ser"] for x in picked[ts[0]] if x["key"] == key)
            for m in mlist:
                k, cnt = ser[m]
                for t, part in zip(ts, alloc(k, w)):
                    comp_m[t][m][0] += part
                    comp_m[t][m][1] += cnt
        return users, comp_m
    act = sorted(picked)
    for _ in range(6):
        users, comp_m = allocate(act)
        drop = []
        for t in act:
            ttm_k = sum(comp_m[t][m][0] for m in ttm)
            cap = ttm_k * 1000 / sales_usd[t] if sales_usd[t] else None
            tier = disclosed(t)[0]
            if ttm_k <= 0:
                drop.append((t, "zero_after_allocation"))
            elif cap is None or cap > 2.0:
                drop.append((t, "capture_above_2"))
            elif tier != "direct" and cap > 1.5:
                drop.append((t, "capture_above_1.5_without_direct_export_disclosure"))
        if not drop:
            break
        for t, why in drop:
            excluded.append({"code": t, "name": rows[t]["ko"], "reason": why})
        act = [t for t in act if t not in {d[0] for d in drop}]
    out_cos, out_rows, mapped = [], [], []
    for t in act:
        cl = picked[t]
        r = rows[t]
        ser = comp_m[t]
        vals = [ser[m][0] for m in mlist]
        ttm_k = sum(vals[-12:])
        tier, damt, dtot, dfy, drc = disclosed(t)
        disc_usd = damt / fx if (damt and fx) else None
        cell_ttm = sum(x["ttm"] for x in cl)
        su = sales_usd[t]
        cap = ttm_k * 1000 / su if su else None
        six = [sum(vals[i - 5:i + 1]) for i in range(len(vals) - 12, len(vals)) if i >= 5]
        mu = sum(six) / len(six) if six else 0
        cv6 = (math.sqrt(sum((x - mu) ** 2 for x in six) / len(six)) / mu) if mu else None
        n_mapped = max(len(users[x["key"]]) for x in cl)
        peers = sorted({u for x in cl for u in users[x["key"]] if u != t})
        c = {"code": t, "capture_ratio": cap, "implied_share": (disc_usd / cell_ttm if (tier == "direct" and disc_usd and cell_ttm) else None),
             "n_mapped": n_mapped, "shared_cell": n_mapped > 1, "cv6": cv6, "site_basis": cand[t]["basis"], "tier": tier,
             "disclosed_usd": disc_usd if tier == "direct" else None, "ttm_usd": ttm_k * 1000, "cell_ttm_usd": cell_ttm, "sales_usd": su}
        g, why = grade(c)
        latest, yago = vals[-1], vals[-13]
        s3, s3p = sum(vals[-3:]), sum(vals[-15:-12])
        hsl = {}
        for x in cl:
            hsl.setdefault(x["hs"]["hs6"], {"hs6": x["hs"]["hs6"], "item_ko": x["hs"]["ko"], "item_en": x["hs"]["en"],
                                            "nature": H[x["hs"]["hs6"]]["nat"]})
        sites_used = {}
        for x in cl:
            s = x["site"]
            sites_used.setdefault((s["sido_cd"], s["sgg"]), {"sido_cd": s["sido_cd"], "sido": SIDO_NAMES.get(s["sido_cd"], [""])[0], "sgg": s["sgg"],
                                                                "sido_en": SIDO_EN.get(s["sido_cd"], ""), "sgg_en": sgg_en(s["sgg"]), "evidence": s["at"][:20], "source": cand[t]["basis"]})
        ent = {
            "code": t, "name": r["ko"], "name_en": r["name"], "market": r["x"], "sector": r.get("sec"),
            "grade": g, "grade_reasons": why, "shared_cell": n_mapped > 1, "n_mapped": n_mapped, "peer_codes": peers[:12],
            "hs6": list(hsl.values()), "sites": list(sites_used.values()), "site_basis": cand[t]["basis"],
            "asof": asof, "latest_usd": latest * 1000, "yoy_pct": round((latest / yago - 1) * 100, 2) if yago else None,
            "ttm_usd": ttm_k * 1000, "yoy_3m_pct": round((s3 / s3p - 1) * 100, 2) if s3p else None,
            "capture_ratio": round(cap, 4), "capture_base": {"revenue_krw": r["sales"], "fs": r.get("fs"), "fx_avg": round(fx, 2)},
            "disclosed": {"type": tier, "fy": dfy, "share": round(damt / dtot, 4) if (damt and dtot) else None, "amount_krw": damt, "rcept": drc},
            "evidence": {"routes": "15134343", "rcept": cand[t]["rcept"]},
        }
        out_cos.append(ent)
        for m in mlist:
            out_rows.append([t, m, ser[m][0] * 1000, ser[m][1]])
        mapped.append({"code": t, "name": r["ko"], "status": "active", "grade": g, "grade_reasons": why, "sector": r.get("sec"), "dart_rcept": cand[t]["rcept"],
                       "hs6": [{"hs6": h["hs6"], "rule": h["rule"], "item": h["ko"], "hs_name": H[h["hs6"]]["n6"], "nature": H[h["hs6"]]["nat"]} for h in cand[t]["hs"]],
                       "hs6_used": sorted(hsl), "cells": sorted(x["key"] for x in cl), "sites": cand[t]["sites"], "site_basis": cand[t]["basis"],
                       "query_plan": plan(cand[t]["sites"], sorted(hsl), start, asof)})
    out_cos.sort(key=lambda c: -c["latest_usd"])
    order = {c["code"]: i for i, c in enumerate(out_cos)}
    out_rows.sort(key=lambda x: (order[x[0]], x[1]))
    gc = {g: sum(1 for c in out_cos if c["grade"] == g) for g in "ABC"}
    doc = {"meta": {
        "schema": 1, "updated": NOW.isoformat(timespec="minutes"),
        "sources": ["Korea Customs Service, data.go.kr 15134343 (exports by sigungu and HS6, thousand USD)", "DART OpenAPI business reports (plant locations, products, regional sales)",
                    "Korea Customs Service HS code files, data.go.kr 15049722 and 15049720"],
        "unit": "usd", "start": start, "asof": asof, "window_months": 24,
        "fx": {"source": "docs/market.json USD/KRW daily close", "avg_period": f"{ttm[0]}-{ttm[-1]}", "avg": round(fx, 2) if fx else None},
        "zero_rule": "a sigungu with no row in a published month had no exports of that HS6 that month",
        "allocation": "a cell (province, sigungu, HS6) used by several companies is split by annual revenue, in thousand dollars",
        "grades": [{"id": "A", "ko": "단독 또는 과점 (추정 신뢰 높음)", "en": "Sole or oligopoly (higher confidence)"},
                   {"id": "B", "ko": "주요 기업 (혼입 가능)", "en": "Major exporter (may be mixed)"},
                   {"id": "C", "ko": "참고 (혼입 가능성 큼)", "en": "Reference only (likely mixed)"}],
        "counts": gc, "fields": ["code", "ym", "usd", "cnt"]},
        "companies": out_cos, "rows": out_rows}
    with open("docs/exports_company.json", "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    mp = {"schema": 1, "updated": NOW.isoformat(timespec="minutes"),
          "basis": "관세청 15134343 + DART 사업보고서(생산 및 설비, 주요 제품, 지역별 매출) + HS부호, HSK 2026 파일",
          "sources": ["data.go.kr 15134343", "data.go.kr 15134344", "DART OpenAPI company.json, document.xml", "data.go.kr 15049722", "data.go.kr 15049720"],
          "rules": {"hs_rules": "exports_hs_rules.py", "cell_revenue_range": [0.01, 1.5], "capture_max": 2.0},
          "companies": sorted(mapped, key=lambda x: x["code"]), "excluded": sorted(excluded, key=lambda x: x["code"])}
    with open("exports_company_map.json", "w", encoding="utf-8") as f:
        json.dump(mp, f, ensure_ascii=False, indent=0)
    log(f"채택 {len(out_cos)}곳 (A {gc['A']}, B {gc['B']}, C {gc['C']}), 제외 {len(excluded)}곳, 행 {len(out_rows)}, 호출 {A.CALLS['n']}회")


if __name__ == "__main__":
    main()
