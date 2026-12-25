"""
fetch_ir.py - 종목별 기업 프로필 자동 작성 (영문, 국문)

자료원
  1) 한국IR협의회 기업리서치센터 리포트 (네이버페이 증권 리서치에 올라온 PDF). 새 리포트가 나오면 그날 반영함
  2) 리포트가 없는 종목은 DART 최신 사업보고서의 사업의 개요, 주요 제품 및 서비스, 매출 및 수주상황

처리
  PDF나 사업보고서 원문에서 글자를 뽑아 Claude API에 넘기고, 원문에 있는 사실만으로 정해진 형식의 프로필을 받음.
  숫자 검증: 매출 비중 같은 숫자가 원문에 실제로 있는지 확인하고, 없으면 그 항목을 버림.
  원문 텍스트는 저장소에 남기지 않음 (저작권). 저장하는 것은 다시 쓴 요약과 사실, 출처 표시뿐임.

저장
  screener_cache/profiles/{종목코드}.json   종목 페이지가 이 파일을 읽어 Business Profile 섹션을 만듦
  screener_cache/ir_state.json              처리한 리포트, 사업보고서 접수번호, 실패 기록

환경 변수
  ANTHROPIC_API_KEY  없으면 목록 수집만 하고 작성은 건너뜀
  IR_MODEL           기본 claude-haiku-5-5 (가장 저렴한 모델, 숫자 검증으로 품질 보완. 중요 종목만 상위 모델로 다시 쓸 수 있음)
  IR_MAX             이번 실행에서 새로 작성할 최대 종목 수 (기본 400)
  DART_API_KEY
"""
import os, re, io, json, time, zipfile, subprocess, tempfile, datetime as dt
import requests

KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()
CACHE = "screener_cache"
PROF = f"{CACHE}/profiles"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
S = requests.Session(); S.headers.update(UA)
KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL = os.environ.get("IR_MODEL", "claude-haiku-5-5")
MAX_NEW = int(os.environ.get("IR_MAX", "400"))
DART_KEY = os.environ.get("DART_API_KEY", "")
KIRS = "한국IR협의회"
NAVER = "https://m.stock.naver.com/front-api/research"


def log(*a):
    print(dt.datetime.now(KST).strftime("%H:%M:%S"), *a, flush=True)


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save(path, data, pretty=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (",", ":"))


# ── 1. 한국IR협의회 리포트 목록 (네이버페이 증권 리서치) ──────────────────
def kirs_list(state, pages):
    """최근 종목분석 리포트 목록에서 한국IR협의회 것만 모음. 이미 본 리포트가 나오면 멈춤 (처음엔 pages쪽까지)"""
    seen = state.setdefault("kirs", {})
    new, stop = 0, False
    for p in range(1, pages + 1):
        try:
            j = S.get(f"{NAVER}/list", params={"category": "company", "pageSize": 100, "page": p}, timeout=30).json()
        except Exception as e:
            log("네이버 목록 오류", e); time.sleep(3); continue
        rows = j.get("result") or []
        if not rows:
            break
        old_hits = 0
        for r in rows:
            rid = str(r.get("researchId"))
            if rid in seen:
                old_hits += 1
                continue
            if (r.get("brokerName") or "").replace(" ", "") != KIRS or not r.get("itemCode"):
                continue
            seen[rid] = {"t": r["itemCode"], "n": r.get("itemName"), "d": r.get("writeDate"), "title": r.get("title"), "url": r.get("endUrl")}
            new += 1
        # 목록이 이미 처리한 구간에 들어오면 멈춤 (처음 수집 때는 끝까지)
        if state.get("kirs_full") and old_hits >= len(rows) * 0.9:
            stop = True
        if stop:
            break
        time.sleep(0.3)
    state["kirs_full"] = True
    log(f"한국IR협의회 리포트: 새로 {new}건, 누적 {len(seen)}건")


def kirs_pdf(rid, url):
    """리포트 상세에서 PDF 주소를 찾음"""
    for u in (f"{NAVER}/detail?category=company&researchId={rid}", url):
        if not u:
            continue
        try:
            t = S.get(u, timeout=30).text
        except Exception:
            continue
        m = re.findall(r'https?://[^"\'\s\\]+?\.pdf', t)
        if m:
            return m[0]
    return None


def pdf_text(url):
    try:
        b = S.get(url, timeout=60).content
    except Exception:
        return ""
    if not b.startswith(b"%PDF"):
        return ""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(b); f.flush()
        try:
            out = subprocess.run(["pdftotext", "-layout", "-l", "10", f.name, "-"], capture_output=True, timeout=60).stdout.decode("utf-8", "replace")
        except Exception:
            return ""
    out = re.sub(r"[ \t]{3,}", "  ", out)
    return re.sub(r"\n{3,}", "\n\n", out)


# ── 2. DART 사업보고서 원문 ───────────────────────────────────────
SECTIONS = ["1. 사업의 개요", "2. 주요 제품 및 서비스", "4. 매출 및 수주상황"]


def dart_text(corp):
    """최신 사업보고서의 사업 관련 세 부분. (접수번호, 본문) 없으면 (None, '')"""
    try:
        j = S.get("https://opendart.fss.or.kr/api/list.json", params={"crtfc_key": DART_KEY, "corp_code": corp, "bgn_de": (TODAY - dt.timedelta(days=500)).strftime("%Y%m%d"),
                                                                    "pblntf_detail_ty": "A001", "page_count": 5}, timeout=30).json()
    except Exception:
        return None, ""
    lst = [x for x in (j.get("list") or []) if "기재정정" not in x.get("report_nm", "") or True]
    if not lst:
        # 상장 1년이 안 돼 사업보고서가 없는 회사: 상장 때 낸 증권신고서(지분증권)의 사업의 내용
        rno, text = prospectus_text(corp)
        if text:
            return rno, text
        log(f"  {corp} 사업보고서 목록 없음: {j.get('status')} {j.get('message')}")
        return None, ""
    # 가장 최근 보고서부터: 정정 보고서는 감사보고서만 들어 있거나(014 파일 없음 포함) 본문이 없을 수 있어 다음 보고서로 넘어감
    last = (None, "")
    for item in lst[:5]:
        rno, text = doc_sections(corp, item["rcept_no"])
        if len(text) >= 1500:
            return rno, text
        if len(text) > len(last[1]) or last[0] is None:
            last = (rno, text)
    return last


PROSPECTUS = set()      # 증권신고서로 작성한 접수번호 (출처 표시용)


def prospectus_text(corp):
    """최근 500일 증권신고서(지분증권) 중 가장 최근 것(발행조건확정, 기재정정 포함)의 사업 절"""
    try:
        j = S.get("https://opendart.fss.or.kr/api/list.json", params={"crtfc_key": DART_KEY, "corp_code": corp, "bgn_de": (TODAY - dt.timedelta(days=500)).strftime("%Y%m%d"),
                                                                    "pblntf_ty": "C", "page_count": 100}, timeout=30).json()
    except Exception:
        return None, ""
    cand = [x for x in (j.get("list") or []) if "증권신고서(지분증권)" in (x.get("report_nm") or "")]
    for x in cand[:3]:
        rno, text = doc_sections(corp, x["rcept_no"])
        if len(text) >= 1500:
            PROSPECTUS.add(rno)
            return rno, text
    return None, ""


def doc_sections(corp, rno):
    try:
        z = S.get("https://opendart.fss.or.kr/api/document.xml", params={"crtfc_key": DART_KEY, "rcept_no": rno}, timeout=120).content
        zf = zipfile.ZipFile(io.BytesIO(z))
        files = sorted(zf.infolist(), key=lambda i: -i.file_size)
    except Exception as e:
        log(f"  {corp} {rno} 원문 받기 실패: {e} {z[:120]!r}" if "z" in locals() else f"  {corp} {rno} 원문 받기 실패: {e}")
        return rno, ""
    # 압축 파일 안에 본문과 감사보고서 등 첨부가 함께 있어 큰 파일부터 차례로 보고 사업 절이 들어 있는 첫 파일을 씀
    best = ""
    for info in files:
        try:
            text = sections(zf.read(info).decode("utf-8", "replace"))
        except Exception:
            continue
        if len(text) >= 1500:
            return rno, text
        best = max(best, text, key=len)
    titles = []
    for info in files[:2]:
        try:
            titles += [re.sub(r"<[^>]+>", "", m).strip() for m in re.findall(r"<TITLE[^>]*>.*?</TITLE>", zf.read(info).decode("utf-8", "replace"))[:30]]
        except Exception:
            pass
    log(f"  {corp} {rno} 사업 절을 찾지 못함 (파일 {len(files)}개, 가장 긴 추출 {len(best)}자), 제목: {' / '.join(t for t in titles if '사업' in t or '개요' in t)[:400]}")
    return rno, best


def sections(x):
    # 제목(TITLE) 단위로 잘라 필요한 절만
    parts = re.split(r"(<TITLE[^>]*>.*?</TITLE>)", x)
    out, take = [], False
    for p in parts:
        if p.startswith("<TITLE"):
            title = re.sub(r"<[^>]+>", "", p).strip()
            # 겸업 회사는 1. (제조서비스업)사업의 개요, 1. (금융업)사업의 개요처럼 업종이 괄호로 붙음
            key = re.sub(r"\([^)]*\)", "", title).replace(" ", "")
            take = any(key.startswith(s.replace(" ", "")) for s in SECTIONS)
            if take:
                out.append("\n## " + title + "\n")
            continue
        if take:
            t = re.sub(r"<(TR|P|BR)[^>]*>", "\n", p, flags=re.I)
            t = re.sub(r"<T[DH][^>]*>", " | ", t, flags=re.I)
            t = re.sub(r"<[^>]+>", "", t)
            t = re.sub(r"&nbsp;|&#160;", " ", t)
            t = re.sub(r"[ \t]+", " ", t)
            out.append(re.sub(r"\n\s*\n+", "\n", t))
    text = "".join(out)
    if len(text) < 1500:
        # 금융회사(보험, 증권, 카드, 은행)는 1. 사업의 개요가 짧고 영업 현황, 상품 설명이 다른 절에 있어 II. 사업의 내용 장 전체를 씀
        out, take = [], False
        for p in parts:
            if p.startswith("<TITLE"):
                title = re.sub(r"<[^>]+>", "", p).strip()
                key = title.replace(" ", "")
                if key.startswith("II.사업의내용"):
                    take = True
                elif re.match(r"^(III|IV|V|VI|VII|VIII|IX|X)\.", key):
                    take = False
                if take:
                    out.append("\n## " + title + "\n")
                continue
            if take:
                t = re.sub(r"<(TR|P|BR)[^>]*>", "\n", p, flags=re.I)
                t = re.sub(r"<T[DH][^>]*>", " | ", t, flags=re.I)
                t = re.sub(r"<[^>]+>", "", t)
                t = re.sub(r"&nbsp;|&#160;", " ", t)
                t = re.sub(r"[ \t]+", " ", t)
                out.append(re.sub(r"\n\s*\n+", "\n", t))
        whole = "".join(out)
        if len(whole) > len(text):
            text = whole
    return text[:30000]


# ── 3. 작성 (Claude API) ───────────────────────────────────────
SYSTEM = """You write company profiles for koreanstocks.net, an English-language research site on Korean small and mid cap stocks for foreign investors. Readers are professional investors who cannot read Korean filings. They want precise, decision-useful facts, not marketing.

Rules, in order of importance:
1. Use only facts stated in the SOURCE TEXT. Never add facts from your own knowledge, never guess, never fill gaps. If something is not in the source, use null or an empty list.
2. Copy every number exactly as the source gives it, always with its period (for example FY2025, 1H26, 3Q26). Do not compute new numbers, except converting units of the same figure (for example 1,234억원 to KRW 123.4bn).
3. Forecasts, estimates and opinions in the source are the source's view, not facts. Put them only in the points field and attribute them (for example, The report expects ...). Never state a forecast as fact anywhere else.
4. Rewrite in your own words. Do not copy sentences from the source. No hype, no adjectives such as leading or innovative unless backed by a stated fact (for example a stated market share or rank, with its basis).
5. Explain what the company actually sells, to whom, and how it makes money, so that an investor who has never heard of it understands it in one minute. Name customers, products and competitors when the source names them.
6. Korean fields: formal research style that ends sentences in ~이다 or ~했다. Do not use the words 구조적, 국면, 수준이다, 그 자체, 연결 기준. Do not start sentences with 회사는 or 동사는; use the company name or omit the subject.
7. Never use the characters em dash, middle dot or double quotation marks in any text value. Use commas instead.
8. Amounts: English in KRW with bn or tn (KRW 123.4bn), Korean in 억원 or 조원 as in the source.
9. Outside the points field, describe the company directly, as a reference profile would (for example, Citech makes HiFi network audio). Do not write sentences such as The source says, The filing states or The report does not give; if a fact is not in the source, leave it out. Write periods as FY2025 or 3Q26, never Korean labels such as 제59기.

Return one JSON object and nothing else, with exactly these keys:
{
 "tagline": {"en": "what the company does, at most 90 characters", "ko": "..."},
 "overview": {"en": ["2 to 4 short paragraphs: business, how it earns money, where it stands in its market"], "ko": ["same content in Korean"]},
 "segments": {"basis": {"en": "for example FY2025 revenue", "ko": "2025년 매출"}, "items": [{"en": "segment or product", "ko": "...", "pct": 45.2}]} or null if the source gives no revenue split in percent,
 "products": [{"en": "main product or service and what it is used for", "ko": "..."}],
 "customers": {"en": "...", "ko": "..."} or null,
 "competition": {"en": "market position, share or rank with basis, named competitors", "ko": "..."} or null,
 "milestones": [{"year": "2015", "en": "...", "ko": "..."}] at most 6,
 "points": [{"en": "what the source highlights, attributed to the source", "ko": "..."}] at most 4, empty for annual report sources,
 "risks": [{"en": "...", "ko": "..."}] at most 3, only risks the source states,
 "governance": {"en": "only if the source discusses the largest shareholder, family control, holding structure, treasury shares or shareholder returns", "ko": "..."} or null
}"""


def ask(source_label, name, text):
    body = {"model": MODEL, "max_tokens": 16000, "system": SYSTEM,
            "messages": [{"role": "user", "content": f"COMPANY: {name}\nSOURCE: {source_label}\n\nSOURCE TEXT:\n{text}"}]}
    for i in range(4):
        try:
            r = requests.post("https://api.anthropic.com/v1/messages", json=body, timeout=300,
                              headers={"x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        except Exception as e:
            log("API 오류", e); time.sleep(10); continue
        if r.status_code in (429, 500, 502, 503, 529):
            time.sleep(20 * (i + 1)); continue
        if r.status_code != 200:
            log("API", r.status_code, r.text[:300]); return None, None
        j = r.json()
        out = "".join(c.get("text", "") for c in j.get("content", []) if c.get("type") == "text")
        if j.get("stop_reason") == "max_tokens":
            log("  응답이 길이 한도에서 잘림", j.get("usage"))
        m = re.search(r"\{.*\}", out, re.S)
        if not m:
            log("  응답에 JSON 없음"); continue
        try:
            return json.loads(m.group(0)), j.get("usage")
        except Exception:
            body["messages"].append({"role": "assistant", "content": out})
            body["messages"].append({"role": "user", "content": "That was not valid JSON. Return the same content as one valid JSON object only."})
    return None, None


BAN = [("—", ", "), ("–", ", "), ("·", ", "), ("ㆍ", ", "), ("\u201c", ""), ("\u201d", ""), ('"', "")]


def clean(v):
    if isinstance(v, str):
        for a, b in BAN:
            v = v.replace(a, b)
        return re.sub(r"\s+,", ",", re.sub(r" {2,}", " ", v)).strip()
    if isinstance(v, list):
        return [clean(x) for x in v]
    if isinstance(v, dict):
        return {k: clean(x) for k, x in v.items()}
    return v


def verify(p, text):
    """숫자 검증: 매출 비중 숫자가 원문에 하나라도 없거나 합계가 85~101.5%를 벗어나면 비중표를 버림"""
    flat = re.sub(r"\s", "", text)
    seg = p.get("segments")
    items = (seg or {}).get("items") or []
    def found(v):
        if not isinstance(v, (int, float)):
            return False
        cands = {f"{v:g}", f"{v:.1f}", f"{v:.2f}", f"{v:.0f}"}
        return any(c + "%" in flat or c + "％" in flat for c in cands)
    if not items or not all(found(it.get("pct")) for it in items) or not (85 <= sum(it["pct"] for it in items) <= 101.5):
        p["segments"] = None
    return p


def write_profile(t, name, src, text):
    if len(text) < 1500:
        return "short"
    p, usage = ask(src["label"], name, text)
    if not p:
        return "fail"
    p = verify(clean(p), text)
    p["source"] = {k: v for k, v in src.items() if k != "label"}
    p["model"] = MODEL
    p["written"] = TODAY.isoformat()
    save(f"{PROF}/{t}.json", p, pretty=True)
    return usage


def main():
    state = load(f"{CACHE}/ir_state.json", {})
    kirs_list(state, 400 if not state.get("kirs_full") else 5)
    save(f"{CACHE}/ir_state.json", state)
    if not KEY:
        log("ANTHROPIC_API_KEY 없음: 목록만 갱신하고 작성은 건너뜀")
        return
    corps = load(f"{CACHE}/corps.json", {})
    by_stock = {v["stock"]: (c, v) for c, v in corps.items() if v.get("stock")}
    # 종목마다 가장 최근 한국IR협의회 리포트
    latest = {}
    for rid, r in state["kirs"].items():
        if r["t"] in by_stock and (r["t"] not in latest or (r["d"], rid) > (latest[r["t"]][1]["d"], latest[r["t"]][0])):
            latest[r["t"]] = (rid, r)
    jobs = []
    for t, (rid, r) in latest.items():
        cur = load(f"{PROF}/{t}.json", {}).get("source", {})
        if cur.get("type") == "kirs" and cur.get("id") == rid:
            continue
        if state.setdefault("failed", {}).get(f"kirs:{rid}", 0) >= 2:
            continue
        jobs.append((0, r["d"], t, "kirs", rid, r))
    # 리포트가 없는 종목: 사업보고서 (시가총액이 작은 종목도 모두, 이미 쓴 종목은 새 사업보고서가 나왔을 때만)
    # 리포트 PDF를 두 번 받지 못한 종목도 사업보고서로 (APS이노베이션, 하이즈에어로, 프로티아가 이 때문에 빠져 있었음)
    dead = {t for t, (rid, r) in latest.items() if state["failed"].get(f"kirs:{rid}", 0) >= 2 and not load(f"{PROF}/{t}.json", {})}
    for t, (c, v) in by_stock.items():
        if t in latest and t not in dead:
            continue
        cur = load(f"{PROF}/{t}.json", {}).get("source", {})
        if cur.get("type") == "dart" and (cur.get("checked") or "") >= (TODAY - dt.timedelta(days=30)).isoformat():
            continue
        if state["failed"].get(f"dart:{t}", 0) >= 2:
            continue
        jobs.append((1, cur.get("checked") or "", t, "dart", c, v))
    # 시가총액이 큰 종목부터 (해외 검색 유입이 대형주 이름 검색에서 나옴). 같은 크기면 리포트가 사업보고서보다 먼저
    kj = [j for j in jobs if j[0] == 0]
    dj = [j for j in jobs if j[0] == 1]
    try:
        scr = load("docs/screener.json", {})
        mi = scr["meta"]["fields"].index("mcap")
        MC = {x[0]: x[mi] or 0 for x in scr["rows"]}
    except Exception:
        MC = {}
    jobs = sorted(kj + dj, key=lambda j: (-(MC.get(j[2]) or 0), j[0]))
    log(f"작성 대기: 리포트 {len(kj)}종목, 사업보고서 {len(dj)}종목, 이번 실행 최대 {MAX_NEW}")
    done, tin, tout = 0, 0, 0
    def work(job):
        _, _, t, kind, a, b = job
        if kind == "kirs":
            rid, r = a, b
            url = kirs_pdf(rid, r.get("url"))
            text = pdf_text(url) if url else ""
            src = {"type": "kirs", "id": rid, "date": r["d"], "title": r.get("title"), "page": r.get("url"), "label": f"Korea IR Service (KIRS) research report, {r['d']}"}
            name = r.get("n") or by_stock[t][1].get("ko")
        else:
            c, v = a, b
            rno, text = dart_text(c)
            cur = load(f"{PROF}/{t}.json", {})
            if rno and cur.get("source", {}).get("rcept_no") == rno:
                cur["source"]["checked"] = TODAY.isoformat(); save(f"{PROF}/{t}.json", cur, pretty=True); return "same"
            src = {"type": "dart", "rcept_no": rno, "checked": TODAY.isoformat(), "label": "DART annual business report, business overview, products and sales sections"}
            if rno in PROSPECTUS:
                src.update(doc="prospectus", label="DART registration statement for the listing (equity securities), business section")
            name = f"{v.get('ko')} ({v.get('en')})"
        return write_profile(t, name, src, text)
    # 4개씩 동시에 (사업보고서 내려받기와 API 응답 대기가 대부분이라 순서대로 하면 한 종목에 약 2분)
    from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
    it, live = iter(jobs), {}
    with ThreadPoolExecutor(max_workers=int(os.environ.get("IR_WORKERS", "4"))) as ex:
        while True:
            while len(live) < ex._max_workers and done + len(live) < MAX_NEW:
                job = next(it, None)
                if job is None:
                    break
                live[ex.submit(work, job)] = job
            if not live:
                break
            fin, _ = wait(list(live), return_when=FIRST_COMPLETED)
            for f in fin:
                _, _, t, kind, a, b = live.pop(f)
                try:
                    res = f.result()
                except Exception as e:
                    res = f"error {e}"
                if res == "same":
                    continue
                key = f"{kind}:{a if kind == 'kirs' else t}"
                if isinstance(res, dict) or res is None:
                    done += 1
                    if isinstance(res, dict):
                        tin += res.get("input_tokens", 0); tout += res.get("output_tokens", 0)
                    state["failed"].pop(key, None)
                    log(f"  {t} {kind} 작성 ({done})")
                else:
                    state["failed"][key] = state["failed"].get(key, 0) + 1
                    log(f"  {t} {kind} 실패: {res}")
                if done % 10 == 0:
                    save(f"{CACHE}/ir_state.json", state)
    save(f"{CACHE}/ir_state.json", state)
    log(f"작성 {done}종목, 입력 {tin:,} 토큰, 출력 {tout:,} 토큰")


if __name__ == "__main__":
    main()
