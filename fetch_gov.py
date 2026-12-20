"""
fetch_gov.py - 종목별 지배구조 자료 (DART 정기보고서 정형 API, 전 종목)

회사마다 가장 최근 정기보고서(3분기, 반기, 1분기, 사업보고서 순)에서
  최대주주와 특수관계인 (hyslrSttus)   이름, 관계, 기말 지분율
  임원 현황 (exctvSttus)              이름, 직위, 등기 여부, 상근 여부, 담당, 최대주주와의 관계
  소액주주 (mrhlSttus)                주주 수, 지분율
  타법인 출자 (otrCprInvstmntSttus)    법인명, 목적, 지분율, 장부가 (사업보고서, 반기보고서에만 있음)
를 받아 screener_cache/gov.json에 회사 고유번호별로 저장함.

한 번에 다 받지 않고 오래된 회사부터 DART 호출 한도(GOV_BUDGET) 안에서 조금씩 갱신함.
자료는 공시 원문 그대로 저장하고, 영문 표기는 종목 페이지를 만들 때 붙임.
"""
import os, json, time, datetime as dt
import requests

KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()
CACHE = "screener_cache"
DART = "https://opendart.fss.or.kr/api"
KEY = os.environ.get("DART_API_KEY", "")
BUDGET = int(os.environ.get("GOV_BUDGET", "4000"))
REFRESH_DAYS = 45
S = requests.Session()
calls = 0


def load(name, default):
    try:
        with open(f"{CACHE}/{name}", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save(name, data):
    with open(f"{CACHE}/{name}", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


def num(v):
    s = str(v or "").replace(",", "").strip()
    if s in ("", "-"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def dart(ep, **p):
    """정상 응답 목록, 자료 없음이면 [], 한도 초과나 실패면 None"""
    global calls
    if calls >= BUDGET:
        return None
    p["crtfc_key"] = KEY
    for i in range(3):
        try:
            calls += 1
            time.sleep(0.12)
            j = S.get(f"{DART}/{ep}.json", params=p, timeout=40).json()
            st = j.get("status")
            if st == "000":
                return j.get("list") or []
            if st == "013":
                return []
            if st == "020":
                print("DART 한도 초과"); return None
            return []
        except Exception:
            time.sleep(3)
    return None


def periods():
    """최근 정기보고서 후보: (연도, 보고서 코드, 표시 이름) 최신순"""
    y = TODAY.year
    out = []
    for yy in (y, y - 1):
        out += [(yy, "11014", f"Q3 {yy}"), (yy, "11012", f"H1 {yy}"), (yy, "11013", f"Q1 {yy}"), (yy - 1, "11011", f"FY {yy - 1}")]
    seen, res = set(), []
    for x in out:
        if x[:2] not in seen:
            seen.add(x[:2]); res.append(x)
    return res


def label_of(yy, rc):
    return {"11011": "FY", "11012": "H1", "11013": "Q1", "11014": "Q3"}[rc] + f" {yy}"


def one(corp):
    """한 회사의 최신 정기보고서 지배구조 자료. 실패하면 None"""
    rec = {"at": TODAY.isoformat()}
    for yy, rc, label in periods():
        hs = dart("hyslrSttus", corp_code=corp, bsns_year=str(yy), reprt_code=rc)
        if hs is None:
            return None
        if not hs:
            continue
        rec["as_of"] = label
        rows, total = [], None
        for r in hs:
            nm = (r.get("nm") or "").strip()
            pct = num(r.get("trmend_posesn_stock_qota_rt"))
            if nm in ("계", "합계") or (r.get("relate") or "").strip() in ("계", "-") and nm in ("", "-"):
                total = pct if total is None else total
                continue
            if (r.get("stock_knd") or "").find("보통") < 0 and r.get("stock_knd"):
                continue
            rows.append([nm, (r.get("relate") or "").strip(), pct, num(r.get("trmend_posesn_stock_co"))])
        rec["holders"] = rows
        rec["total"] = total if total is not None else round(sum(x[2] or 0 for x in rows), 2)
        ex = dart("exctvSttus", corp_code=corp, bsns_year=str(yy), reprt_code=rc)
        if ex is None:
            return None
        rec["execs"] = [[(r.get("nm") or "").strip(), (r.get("ofcps") or "").strip(), (r.get("rgist_exctv_at") or "").strip(), (r.get("fte_at") or "").strip(),
                         (r.get("chrg_job") or "").strip()[:80], (r.get("mxmm_shrholdr_relate") or "").strip(), (r.get("birth_ym") or "").strip(),
                         (r.get("hffc_pd") or "").strip()] for r in ex]
        # 소액주주와 타법인 출자는 분기보고서에 비어 있는 경우가 많아 반기, 직전 사업보고서까지 내려가며 찾음
        for yy2, rc2 in [(yy, rc), (yy, "11012"), (yy - 1, "11011")]:
            mr = dart("mrhlSttus", corp_code=corp, bsns_year=str(yy2), reprt_code=rc2)
            if mr is None:
                return None
            m = mr[0] if mr else {}
            if num(m.get("shrholdr_co")) is not None or num(m.get("hold_stock_rate")) is not None:
                rec["minority"] = {"holders": num(m.get("shrholdr_co")), "holders_total": num(m.get("shrholdr_tot_co")), "holders_rate": num(m.get("shrholdr_rate")),
                                   "shares_rate": num(m.get("hold_stock_rate")), "as_of": label_of(yy2, rc2)}
                break
        for yy2, rc2 in [(yy, rc), (yy, "11012"), (yy - 1, "11011")]:
            iv = dart("otrCprInvstmntSttus", corp_code=corp, bsns_year=str(yy2), reprt_code=rc2)
            if iv is None:
                return None
            iv = [r for r in iv if (r.get("inv_prm") or "").strip() not in ("", "-", "합계", "계")]
            if iv:
                rec["invest"] = [[(r.get("inv_prm") or "").strip(), (r.get("invstmnt_purps") or "").strip(), num(r.get("trmend_blce_qota_rt")),
                                  num(r.get("trmend_blce_acntbk_amount")), num(r.get("recent_bsns_year_fnnr_sttus_tot_assets")),
                                  num(r.get("recent_bsns_year_fnnr_sttus_thstrm_ntpf"))] for r in iv]
                rec["invest_as_of"] = label_of(yy2, rc2)
                break
        return rec
    rec["as_of"] = None
    return rec


def main():
    if not KEY:
        print("DART 키 없음"); return
    corps = load("corps.json", {})
    gov = load("gov.json", {})
    old = (TODAY - dt.timedelta(days=REFRESH_DAYS)).isoformat()
    todo = sorted([c for c in corps if c not in gov or (gov[c].get("at") or "") < old], key=lambda c: (c in gov, (gov.get(c) or {}).get("at") or ""))
    print(f"지배구조: 대상 {len(todo)}곳 (보유 {len(gov)}곳), 호출 한도 {BUDGET}")
    done = 0
    for c in todo:
        r = one(c)
        if r is None:
            break
        gov[c] = r; done += 1
        if done % 200 == 0:
            save("gov.json", gov); print(f"  {done}곳, 호출 {calls}")
    save("gov.json", gov)
    print(f"지배구조: 갱신 {done}곳, 호출 {calls}건, 누적 {len(gov)}곳")


if __name__ == "__main__":
    main()
