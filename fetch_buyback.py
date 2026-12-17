"""
fetch_buyback.py — 자기주식 취득·소각 공시 자동 수집 (v3.2 - 우선주/RCPS 포괄 엔진)
"""

import os, sys, json, time, re, base64, io, zipfile
import datetime as dt
import requests

DART_KEY = os.environ["DART_API_KEY"]
GH_TOKEN = os.environ["GH_TOKEN"]

GH_OWNER   = "buffettarchive"
GH_REPO    = "vip-tracker"
GH_PATH    = "docs/buyback.json"
GH_BRANCH  = "main"

DART = "https://opendart.fss.or.kr/api"
GH_API = "https://api.github.com"

SCAN_DAYS = 3

s = requests.Session()
s.headers.update({"User-Agent": "buyback-tracker/3.2"})

GH_HEADERS = {
    "Authorization": f"Bearer {GH_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

def dart(endpoint, **params):
    params["crtfc_key"] = DART_KEY
    for i in range(3):
        try:
            r = s.get(f"{DART}/{endpoint}", params=params, timeout=20)
            return r.json()
        except Exception as e:
            time.sleep(1.5 * (i + 1))
    return {"status": "999", "list": []}

def retry_now(rcept_dt, today):
    """주식 수를 못 읽은 공시를 이번 실행에서 다시 볼지. 접수 하루 안은 매번, 그 뒤로는 6시간에 한 번만
    (본문 형식이 특이해 끝내 못 읽는 공시를 5분마다 60일 동안 다시 받는 일을 막음)"""
    try:
        d = dt.datetime.strptime(str(rcept_dt).replace("-", ""), "%Y%m%d").date()
    except Exception:
        return False
    if (today - d).days <= 1:
        return True
    now = dt.datetime.now(dt.UTC)
    return now.hour % 6 == 0 and now.minute < 5


def to_int(v):
    if v is None: return None
    try: return int(str(v).replace(",", "").replace(" ", "").replace("주", "").replace("원", "").strip())
    except: return None

def fetch_document_text(rcept_no):
    try:
        r = s.get(f"{DART}/document.xml", params={"crtfc_key": DART_KEY, "rcept_no": rcept_no}, timeout=30)
        if not r.content[:2] == b"PK": return ""
        zf = zipfile.ZipFile(io.BytesIO(r.content))
        for name in zf.namelist():
            raw = zf.read(name)
            for enc in ("utf-8", "euc-kr", "cp949"):
                try:
                    text = raw.decode(enc)
                    text = re.sub(r"<[^>]+>", " ", text)
                    return re.sub(r"\s+", " ", text).strip()
                except: continue
    except: pass
    return ""

def parse_acq_doc(text):
    if not text: return {}
    result = {}
    for pat in [
        r"1\.\s*(?:취득|상환)예정주식.*?(?:보통주|종류주|우선주|기타주|상환전환우선주)?[식]?\s*([0-9, ]{3,})",
        r"(?:취득|상환)\s*예정\s*주식.*?(?:보통주|종류주|우선주|기타주|상환전환우선주)?[식]?\s*([0-9, ]{3,})",
        r"(?:보통주|종류주|우선주|기타주|상환전환우선주)[식]?\s*\(?주\)?\s*([0-9, ]{3,})",
        r"(?:보통주|종류주|우선주|기타주|상환전환우선주)[식]?\s*[:\s]*([0-9, ]{3,})",
        r"(?:취득|상환)\s*(?:할\s*)?주식[의]?\s*수[^0-9]*?([0-9, ]{3,})",
        r"(?:취득|상환)\s*수량[^0-9]*?([0-9, ]{3,})"
    ]:
        m = re.search(pat, text)
        if m:
            val = to_int(m.group(1))
            if val and val >= 10: result["shares_common"] = val; break
            
    for pat in [
        r"3\.\s*(?:취득|상환)예정금액.*?(?:보통주|종류주|우선주|기타주)?[식]?\s*([0-9, ]{4,})",
        r"(?:취득|상환)\s*예정\s*금액.*?(?:보통주|종류주|우선주|기타주)?[식]?\s*([0-9, ]{4,})",
        r"(?:취득|상환)\s*(?:할\s*)?금액[^0-9]*?([0-9, ]{4,})"
    ]:
        m = re.search(pat, text)
        if m:
            val = to_int(m.group(1))
            if val and val > 1000: result["amount_common"] = val; break
            
    for pat in [
        r"(?:취득|상환)\s*목적\s*[:\s]*([^\n\r]{2,100}?)(?:\s*\d+\.|\s*(?:취득|상환)\s*방법|\s*(?:취득|상환)\s*예상|\s*비고)",
        r"(?:취득|상환)\s*목적\s*[:\s]*(.{2,100}?)(?:취득방법|상환방법|취득예상|예상기간|이사회)"
    ]:
        m = re.search(pat, text)
        if m:
            val = m.group(1).strip().rstrip(".")
            if val and len(val) >= 2: result["acq_purpose"] = val; break
            
    for pat in [
        r"(?:취득|상환)\s*방법\s*[:\s]*([^\n\r]{2,100}?)(?:\s*\d+\.|\s*(?:취득|상환)\s*예상|\s*(?:취득|상환)\s*기간|\s*비고)",
        r"(?:취득|상환)\s*방법\s*[:\s]*(.{2,100}?)(?:취득예상|상환예상|예상기간|이사회|비고|기타)"
    ]:
        m = re.search(pat, text)
        if m:
            val = m.group(1).strip().rstrip(".")
            if val and len(val) >= 2: result["acq_method"] = val; break
    return result

def parse_cancel_doc(text):
    if not text: return {}
    result = {}
    for pat in [
        r"1\.\s*소각할\s*주식.*?(?:보통주|종류주|우선주|기타주|상환전환우선주)?[식]?\s*([0-9, ]{3,})",
        r"소각[하할]{0,2}\s*(?:주식|주권)[^0-9]*?([0-9, ]{3,})\s*주",
        r"(?:보통주|종류주|우선주|기타주|상환전환우선주)[식권]?\s*([0-9, ]{3,})\s*주.*?소각",
        r"소각\s*주식\s*수[^0-9]*?([0-9, ]{3,})"
    ]:
        m = re.search(pat, text)
        if m:
            val = to_int(m.group(1))
            if val and val >= 10: result["shares_common"] = val; break
    m2 = re.search(r"발행주식\s*총수[^0-9]*?([0-9,]+)", text)
    if m2: result["total_shares"] = to_int(m2.group(1))
    return result

def fetch_api_detail(corp_code, rcept_dt):
    try: base = dt.datetime.strptime(rcept_dt, "%Y%m%d")
    except:
        try: base = dt.datetime.strptime(rcept_dt, "%Y-%m-%d")
        except: return {}
    bgn = (base - dt.timedelta(days=14)).strftime("%Y%m%d")
    end = (base + dt.timedelta(days=14)).strftime("%Y%m%d")
    d = dart("tsstkAqDecsn.json", corp_code=corp_code, bgn_de=bgn, end_de=end)
    rows = d.get("list") or []
    return rows[0] if rows else {}

def gh_get_file():
    url = f"{GH_API}/repos/{GH_OWNER}/{GH_REPO}/contents/{GH_PATH}?ref={GH_BRANCH}"
    r = s.get(url, headers=GH_HEADERS, timeout=15)
    if r.status_code == 200:
        j = r.json()
        content = base64.b64decode(j["content"]).decode("utf-8")
        return json.loads(content), j["sha"]
    return {"entries": [], "last_seen": ""}, None

def gh_put_file(data, sha, _retry=0):
    url = f"{GH_API}/repos/{GH_OWNER}/{GH_REPO}/contents/{GH_PATH}"
    blob = json.dumps(data, ensure_ascii=False, indent=2)
    body = {
        "message": f"buyback: {dt.datetime.now(dt.UTC).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        "content": base64.b64encode(blob.encode("utf-8")).decode("ascii"),
        "branch": GH_BRANCH,
    }
    if sha: body["sha"] = sha
    r = s.put(url, headers=GH_HEADERS, json=body, timeout=15)
    if r.status_code in (409, 422) and _retry < 4:
        # 실행 도중 다른 실행(5분 크론·백필)이 먼저 저장함 → 최신본과 합쳐서 다시 저장
        print(f"[info] buyback.json 저장 충돌({r.status_code}) → 최신본과 합쳐서 재시도 {_retry + 1}/4", file=sys.stderr)
        time.sleep(3 * (_retry + 1))
        latest, new_sha = gh_get_file()
        merged = {e["rcept_no"]: e for e in latest.get("entries", []) if e.get("rcept_no")}
        for e in data.get("entries", []):
            key = e.get("rcept_no")
            if not key:
                continue
            base = merged.get(key)
            merged[key] = {**base, **e} if base else e
        entries = sorted(merged.values(), key=lambda x: x.get("rcept_no", ""), reverse=True)
        last_seen = max([x for x in (data.get("last_seen", ""), latest.get("last_seen", "")) if x] or [""])
        return gh_put_file({**data, "entries": entries, "last_seen": last_seen}, new_sha, _retry + 1)
    if r.status_code in (200, 201):
        print(f"[ok] buyback.json push 완료 ({len(data.get('entries', []))}건)")
        return True
    print(f"[ERR] buyback.json push {r.status_code}: {r.text[:300]}", file=sys.stderr)
    return False

def main():
    data, sha = gh_get_file()
    existing_map = {e["rcept_no"]: e for e in data.get("entries", [])}
    last_seen = data.get("last_seen", "")

    today = dt.date.today()
    bgn = (today - dt.timedelta(days=SCAN_DAYS)).strftime("%Y%m%d")
    end = today.strftime("%Y%m%d")
    added = 0
    seen_now = set()   # 이번 실행에서 이미 다시 받아 본 접수번호 (아래 재시도에서 또 받지 않음)

    for corp_cls, market in [("Y", "KOSPI"), ("K", "KOSDAQ")]:
        items, page = [], 1
        while True:
            d = dart("list.json", pblntf_ty="B", corp_cls=corp_cls, bgn_de=bgn, end_de=end, page_count=100, page_no=page)
            items += d.get("list") or []
            if page >= int(d.get("total_page", 1) or 1) or page >= 10:
                break
            page += 1
            time.sleep(0.2)

        for item in items:
            rcept_no = item.get("rcept_no", "")
            report_nm = item.get("report_nm", "")
            
            # 기존 항목이 있고 주식 수가 채워져 있으면 패스 (최적화)
            existing_entry = existing_map.get(rcept_no)
            if existing_entry and existing_entry.get("shares_common"):
                continue
            if existing_entry and not retry_now(item.get("rcept_dt", ""), today):
                continue
            seen_now.add(rcept_no)
                
            if "자기주식처분" in report_nm or "신탁계약" in report_nm: continue
            is_acq = "자기주식취득" in report_nm
            is_cancel = "자기주식소각" in report_nm
            if not (is_acq or is_cancel): continue

            entry = {
                "rcept_no": rcept_no, "rcept_dt": item.get("rcept_dt", ""),
                "corp_code": item.get("corp_code", ""), "corp_name": item.get("corp_name", ""),
                "corp_cls": corp_cls, "report_nm": report_nm, "type": "취득" if is_acq else "소각",
                "shares_common": None, "amount_common": None, "acq_purpose": None,
                "acq_method": None, "acq_period_start": None, "acq_period_end": None,
                "total_shares": None, "ratio_pct": None,
                "dart_url": f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={rcept_no}",
            }

            text = fetch_document_text(rcept_no)
            time.sleep(0.3)

            if is_acq and text:
                parsed = parse_acq_doc(text)
                entry.update({k: v for k, v in parsed.items() if v})
            elif is_cancel and text:
                parsed = parse_cancel_doc(text)
                entry.update({k: v for k, v in parsed.items() if v})

            if is_acq and not entry["shares_common"]:
                detail = fetch_api_detail(item.get("corp_code", ""), item.get("rcept_dt", ""))
                time.sleep(0.3)
                if detail:
                    if not entry["shares_common"]: entry["shares_common"] = to_int(detail.get("aqpln_stk_ostk"))
                    if not entry["amount_common"]: entry["amount_common"] = to_int(detail.get("aqpln_prc_ostk"))
                    if not entry["acq_purpose"]: entry["acq_purpose"] = (detail.get("aq_pp") or "").strip() or None
                    if not entry["acq_method"]: entry["acq_method"] = (detail.get("aq_mth") or "").strip() or None

            if entry["shares_common"] and entry.get("total_shares"):
                entry["ratio_pct"] = round(entry["shares_common"] / entry["total_shares"] * 100, 2)

            # 이미 있는 항목이면 내용만 덮어쓰고, 없으면 새로 추가
            if existing_entry:
                existing_entry.update(entry)
            else:
                data["entries"].append(entry)
                existing_map[rcept_no] = entry
            added += 1

    # 60일 내 불완전 데이터(빈칸) 자체 재시도 로직
    retried = 0
    for entry in data.get("entries", []):
        if entry.get("shares_common"): continue
        rdt = entry.get("rcept_dt", "")
        if not rdt: continue
        try:
            rdt_clean = rdt.replace("-", "")
            entry_date = dt.datetime.strptime(rdt_clean, "%Y%m%d").date()
        except: continue
        
        if (today - entry_date).days > 60: continue
        rcept_no = entry.get("rcept_no", "")
        if rcept_no in seen_now or not retry_now(rdt, today): continue
        text = fetch_document_text(rcept_no)
        time.sleep(0.3)
        
        if text:
            is_cancel = entry.get("type") == "소각"
            parsed = parse_cancel_doc(text) if is_cancel else parse_acq_doc(text)
            if parsed.get("shares_common"):
                entry.update({k: v for k, v in parsed.items() if v})
                retried += 1

    if added > 0 or retried > 0:
        data["entries"].sort(key=lambda e: e.get("rcept_no", ""), reverse=True)
        all_rcepts = [e["rcept_no"] for e in data["entries"] if e.get("rcept_no")]
        if all_rcepts: data["last_seen"] = max(all_rcepts)
        if not gh_put_file(data, sha):
            print("[ERR] buyback.json GitHub 반영 실패", file=sys.stderr)
            sys.exit(1)

if __name__ == "__main__":
    main()
