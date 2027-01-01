"""fetch_exports.py - 관세청 수출통계 (data.go.kr 공공 API 원자료만)

  A  수출 주요품목별 10일 단위 잠정치 (15157908): 전체와 10대 품목, 1~10일, 1~20일, 월간 누적, 천 달러, 2016-01부터
  B1 성질별 수출입실적 (15102109): 성질 코드별 월간 수출, 달러, 2010-01부터. 업종은 exports_taxonomy.json의 성질 코드 합
  B2 품목별 수출입실적: HS 코드별 월간 수출, 달러, 2010-01부터. 품목은 exports_taxonomy.json의 hs_products (업종과 겹침)
  C  수출입총괄 (15102108): 월간 총수출, 달러. 검증용 (진행 중인 달 값도 주므로 지난 달까지만 씀)

출력
  docs/exports_prov.json      A 원자료 (천 달러)
  docs/exports_monthly.json   업종 월별 (달러, 중량 kg)
  docs/exports_hs.json        HS 품목 월별 (달러, 중량 kg)
  exports_cache/hs.json       B2 HS 10자리별 원자료 (hs_products에 걸리는 코드만)
  exports_cache/nature.json   B1 성질 코드별 원자료 (업종 정의를 바꿔도 다시 받지 않게)
  exports_cache/total_c.json  C 월간 총수출 (검증용)
  exports_cache/prov_seen.json  A 각 구간을 처음 받은 날 (공표일 필드가 API에 없어 우리가 처음 본 날로 기록)

사용: python fetch_exports.py [--backfill]   환경 변수 DATA_GO_KR_KEY (디코딩 키)
값을 추정, 보간하거나 0으로 채우지 않는다. 없는 값은 행을 쓰지 않는다.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET

import requests

KEY = os.environ.get("DATA_GO_KR_KEY", "")
BASE = "https://apis.data.go.kr/1220000"
KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)
CUR = NOW.year * 100 + NOW.month                     # 진행 중인 달: B1, C에서 쓰지 않음
START_A, START_B = 201601, 201001
MAX_CALLS = 1200
S = requests.Session()
CALLS = [0]
TAX = json.load(open("exports_taxonomy.json", encoding="utf-8"))
COS = json.load(open("exports_companies.json", encoding="utf-8"))["items"]   # 종목과 HS 품목 연결
START_CO = 201001                                   # 종목 연결에만 쓰는 HS도 B2 첫 달(2010-01)부터 전체
os.makedirs("exports_cache", exist_ok=True)


def log(*a):
    print("[exports]", *a, flush=True)


def load(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def save_if_changed(path, obj, ignore=("updated",)):
    """내용(갱신 시각 제외)이 같으면 쓰지 않음. 바뀌었으면 True"""
    old = load(path, None)
    strip = lambda o: {**o, "meta": {k: v for k, v in o["meta"].items() if k not in ignore}} if isinstance(o, dict) and "meta" in o else o
    if old is not None and strip(old) == strip(obj):
        return False
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    return True


def num(s):
    s = (s or "").replace(",", "").strip()
    return int(float(s)) if s not in ("", "-") else None


def call(path, **params):
    if CALLS[0] >= MAX_CALLS:
        raise SystemExit(f"호출 상한 {MAX_CALLS}회 도달")
    for attempt in range(5):                 # data.go.kr 연결 시간 초과가 잦아 간격을 늘려 5회
        CALLS[0] += 1
        time.sleep(0.25)
        try:
            r = S.get(f"{BASE}/{path}", params={"serviceKey": KEY, **params}, timeout=(20, 90))
            root = ET.fromstring(r.text)
        except Exception as e:
            log("요청 실패", path, params, type(e).__name__)
            time.sleep(min(60, 15 * (attempt + 1)))
            continue
        if root.tag == "OpenAPI_ServiceResponse":
            raise SystemExit(f"게이트웨이 오류 {root.findtext('.//returnReasonCode')} {root.findtext('.//returnAuthMsg')}")
        code = root.findtext(".//resultCode")
        if code != "00":
            raise SystemExit(f"API 오류 {path} {params}: {code} {root.findtext('.//resultMsg')}")
        return [{c.tag: (c.text or "").strip() for c in it} for it in root.iter("item")]
    raise SystemExit(f"5회 실패 {path} {params}")


def ym_add(ym, n):
    y, m = divmod(ym // 100 * 12 + ym % 100 - 1 + n, 12)
    return y * 100 + m + 1


def windows(start, end, months):
    """[start, end] 구간을 months개월 이하 창으로"""
    out, s = [], start
    while s <= end:
        e = min(ym_add(s, months - 1), end)
        out.append((s, e))
        s = ym_add(e, 1)
    return out


# ── A 10일 잠정: 매번 전체 (2회) ─────────────────────────────────
def fetch_prov():
    rows, seen = {}, load("exports_cache/prov_seen.json", {})
    items = TAX["prov_items"]
    for s, e in windows(START_A, CUR, 120):
        for it in call("prlstMmUtPrviExpAcrs/getPrlstMmUtPrviExpAcrs", strtYymm=str(s), endYymm=str(e)):
            ym, pd = int(it["priodMon"]), it["priodDt"]
            span = "10" if pd == "01~10" else "20" if pd == "01~20" else "full" if pd.startswith("01~") and pd[3:].isdigit() and int(pd[3:]) >= 28 else None
            if span is None:
                raise SystemExit(f"알 수 없는 priodDt {pd}")
            if (ym, span) in rows:
                raise SystemExit(f"중복 구간 {ym} {span}")
            vals = [num(it.get(f"itemUsdAmt{i:02d}")) for i in range(len(items))]
            rows[(ym, span)] = vals
            seen.setdefault(f"{ym}-{span}", NOW.date().isoformat())   # 첫 일괄 수집분은 null (실제 공표일과 다를 수 있어 표시하지 않음)
    order = {"10": 0, "20": 1, "full": 2}
    keys = sorted(rows, key=lambda k: (k[0], order[k[1]]))
    out = [[ym, sp, items[i], v] for ym, sp in keys for i, v in enumerate(rows[(ym, sp)]) if v is not None]
    latest = keys[-1]
    names = {x["id"]: x for x in TAX["industries"]}
    doc = {"meta": {
        "schema": 1, "updated": NOW.isoformat(timespec="minutes"),
        "source": "Korea Customs Service, data.go.kr 15157908", "source_url": "https://www.data.go.kr/data/15157908/openapi.do",
        "unit": "thousand_usd", "start": START_A,
        "latest": {"ym": latest[0], "span": latest[1], "first_seen": seen.get(f"{latest[0]}-{latest[1]}")},
        "items": [{"id": "total", "ko": "전체", "en": "Total"}] + [{"id": i, "ko": names[i]["ko"], "en": names[i]["en"]} for i in items[1:]],
        "spans": [{"id": "10", "ko": "1~10일", "en": "Days 1 to 10"}, {"id": "20", "ko": "1~20일", "en": "Days 1 to 20"}, {"id": "full", "ko": "월간", "en": "Full month"}],
        "fields": ["ym", "span", "item", "kusd"]},
        "rows": out}
    json.dump(seen, open("exports_cache/prov_seen.json", "w"), indent=0, sort_keys=True)
    return doc


# ── B1 성질별, C 총괄: 증분 (최근 12개월), 처음이나 --backfill이면 전체 ──────
def fetch_monthly(backfill):
    nat = load("exports_cache/nature.json", {})
    tc = load("exports_cache/total_c.json", {})
    last = ym_add(CUR, -1)
    start = START_B if (backfill or not nat) else ym_add(last, -11)
    for s, e in windows(start, last, 12):
        got = {}
        for it in call("Idfytempertrade/getIdfytempertradeList", strtYymm=str(s), endYymm=str(e), imexTpcd="1"):
            ym = int(it["year"].replace(".", ""))
            if ym >= CUR or it.get("impexp") not in ("수출", ""):
                continue
            got.setdefault(str(ym), {})[it["godsCd"]] = [num(it.get("dlr")), num(it.get("wgt"))]
        for ym, v in got.items():            # 받은 달은 통째로 바꿈 (정정 반영). 받지 못한 달은 그대로 둠
            nat[ym] = v
        for it in call("Newtrade/getNewtradeList", strtYymm=str(s), endYymm=str(e)):
            if it.get("year") == "총계":
                continue
            ym = int(it["year"].replace(".", ""))
            if ym < CUR:
                tc[str(ym)] = num(it.get("expDlr"))
        log(f"성질별, 총괄 {s}~{e}: {len(got)}개월")
    nat = dict(sorted(nat.items()))
    # 총괄(C)은 성질별(B1)보다 먼저 그 달을 내줄 때가 있음(예: 1일 0시 직후 전월). B1에 아직 없는 달은 버리고 다음 수집에서 같이 받음
    top = max(nat) if nat else None
    tc = {k: v for k, v in sorted(tc.items()) if top is None or int(k) <= int(top)}
    json.dump(nat, open("exports_cache/nature.json", "w"), separators=(",", ":"), sort_keys=True)
    json.dump(tc, open("exports_cache/total_c.json", "w"), indent=0, sort_keys=True)

    inds = TAX["industries"]
    rows = []
    for ym in sorted(nat):
        m = nat[ym]
        rows.append([int(ym), "total", sum(v[0] or 0 for v in m.values()), sum(v[1] or 0 for v in m.values())])
        for d in inds:
            have = [m[c] for c in d["codes"] if c in m]
            if have:                          # 업종 코드가 하나도 없는 달은 결측 (0으로 채우지 않음)
                rows.append([int(ym), d["id"], sum(v[0] or 0 for v in have), sum(v[1] or 0 for v in have)])
    asof = int(max(nat))
    # 확정: 매월 15일경 전월 현행화. 16일부터 전월을 확정으로 봄
    final = ym_add(CUR, -1) if NOW.day >= 16 else ym_add(CUR, -2)
    doc = {"meta": {
        "schema": 1, "updated": NOW.isoformat(timespec="minutes"),
        "sources": ["Korea Customs Service, data.go.kr 15102109 (by nature)", "data.go.kr 15102108 (totals, check)"],
        "unit": "usd", "start": int(min(nat)), "asof": asof, "final_through": min(final, asof),
        "industries": [{k: d[k] for k in ("id", "ko", "en", "codes", "note_ko", "note_en")} for d in inds],
        "fields": ["ym", "ind", "usd", "kg"]},
        "rows": rows}
    return doc


# ── B2 HS 품목별: 증분 (최근 12개월), 처음 보는 조회 코드나 --backfill이면 전체 ──
def fetch_hs(backfill, meta):
    prods = TAX["hs_products"]
    raw = load("exports_cache/hs.json", {})            # {조회 코드: {연월: {HS10: [달러, kg]}}}
    names = load("exports_cache/hs_names.json", {})
    cov = load("exports_cache/hs_cov.json", {})        # 조회 코드별로 전체를 받아 둔 앞자리
    last = ym_add(CUR, -1)
    base = {q for d in prods for q in d["query"]}
    wants = {q: {p for d in prods if q in d["query"] for p in d["prefix"]} for q in base}
    for d in COS:
        for p in d["hs"]:
            wants.setdefault("33" if p.startswith("33") else p[:4], set()).add(p)
    for q in sorted(wants):
        want = tuple(sorted(wants[q]))
        full = backfill or not raw.get(q) or not set(want) <= set(cov.get(q, []))
        start = (START_B if q in base else START_CO) if full else ym_add(last, -11)
        cov[q] = sorted(want)
        for s, e in windows(start, last, 12):
            got, tot, total_row = {}, 0, None
            for it in call("Itemtrade/getItemtradeList", strtYymm=str(s), endYymm=str(e), hsSgn=q):
                if it.get("year") == "총계":
                    total_row = num(it.get("expDlr"))
                    continue
                ym, code, usd = int(it["year"].replace(".", "")), it["hsCode"], num(it.get("expDlr"))
                tot += usd or 0
                if not code.startswith(q):
                    raise SystemExit(f"조회 코드 밖의 행 {q} {code}")
                if ym >= CUR or not code.startswith(want):
                    continue
                if code in got.setdefault(str(ym), {}):
                    raise SystemExit(f"중복 행 {ym} {code}")
                got[str(ym)][code] = [usd, num(it.get("expWgt"))]
                names[code] = it.get("statKor", "")
            if total_row is not None and total_row != tot:
                raise SystemExit(f"B2 행 합 {tot:,} != 총계 행 {total_row:,} ({q} {s}~{e})")
            raw.setdefault(q, {}).update(got)
        log(f"품목별 {q}: {len(raw.get(q, {}))}개월")
        raw[q] = dict(sorted(raw.get(q, {}).items()))
    json.dump(raw, open("exports_cache/hs.json", "w"), separators=(",", ":"), sort_keys=True)
    json.dump(names, open("exports_cache/hs_names.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    json.dump(cov, open("exports_cache/hs_cov.json", "w"), indent=0, sort_keys=True)
    rows = []
    for ym in sorted({y for q in raw.values() for y in q}):
        for d in prods:
            have = [v for q in d["query"] for c, v in raw.get(q, {}).get(ym, {}).items() if c.startswith(tuple(d["prefix"]))]
            if have:                                    # 코드가 없는 달은 결측 (0으로 채우지 않음)
                rows.append([int(ym), d["id"], sum(v[0] or 0 for v in have), sum(v[1] or 0 for v in have)])
    return {"meta": {
        "schema": 1, "updated": NOW.isoformat(timespec="minutes"), "source": "Korea Customs Service, data.go.kr, exports and imports by item (HS)",
        "unit": "usd", "asof": meta["asof"], "final_through": meta["final_through"],
        "products": [{k: d[k] for k in ("id", "ko", "en", "prefix", "note_ko", "note_en")} for d in prods],
        "fields": ["ym", "id", "usd", "kg"]}, "rows": rows}


# ── 수출입총괄(15102108): 월별 수출, 수입, 무역수지 (달러, 원자료 그대로) ──
def fetch_trade():
    tr = load("exports_cache/trade_c.json", {})
    last = ym_add(CUR, -1)
    start = START_B if len(tr) < 24 else ym_add(last, -11)      # 처음이면 2010-01부터, 이후 최근 12개월 (정정 반영)
    for s, e in windows(start, last, 12):
        for it in call("Newtrade/getNewtradeList", strtYymm=str(s), endYymm=str(e)):
            if it.get("year") == "총계":
                continue
            ym = int(it["year"].replace(".", ""))
            if ym < CUR:                                             # 진행 중인 달은 넣지 않음
                tr[str(ym)] = [num(it.get("expDlr")), num(it.get("impDlr")), num(it.get("balPayments"))]
    tr = dict(sorted(tr.items()))
    json.dump(tr, open("exports_cache/trade_c.json", "w"), indent=0, sort_keys=True)
    log(f"수출입총괄 {start}~{last}: {len(tr)}개월")
    return {"meta": {"schema": 1, "updated": NOW.isoformat(timespec="minutes"), "source": "Korea Customs Service, data.go.kr 15102108 (totals)",
                     "unit": "usd", "start": int(min(tr)), "asof": int(max(tr)), "fields": ["ym", "exp", "imp", "bal"]},
            "rows": [[int(k)] + v for k, v in tr.items()]}


# ── 국가별 수출입실적(15101612, nationtrade): 나라별 월간 수출, 수입, 무역수지 (달러, 원자료 그대로) ──
NAT_START = 202301
REGIONS = [   # 회원국이 분명한 묶음만 (산업부 9대 지역 중 중동, 중남미, CIS는 구성국 정의를 확인할 수 없어 묶지 않음)
    {"id": "asean", "ko": "아세안 10개국", "en": "ASEAN (10)", "codes": ["BN", "KH", "ID", "LA", "MY", "MM", "PH", "SG", "TH", "VN"]},
    {"id": "eu", "ko": "EU 27개국", "en": "EU (27)", "codes": ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE"]},
]


def fetch_nation():
    cache = load("exports_cache/nation.json", {})
    names = load("exports_cache/nation_names.json", {})
    last = ym_add(CUR, -1)
    start = NAT_START if not cache else max(NAT_START, ym_add(last, -11))   # 처음이면 2023-01부터, 이후 최근 12개월 (정정, 늦은 공표 반영)
    for s, e in windows(start, last, 3):
        got = {}
        for it in call("nationtrade/getNationtradeList", strtYymm=str(s), endYymm=str(e)):
            y = (it.get("year") or "").strip()
            cd = (it.get("statCd") or "").strip().upper()
            if not re.fullmatch(r"\d{4}\.\d{2}", y) or not cd:
                continue
            ym = int(y.replace(".", ""))
            if ym >= CUR:
                continue
            got.setdefault(str(ym), {})[cd] = [num(it.get("expDlr")), num(it.get("impDlr")), num(it.get("balPayments"))]
            if it.get("statCdCntnKor1"):
                names[cd] = it["statCdCntnKor1"].strip()
        for ym, v in got.items():            # 받은 달은 통째로 바꿈. 아직 공표 전(0행)인 달은 없는 그대로 둠
            cache[ym] = v
    cache = dict(sorted(cache.items()))
    json.dump(cache, open("exports_cache/nation.json", "w"), separators=(",", ":"), sort_keys=True)
    json.dump(names, open("exports_cache/nation_names.json", "w"), ensure_ascii=False, indent=0, sort_keys=True)
    en = json.load(open("exports_countries.json", encoding="utf-8"))["names"]
    rows = [[int(ym), cd] + v for ym, m in cache.items() for cd, v in sorted(m.items()) if (v[0] or 0) or (v[1] or 0)]
    used = sorted({r[1] for r in rows})
    miss = [cd for cd in used if cd not in en]
    if miss:
        log("영문명 없는 국가 코드(코드로 표시):", ",".join(miss))
    log(f"국가별 {start}~{last}: {len(cache)}개월, {len(used)}개 국가")
    return {"meta": {"schema": 1, "updated": NOW.isoformat(timespec="minutes"), "source": "Korea Customs Service, data.go.kr 15101612 (by country)",
                     "unit": "usd", "start": int(min(cache)), "asof": int(max(cache)), "fields": ["ym", "cd", "exp", "imp", "bal"],
                     "countries": {cd: {"ko": names.get(cd, cd), "en": en.get(cd, cd)} for cd in used}, "regions": REGIONS},
            "rows": rows}


def main():
    if not KEY:
        sys.exit("DATA_GO_KR_KEY 없음")
    backfill = "--backfill" in sys.argv
    prov = fetch_prov()
    mon = fetch_monthly(backfill)
    hs = fetch_hs(backfill, mon["meta"])
    save_if_changed("docs/exports_hs.json", hs)
    a = save_if_changed("docs/exports_prov.json", prov)
    b = save_if_changed("docs/exports_monthly.json", mon)
    trd = fetch_trade()
    c = save_if_changed("docs/exports_trade.json", trd)
    log(f"수출입 {trd['meta']['start']}~{trd['meta']['asof']}, 변경 {c}")
    try:                                     # 국가별은 새로 붙인 자료라 실패해도 나머지 수출 통계 갱신은 그대로
        nat = fetch_nation()
        d = save_if_changed("docs/exports_nation.json", nat)
        log(f"국가별 {nat['meta']['start']}~{nat['meta']['asof']}, 행 {len(nat['rows'])}, 변경 {d}")
    except (SystemExit, Exception) as e:
        log("국가별 수집 실패, 이전 자료 유지:", str(e)[:200])
    log(f"잠정 최신 {prov['meta']['latest']}, 월별 {mon['meta']['start']}~{mon['meta']['asof']} 확정 {mon['meta']['final_through']}, "
        f"행 {len(prov['rows'])}/{len(mon['rows'])}, 변경 {a}/{b}, 호출 {CALLS[0]}회")


if __name__ == "__main__":
    main()
