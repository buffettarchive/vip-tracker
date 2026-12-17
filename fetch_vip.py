"""
fetch_vip.py  (v9, Dalton 추가 및 운용사별 백필 수정)
─────────────────────────────────────────────────────────────
v10 변경 (2026-12-17):
- Asset Value Investors(에셋밸류인베스터스) 추적 추가
- 해외 행동주의 운용사 Palliser, Flashlight, Terton, Safkhet 추적 추가

v9 변경:
- Dalton Investments(달튼 인베스트먼트) 추적 추가
- --firm 옵션이 실제로 해당 운용사만 수집하도록 수정 (이전에는 무시됨)
- GitHub 저장 충돌(다른 실행이 먼저 저장한 경우) 시 최신본과 합쳐서 다시 저장

─────────────────────────────────────────────────────────────
v7 대비 변경:
- parse_document를 블록 기반 파싱으로 교체 (다양한 본문 형식 대응)
- "이번 보고서"~"직전 보고서" 블록에서 숫자 추출 → 비율/주식수 자동 판별
- 보고사유·보유목적 패턴 확장
- fallback으로 v7 단순 패턴도 유지
"""

import os, io, re, sys, json, time, zipfile, base64, argparse
import datetime as dt
import requests

DART_KEY = os.environ["DART_API_KEY"]
GH_TOKEN = os.environ["GH_TOKEN"]

GH_OWNER = "buffettarchive"
GH_REPO = "vip-tracker"
GH_PATH = "docs/data.json"
GH_BRANCH = "main"

DART = "https://opendart.fss.or.kr/api"
GH_API = "https://api.github.com"

WATCH_FIRMS = [
    "브이아이피자산운용",
    "얼라인파트너스자산운용",
    "라이프자산운용",
    "에셋플러스자산운용",
    "트러스톤자산운용",
    "피델리티",
    "미리캐피탈",
    "Orbis",
    "Pzena",
    "Dalton",
    "Asset Value Investors",   # 영국 Asset Value Investors Limited (DART 제출인명 에셋밸류인베스터스리미티드), 2026-12 글로벌텍스프리 신규 5%
    "Palliser",                # 영국 Palliser Capital (팰리서캐피탈)
    "Flashlight",              # 싱가포르 Flashlight Capital Partners (플래쉬라이트캐피탈)
    "Terton",                  # 미국 Terton Capital (터톤캐피탈)
    "Safkhet",                 # 미국 Safkhet Capital, Safkhet Sentinel (사프켓캐피탈)
]

SCAN_DAYS = 3

s = requests.Session()
s.headers.update({"User-Agent": "vip-tracker/0.8"})
GH_HEADERS = {
    "Authorization": f"Bearer {GH_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}


def dart(endpoint, **params):
    params["crtfc_key"] = DART_KEY
    for i in range(3):
        try:
            return s.get(f"{DART}/{endpoint}", params=params, timeout=20).json()
        except Exception as e:
            print(f"[retry {i}] {endpoint}: {e}", file=sys.stderr)
            time.sleep(1.5 * (i + 1))
    return {"status": "999", "list": []}


# FIL Limited, FIL Investment Management 등은 피델리티 계열
FIRM_ALIAS = {"FIL": "피델리티", "미리": "미리캐피탈", "Miri": "미리캐피탈", "오비스": "Orbis", "Orbis": "Orbis", "Pzena": "Pzena",
              "Dalton": "Dalton", "달튼": "Dalton",
              "에셋밸류": "Asset Value Investors", "AssetValueInvestors": "Asset Value Investors",
              # 해외 행동주의 운용사: DART 제출인명이 영문이든 한글이든 이름 일부만 들어 있으면 잡히도록
              "Palliser": "Palliser", "팰리서": "Palliser",
              "Flashlight": "Flashlight", "플래쉬라이트": "Flashlight", "플래시라이트": "Flashlight",
              "Terton": "Terton", "터톤": "Terton",
              "Safkhet": "Safkhet", "사프켓": "Safkhet"}

def firm_in(name):
    if not name:
        return None
    low = name.lower().replace(" ", "")
    for alias, canonical in FIRM_ALIAS.items():
        if alias.lower() in low:
            return canonical
    for f in WATCH_FIRMS:
        if f.lower().replace(" ", "") in low:
            return f
    return None


def to_float(v):
    try:
        return float(str(v).replace(",", "").replace("%", "").strip())
    except (ValueError, TypeError):
        return None


def parse_document(rcept_no):
    """
    공시 원문(document.xml=zip)을 받아 요약정보 표에서
    이번/직전 보고서의 보유주식수·보유비율, 보고사유, 보유목적을 추출.
    """
    try:
        r = s.get(f"{DART}/document.xml",
                  params={"crtfc_key": DART_KEY, "rcept_no": rcept_no}, timeout=30)
        if r.headers.get("content-type", "").startswith("application/json"):
            print(f"[warn] document {rcept_no}: {r.text[:120]}", file=sys.stderr)
            return {}
        if not r.content[:2] == b"PK":
            print(f"[warn] document {rcept_no}: not a zip", file=sys.stderr)
            return {}
        z = zipfile.ZipFile(io.BytesIO(r.content))
        name = max(z.namelist(), key=lambda n: z.getinfo(n).file_size)
        raw = z.read(name)
        text = None
        for enc in ("utf-8", "euc-kr", "cp949"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            text = raw.decode("utf-8", errors="ignore")

        plain = re.sub(r"<[^>]+>", " ", text)
        plain = re.sub(r"&[a-zA-Z#0-9]+;", " ", plain)
        plain = re.sub(r"\s+", " ", plain)

        return _parse_plain(plain)

    except Exception as e:
        print(f"[warn] 원문 파싱 실패 {rcept_no}: {e}", file=sys.stderr)
        return {}


def _parse_plain(plain):
    """태그 제거된 본문 텍스트에서 데이터 추출."""
    out = {}

    # ── 소유상황보고서 전용: "이번보고서 날짜 주식수 비율" 직접 매칭 ──
    owm = re.search(r"이번\s*보고서\s*\d{4}년?\s*\d{1,2}월?\s*\d{1,2}일?\s*([\d,]+)\s+([\d.]+)", plain)
    if owm:
        out["stkqy"] = owm.group(1).replace(",", "")
        out["stkrt"] = owm.group(2)

    # ── 대량보유상황보고서 패턴 (기존, fallback) ──
    if "stkrt" not in out:
        cur_match = re.search(r"이번\s*보고서(.{3,400}?)(?:의결권|보고사유|변동사유|보유목적|증\s*감|특정증권|종류별|세부변동)", plain, re.DOTALL)
        if cur_match:
            block = cur_match.group(1)
            block = re.sub(r"\d{4}년?\s*\d{1,2}월?\s*\d{1,2}일?", "", block)
            nums = re.findall(r"([\d,]+(?:\.\d+)?)", block)
            float_nums = [(n, to_float(n)) for n in nums if to_float(n) is not None]
            for raw, v in float_nums:
                if "." in raw and v < 100 and "stkrt" not in out:
                    out["stkrt"] = raw
                elif v > 100 and "stkqy" not in out:
                    out["stkqy"] = raw.replace(",", "")

    # ── 직전 보고서: 바로 뒤의 숫자들에서 비율 추출 ──
    # 소유상황보고서 전용: 직전보고서 날짜 주식수 비율
    opm = re.search(r"직전\s*보고서\s*\d{4}년?\s*\d{1,2}월?\s*\d{1,2}일?\s*([\d,]+)\s+([\d.]+)", plain)
    if opm:
        out["stkrt_prev"] = opm.group(2)

    if "stkrt_prev" not in out:
        prev_match = re.search(r"직전\s*보고서(.{3,400}?)(?:이번\s*보고서|의결권|보고사유|변동사유|보유목적|증\s*감|특정증권|$)", plain, re.DOTALL)
        if prev_match:
            block = prev_match.group(1)
            block2 = re.sub(r"\d{4}년?\s*\d{1,2}월?\s*\d{1,2}일?", "", block)
            for raw_n in re.findall(r"([\d,]+(?:\.\d+)?)", block2):
                v = to_float(raw_n)
                if v is not None and "." in raw_n and v < 100:
                    out["stkrt_prev"] = raw_n
                    break

    # ── fallback: 단순 패턴 ──
    if "stkrt" not in out:
        cur = re.search(r"이번\s*보고서\s*([\d,]+)\s+([\d]+(?:\.\d+)?)", plain)
        if cur:
            out["stkqy"] = cur.group(1).replace(",", "")
            out["stkrt"] = cur.group(2)
    if "stkrt_prev" not in out:
        prev = re.search(r"직전\s*보고서\s*([\d,]+)\s+([\d]+(?:\.\d+)?)", plain)
        if prev:
            out["stkrt_prev"] = prev.group(2)

    # ── 보고사유 ──
    # 소유상황보고서: 세부변동내역에서 장내매수/장외매수 등 추출
    trade_methods = re.findall(r"(장내매수|장외매수|장내매매|시간외매매|시간외매수|장내매도|장외매도)", plain)
    if trade_methods:
        # 가장 많이 나온 거래방법 사용
        from collections import Counter
        method = Counter(trade_methods).most_common(1)[0][0]
        out["report_resn"] = method

    if "report_resn" not in out:
        for pat in [
            r"보고사유\s*(.+?)\s*(?:보유목적|변동사유|비고)",
            r"보고사유\s*(.{3,60})",
        ]:
            resn = re.search(pat, plain)
            if resn:
                val = resn.group(1).strip()[:60]
                # 표 헤더 쓰레기 필터링
                if val and "취득/처분" not in val and "변동전" not in val and "거래계획" not in val:
                    out["report_resn"] = val
                    break

    # ── 보고구분: 신규 (직전 보고서에 5% 미만 보유분이 적혀 있어도 이번이 첫 5% 보고) ──
    if re.search(r"보고구분\s*신규", plain):
        out["is_new"] = True

    # ── 보유목적 ──
    for pat in [
        r"보유목적\s*([가-힣A-Za-z]+투자)",
        r"보유목적\s*([가-힣A-Za-z]{2,20})",
    ]:
        purpose = re.search(pat, plain)
        if purpose:
            out["purpose"] = purpose.group(1).strip()
            break

    return out


def classify(stkrt, stkrt_prev, report_resn=""):
    cur = to_float(stkrt)
    prev = to_float(stkrt_prev)
    resn = (report_resn or "")

    # 1. 보고사유에 "신규" 명시
    if "신규" in resn:
        return "매수(신규)"

    # 2. 비율 변동으로 판별
    if cur is not None and prev is not None:
        if cur > prev:
            return "매수"
        if cur < prev:
            return "매도"

    # 3. 비율 동일하거나 prev 없을 때 → 보고사유로 판별
    if any(k in resn for k in ["장내매수", "장외매수", "시간외매수"]):
        return "매수" if prev is not None else "매수(신규)"
    if any(k in resn for k in ["장내매도", "장외매도", "시간외매도"]):
        return "매도"
    if any(k in resn for k in ["장내매매", "시간외매매"]):
        # 매매는 방향 불분명 → 비율로 재시도, 안 되면 보고사유 텍스트에서 추론
        if "매수" in resn:
            return "매수"
        if "매도" in resn:
            return "매도"
        return "매수"  # 장내매매는 대부분 매수

    # 4. 비율만으로
    if cur is None:
        return "기타"
    if prev is None:
        return "매수(신규)"
    return "기타"


def gh_get():
    url = f"{GH_API}/repos/{GH_OWNER}/{GH_REPO}/contents/{GH_PATH}?ref={GH_BRANCH}"
    r = s.get(url, headers=GH_HEADERS, timeout=20)
    if r.status_code == 200:
        j = r.json()
        return json.loads(base64.b64decode(j["content"]).decode("utf-8")), j["sha"]
    return {"disclosures": [], "last_seen": ""}, None


def gh_put(payload, sha, _retry=0):
    url = f"{GH_API}/repos/{GH_OWNER}/{GH_REPO}/contents/{GH_PATH}"
    body = {
        "message": f"data: auto update {payload['updated_at']}",
        "content": base64.b64encode(
            json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        ).decode("ascii"),
        "branch": GH_BRANCH,
    }
    if sha:
        body["sha"] = sha
    r = s.put(url, headers=GH_HEADERS, data=json.dumps(body), timeout=30)
    if r.status_code in (409, 422) and _retry < 4:
        # 실행 도중 다른 실행(5분 크론·15분 빌드·백필)이 먼저 저장함 → 최신본과 합쳐서 다시 저장
        print(f"[info] data.json 저장 충돌({r.status_code}) → 최신본과 합쳐서 재시도 {_retry + 1}/4", file=sys.stderr)
        time.sleep(3 * (_retry + 1))
        latest, new_sha = gh_get()
        merged = {d["rcept_no"]: d for d in latest.get("disclosures", [])}
        for d in payload.get("disclosures", []):
            merged[d["rcept_no"]] = d
        payload = {**payload,
                   "disclosures": sorted(merged.values(), key=lambda x: x.get("rcept_no", ""), reverse=True),
                   "last_seen": max(payload.get("last_seen", "") or "", latest.get("last_seen", "") or "")}
        return gh_put(payload, new_sha, _retry + 1)
    if r.status_code not in (200, 201):
        print(f"[ERR] github push {r.status_code}: {r.text}", file=sys.stderr)
        return False
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--backfill-days", type=int, default=0,
                        help="과거 N일치 재스캔 (last_seen 무시)")
    parser.add_argument("--fix-etc", action="store_true",
                        help="기타로 분류된 항목만 재파싱+재분류")
    parser.add_argument("--firm", action="append", default=None,
                        help="특정 운용사만 수집 (예: --firm Orbis --firm Pzena)")
    args = parser.parse_args()

    data, sha = gh_get()
    existing = {d["rcept_no"]: d for d in data.get("disclosures", [])}
    last_seen = data.get("last_seen", "") or (max(existing) if existing else "")

    # --fix-etc 모드: 기타 항목만 재처리 후 바로 종료
    if args.fix_etc:
        etc_items = {k:v for k,v in existing.items() if v.get("kind")=="기타"}
        print(f"[info] ★ 기타 항목 재처리 모드: {len(etc_items)}건")
        fixed = 0
        for rcept_no, entry in etc_items.items():
            doc = parse_document(rcept_no)
            time.sleep(0.3)
            if doc.get("stkrt") or doc.get("report_resn"):
                new_resn = doc.get("report_resn", entry.get("report_resn", ""))
                new_stkrt = doc.get("stkrt") or entry.get("stkrt", "")
                new_prev = doc.get("stkrt_prev") or entry.get("stkrt_prev", "")
                new_kind = classify(new_stkrt, new_prev, new_resn)
                if new_kind != "기타":
                    entry["kind"] = new_kind
                    if doc.get("stkrt"): entry["stkrt"] = doc["stkrt"]
                    if doc.get("stkrt_prev"): entry["stkrt_prev"] = doc["stkrt_prev"]
                    if doc.get("report_resn"): entry["report_resn"] = new_resn
                    if doc.get("stkqy"): entry["stkqy"] = doc["stkqy"]
                    fixed += 1
                    print(f"  [✓] {entry.get('corp_name','')} / {entry.get('firm','')} → {new_kind}")
                else:
                    print(f"  [─] {entry.get('corp_name','')} / {entry.get('firm','')} → 여전히 기타")
        if fixed:
            merged = sorted(existing.values(), key=lambda x: x.get("rcept_no",""), reverse=True)
            payload = {**data, "disclosures": merged,
                       "updated_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="minutes")}
            gh_put(payload, sha)
            print(f"[info] {fixed}건 수정 → GitHub 반영")
        else:
            print("[info] 수정할 항목 없음")
        return

    scan_days = SCAN_DAYS
    target_firms = None
    if args.backfill_days > 0:
        scan_days = args.backfill_days
        last_seen = ""  # 백필 모드: last_seen 무시
        print(f"[info] ★ 백필 모드: {scan_days}일, last_seen 무시")
    if args.firm:
        target_firms = [f.lower() for f in args.firm]
        print(f"[info] ★ 특정 운용사만 수집: {args.firm}")

    print(f"[info] 기존 {len(existing)}건, 마지막 본 번호={last_seen or '없음'}")

    today = dt.date.today()
    start_date = today - dt.timedelta(days=scan_days)

    # DART API는 corp_code 없이 최대 3개월만 조회 가능 → 90일 단위 청크
    chunk_days = 89
    date_ranges = []
    d_cursor = start_date
    while d_cursor < today:
        d_end = min(d_cursor + dt.timedelta(days=chunk_days), today)
        date_ranges.append((d_cursor.strftime("%Y%m%d"), d_end.strftime("%Y%m%d")))
        d_cursor = d_end + dt.timedelta(days=1)

    if len(date_ranges) > 1:
        print(f"[info] {len(date_ranges)}개 구간으로 나눠서 스캔")

    added, max_seen, global_stop = 0, last_seen, False

    for chunk_bgn, chunk_end in date_ranges:
        if global_stop:
            break
        stop, page = False, 1
        while not stop:
            d = dart("list.json", bgn_de=chunk_bgn, end_de=chunk_end, pblntf_ty="D",
                     page_no=page, page_count=100, sort="date", sort_mth="desc")
            st = d.get("status")
            if st == "013":
                break
            if st != "000":
                print(f"[warn] list status={st} msg={d.get('message')}", file=sys.stderr)
                break
            for row in d.get("list", []) or []:
                rcept_no = row["rcept_no"]
                if last_seen and rcept_no <= last_seen:
                    stop = True
                    global_stop = True
                    break
                if rcept_no > max_seen:
                    max_seen = rcept_no
                report_nm = row.get("report_nm", "")
                if "대량보유상황보고서" not in report_nm and "소유상황보고서" not in report_nm:
                    continue
                firm = firm_in(row.get("flr_nm", ""))
                if not firm or rcept_no in existing:
                    continue
                if target_firms and firm.lower() not in target_firms:
                    continue   # --firm 지정 시 그 운용사만

                doc = parse_document(rcept_no)
                time.sleep(0.3)
                kind = "매수(신규)" if doc.get("is_new") else classify(doc.get("stkrt"), doc.get("stkrt_prev"), doc.get("report_resn", ""))
                rdt = row.get("rcept_dt", "")

                ok = "✓" if doc.get("stkrt") else "✗"
                print(f"  [{ok}] {row.get('corp_name','')} / {firm} / stkrt={doc.get('stkrt','?')} / {kind}")

                existing[rcept_no] = {
                    "rcept_no": rcept_no,
                    "rcept_dt": f"{rdt[:4]}-{rdt[4:6]}-{rdt[6:]}" if len(rdt) == 8 else rdt,
                    "firm": firm,
                    "corp_name": row.get("corp_name", ""),
                    "stock_code": row.get("stock_code", ""),
                    "corp_code": row.get("corp_code", ""),
                    "stkrt": doc.get("stkrt", ""),
                    "stkrt_prev": doc.get("stkrt_prev", ""),
                    "stkqy": doc.get("stkqy", ""),
                    "report_resn": doc.get("report_resn", ""),
                    "purpose": doc.get("purpose", ""),
                    "report_nm": row.get("report_nm", ""),
                    "kind": kind,
                }
                added += 1

            tp = int(d.get("total_page", 1) or 1)
            if page >= tp:
                break
            page += 1
            time.sleep(0.2)

    # ── 불완전 항목 재시도 (stkrt 비어있는 최근 항목) ──
    retried = 0
    for rcept_no, entry in list(existing.items()):
        if entry.get("stkrt"):
            continue  # 이미 데이터 있음
        # 최근 7일 이내 항목만 재시도
        rdt = entry.get("rcept_dt", "")
        if not rdt:
            continue
        try:
            entry_date = dt.datetime.strptime(rdt, "%Y-%m-%d").date()
        except ValueError:
            continue
        if (today - entry_date).days > 7:
            continue
        doc = parse_document(rcept_no)
        time.sleep(0.3)
        if doc.get("stkrt"):
            entry["stkrt"] = doc["stkrt"]
            entry["stkrt_prev"] = doc.get("stkrt_prev", "")
            entry["stkqy"] = doc.get("stkqy", "")
            entry["report_resn"] = doc.get("report_resn", "")
            entry["purpose"] = doc.get("purpose", "")
            entry["kind"] = classify(doc.get("stkrt"), doc.get("stkrt_prev"), doc.get("report_resn", ""))
            existing[rcept_no] = entry
            retried += 1
            print(f"  [재시도✓] {entry.get('corp_name','')} / stkrt={doc['stkrt']} / {entry['kind']}")
    if retried:
        print(f"[info] {retried}건 재시도 성공")

    if added == 0 and retried == 0 and max_seen == last_seen:
        print("[info] 새 공시 없음 — 변경 없이 종료")
        return
    # 새 운용사 공시 없이 마지막 본 번호만 바뀐 경우에는 1시간에 한 번만 저장 (5분마다 커밋과 Pages 재배포가 생기는 것 방지)
    if added == 0 and retried == 0:
        try:
            prev = dt.datetime.fromisoformat(data.get("updated_at", ""))
            age = (dt.datetime.now(dt.timezone(dt.timedelta(hours=9))) - prev).total_seconds() / 60
        except Exception:
            age = 999
        if age < 60:
            print(f"[info] 새 운용사 공시 없음, 마지막 본 번호만 변경 → 저장 생략 (직전 저장 {age:.0f}분 전)")
            return

    merged = sorted(existing.values(), key=lambda x: x.get("rcept_no", ""), reverse=True)
    payload = {
        "updated_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="minutes"),
        "is_seed": False,
        "firms": WATCH_FIRMS,
        "last_seen": max_seen,
        "disclosures": merged,
    }
    if gh_put(payload, sha):
        print(f"[info] 신규 {added}건 추가 → 총 {len(merged)}건, GitHub 반영 완료")


if __name__ == "__main__":
    main()
