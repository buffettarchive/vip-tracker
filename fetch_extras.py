"""
fetch_extras.py - 종목 페이지와 스크리너에 넣는 추가 자료 (매일 한 번)

1) 증권사 리포트: 한경 컨센서스(consensus.hankyung.com) 기업 리포트 목록의 작성일, 종목, 제목, 적정가격(목표주가), 투자의견, 작성자, 증권사
   -> screener_cache/consensus_rows.json (400일), screener_cache/consensus_summary.json (종목별 최근 90일 요약)
2) DART 공시 목록: 코스피, 코스닥 상장사의 최근 90일 공시 -> screener_cache/filings.json (종목별 최신 60건)
   -> docs/earnings.json (최근 14일 영업(잠정)실적 공시, 홈 Earnings Release 표)
3) 영문 표기: 리포트 제목과 공시 이름은 DeepL로 번역해 캐시 (DEEPL_API_KEY가 있을 때만), 자주 나오는 공시 이름은 사전으로

목표주가 평균은 증권사마다 최근 90일 안의 가장 최근 리포트 하나만 써서 계산함 (오래된 목표가가 평균을 끌어올리지 않게)
"""
import os, re, json, time, html, datetime as dt
import requests

KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()
CACHE = "screener_cache"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
S = requests.Session(); S.headers.update(UA)
DART_KEY = os.environ.get("DART_API_KEY", "")
DEEPL = os.environ.get("DEEPL_API_KEY", "")


def load(name, default):
    try:
        with open(f"{CACHE}/{name}", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save(name, data):
    os.makedirs(CACHE, exist_ok=True)
    with open(f"{CACHE}/{name}", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


def log(*a):
    print(dt.datetime.now(KST).strftime("%H:%M:%S"), *a, flush=True)


# ── 번역 (DeepL, 캐시) ────────────────────────────────────────────
TR = load("tr_en.json", {})


def translate(texts):
    todo = [t for t in dict.fromkeys(texts) if t and t not in TR]
    if not todo or not DEEPL:
        return
    host = "https://api-free.deepl.com" if DEEPL.endswith(":fx") else "https://api.deepl.com"
    for i in range(0, len(todo), 40):
        chunk = todo[i:i + 40]
        try:
            r = S.post(host + "/v2/translate", headers={"Authorization": "DeepL-Auth-Key " + DEEPL},
                       data=[("text", t) for t in chunk] + [("source_lang", "KO"), ("target_lang", "EN-US")], timeout=30)
            if r.status_code != 200:
                log("DeepL", r.status_code, r.text[:200]); break
            for t, x in zip(chunk, r.json().get("translations", [])):
                TR[t] = x.get("text") or t
        except Exception as e:
            log("DeepL 오류", e); break
    save("tr_en.json", TR)


# ── 1. 한경 컨센서스 ──────────────────────────────────────────────
ROW = re.compile(r'<tr[^>]*>\s*<td class="first txt_number">(\d{4}-\d{2}-\d{2})</td>\s*<td class="text_l">\s*<a href="/analysis/downpdf\?report_idx=(\d+)"[^>]*>(.*?)</a>.*?</td>\s*'
                 r'<td class="text_r txt_number">([\d,]*)</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>', re.S)


def rating_score(op):
    """투자의견을 Finviz 척도로 (1 Strong Buy ~ 5 Sell). 판단할 수 없으면 None"""
    o = re.sub(r"\s+", "", (op or "")).lower()
    if not o or o in ("nr", "notrated", "-", "n/a", "없음") or "notrated" in o:
        return None
    if "strongbuy" in o or "적극매수" in o or "강력매수" in o:
        return 1
    if "sell" in o or "매도" in o or "underperform" in o or "reduce" in o or "비중축소" in o:
        return 5 if ("strong" in o) else 4
    if "hold" in o or "중립" in o or "neutral" in o or "marketperform" in o or "보유" in o or "equalweight" in o:
        return 3
    if "buy" in o or "매수" in o or "outperform" in o or "overweight" in o or "비중확대" in o or "add" in o:
        return 2
    return None


def consensus():
    rows = load("consensus_rows.json", [])
    state = load("consensus_state.json", {})
    # 한경 목록은 한 조회에 1,000건까지만 보여줌: 5일 단위로 끊어 받음 (하루 60건 안팎이라 5일이면 300건대)
    # v2 이전 자료는 90일 단위로 받아 빠진 리포트가 많으므로 처음 한 번은 400일 전체를 다시 받음
    full = state.get("v") != 2
    have = set() if full else {r["i"] for r in rows}
    if full:
        rows = []
    last = max((r["d"] for r in rows), default=None)
    start = (dt.date.fromisoformat(last) - dt.timedelta(days=3)) if last else TODAY - dt.timedelta(days=400)
    added, capped = 0, 0
    while start <= TODAY:
        end = min(TODAY, start + dt.timedelta(days=4))
        page, got_n = 1, 0
        while True:
            url = f"https://consensus.hankyung.com/analysis/list?sdate={start}&edate={end}&report_type=CO&pagenum=100&now_page={page}"
            r = None
            for _ in range(3):
                try:
                    r = S.get(url, timeout=30); break
                except Exception as e:
                    log("한경 오류", e); time.sleep(3)
            if r is None:
                break
            got = ROW.findall(r.text)
            if not got:
                break
            got_n += len(got)
            for d, idx, title, tgt, op, who, broker in got:
                if idx in have:
                    continue
                title = html.unescape(re.sub(r"<[^>]+>", "", title)).strip()
                m = re.search(r"\(([0-9A-Z]{6})\)", title)
                if not m:
                    continue
                have.add(idx); added += 1
                rows.append({"i": idx, "d": d, "t": m.group(1), "ti": re.sub(r"^.*?\([0-9A-Z]{6}\)\s*", "", title).strip(),
                             "p": int(tgt.replace(",", "")) if tgt.replace(",", "").isdigit() else None,
                             "o": html.unescape(re.sub(r"<[^>]+>", "", op)).strip(), "a": html.unescape(re.sub(r"<[^>]+>", "", who)).strip(),
                             "b": html.unescape(re.sub(r"<[^>]+>", "", broker)).strip()})
            if len(got) < 100:
                break
            page += 1
            time.sleep(0.3)
        if got_n >= 1000:
            capped += 1
            log(f"경고: {start}~{end} 결과가 1,000건에 닿음 (일부 누락 가능)")
        start = end + dt.timedelta(days=1)
    state["v"] = 2
    log(f"한경 리포트 새로 {added}건, 1,000건 상한에 닿은 구간 {capped}개")
    # 네이버페이 증권 리서치: 한경보다 많이 싣고(하루 20건 안팎) 상세 페이지에 목표가와 의견이 있음
    nseen = state.setdefault("naver", {})
    cut_d = (TODAY - dt.timedelta(days=400)).isoformat()
    nnew = 0
    for page in range(1, 200):
        try:
            res = S.get("https://m.stock.naver.com/front-api/research/list", params={"category": "company", "pageSize": 100, "page": page}, timeout=30).json().get("result") or []
        except Exception as e:
            log("네이버 리서치 목록 오류", e); break
        if not res:
            break
        fresh = [x for x in res if str(x.get("researchId")) not in nseen and x.get("itemCode") and (x.get("writeDate") or "") >= cut_d]
        for x in fresh:
            rid = str(x["researchId"])
            gp, op = None, ""
            try:
                t = S.get(f"https://m.stock.naver.com/research/company/{rid}", timeout=30).text
                m1 = re.search(r'"goalPrice"\s*:\s*"?(\d+)', t); m2 = re.search(r'"opinion"\s*:\s*"([^"]*)"', t)
                gp = int(m1.group(1)) if m1 and int(m1.group(1)) > 0 else None
                op = m2.group(1).strip() if m2 else ""
            except Exception:
                continue
            nseen[rid] = 1; nnew += 1
            rows.append({"i": "n" + rid, "d": x["writeDate"], "t": x["itemCode"], "ti": (x.get("title") or "").strip(), "p": gp, "o": op, "a": "", "b": (x.get("brokerName") or "").strip(), "src": "naver"})
            time.sleep(0.25)
        save("consensus_state.json", state); save("consensus_rows.json", rows)
        if min((x.get("writeDate") or "9") for x in res) < cut_d or (state.get("naver_full") and len(fresh) == 0):
            break
    state["naver_full"] = True
    save("consensus_state.json", state)
    log(f"네이버 리서치 새로 {nnew}건")
    # 같은 날 같은 증권사의 같은 종목 리포트는 하나로 (목표가가 있는 쪽, 한경 우선)
    best = {}
    for r in rows:
        k = (r["t"], r["b"].replace(" ", ""), r["d"])
        cur = best.get(k)
        if cur is None or (cur.get("p") is None and r.get("p") is not None):
            best[k] = r
    rows = list(best.values())
    cut = (TODAY - dt.timedelta(days=400)).isoformat()
    rows = sorted([r for r in rows if r["d"] >= cut], key=lambda r: (r["d"], r["i"]))
    save("consensus_rows.json", rows)
    log(f"한경 리포트 {len(rows)}건 (새로 {added}건)")
    # 최근 120일 리포트 제목 번역
    recent = [r["ti"] for r in rows if r["d"] >= (TODAY - dt.timedelta(days=120)).isoformat()]
    translate(recent)

    # 증권사 자신의 종목코드로 잘못 붙은 리포트 제외: 국내 증권사는 자기 회사 주식에 투자의견을 내지 않음
    # (대신증권 003540에 대신증권이 쓴 다른 회사 리포트 목표가 450,000원, 한화투자증권 003530에 98,000원이 섞였던 문제)
    try:
        KO = {v["stock"]: re.sub(r"\s+", "", v.get("ko") or "") for v in load("corps.json", {}).values() if v.get("stock")}
    except Exception:
        KO = {}
    own = [r for r in rows if KO.get(r["t"]) and r["b"].replace(" ", "") == KO[r["t"]]]
    if own:
        log(f"증권사 자기 종목으로 붙은 리포트 {len(own)}건 제외")
        rows = [r for r in rows if r not in own]
    # 종목별 요약: 증권사마다 90일 안의 가장 최근 리포트
    by = {}
    for r in rows:
        by.setdefault(r["t"], []).append(r)
    summ = {}
    c90 = (TODAY - dt.timedelta(days=90)).isoformat()
    for t, rs in by.items():
        rs.sort(key=lambda r: (r["d"], r["i"]))
        latest = {}
        for r in rs:
            if r["d"] >= c90:
                latest[r["b"]] = r
        tg = [r["p"] for r in latest.values() if r.get("p")]
        sc = [rating_score(r["o"]) for r in latest.values()]
        sc = [x for x in sc if x]
        # 최근 리포트 표: 같은 증권사 직전 리포트와 비교한 의견, 목표가 변화
        prev_by = {}
        hist = []
        for r in rs:
            p = prev_by.get(r["b"])
            s_now, s_prev = rating_score(r["o"]), rating_score(p["o"]) if p else None
            act = "init" if not p else ("up" if (s_now and s_prev and s_now < s_prev) else "down" if (s_now and s_prev and s_now > s_prev) else "main")
            hist.append({"d": r["d"], "b": r["b"], "a": r["a"], "o": r["o"], "po": p["o"] if p else None, "p": r.get("p"), "pp": p.get("p") if p else None,
                         "act": act, "ti": r["ti"], "en": TR.get(r["ti"]), "i": r["i"]})
            prev_by[r["b"]] = r
        summ[t] = {"tgt": round(sum(tg) / len(tg)) if tg else None, "hi": max(tg) if tg else None, "lo": min(tg) if tg else None,
                   "n": len(latest), "rec": round(sum(sc) / len(sc), 2) if sc else None,
                   "buy": sum(1 for x in sc if x <= 2), "hold": sum(1 for x in sc if x == 3), "sell": sum(1 for x in sc if x >= 4),
                   "hist": list(reversed(hist))[:15]}
    save("consensus_summary.json", summ)
    log(f"컨센서스 요약 {len(summ)}종목")


# ── 2. DART 공시 목록 ─────────────────────────────────────────────
NAME_EN = [  # 자주 나오는 공시 이름 (앞부분 일치)
    ("임원ㆍ주요주주특정증권등소유상황보고서", "Insider Ownership Report (Form 4 equivalent)"), ("최대주주등소유주식변동신고서", "Change in Largest Shareholder Holdings"),
    ("주식등의대량보유상황보고서", "5% Beneficial Ownership Report"), ("사업보고서", "Annual Report"), ("반기보고서", "Half-Year Report"), ("분기보고서", "Quarterly Report"),
    ("연결재무제표기준영업(잠정)실적(공정공시)", "Preliminary Consolidated Earnings"), ("영업(잠정)실적(공정공시)", "Preliminary Earnings"),
    ("매출액또는손익구조30%(대규모법인은15%)이상변경", "Change of 30% or More in Revenue or Profit"), ("현금ㆍ현물배당결정", "Cash Dividend Decision"),
    ("주요사항보고서(자기주식취득결정)", "Share Buyback Decision"), ("주요사항보고서(자기주식처분결정)", "Treasury Share Disposal Decision"), ("주식소각결정", "Share Cancellation Decision"),
    ("자기주식취득결과보고서", "Share Buyback Result"), ("단일판매ㆍ공급계약체결", "Single Sales or Supply Contract"), ("기업설명회(IR)개최(안내공시)", "Investor Relations Event"),
    ("주주총회소집결의", "Shareholder Meeting Resolution"), ("주식등의대량보유상황보고서(일반)", "5% Beneficial Ownership Report"), ("투자판단관련주요경영사항", "Material Business Matter"),
    ("타법인주식및출자증권취득결정", "Acquisition of Shares in Another Company"), ("유상증자결정", "Rights Offering Decision"), ("주요사항보고서(유상증자결정)", "Rights Offering Decision"),
    ("주요사항보고서(전환사채권발행결정)", "Convertible Bond Issuance"), ("전환청구권행사", "Conversion of Convertible Bonds"), ("기업가치제고계획", "Corporate Value-up Plan"),
    ("조회공시요구", "Exchange Inquiry"), ("풍문또는보도에대한해명", "Clarification of Rumor or Report"), ("감사보고서제출", "Audit Report Submission"),
]


def name_en(nm):
    raw = re.sub(r"\s+", " ", nm or "").strip()
    pre = ""
    m = re.match(r"^\[(기재정정|첨부정정|첨부추가|변경등록|연장결정|발행조건확정|정정명령부과|정정제출요구)\]", raw)
    if m:
        pre = {"기재정정": "[Amended] ", "첨부정정": "[Amended attachment] ", "첨부추가": "[Added attachment] "}.get(m.group(1), "[" + m.group(1) + "] ")
        raw = raw[m.end():]
    key = raw.replace(" ", "")
    for ko, en in NAME_EN:
        if key.startswith(ko):
            return pre + en
    return pre + (TR.get(raw) or raw)


def filings():
    if not DART_KEY:
        log("DART 키 없음, 공시 목록 건너뜀"); return
    store = load("filings_raw.json", {"last": None, "rows": []})
    rows = store["rows"]
    have = {r[2] for r in rows}
    start = (dt.date.fromisoformat(store["last"]) - dt.timedelta(days=2)) if store.get("last") else TODAY - dt.timedelta(days=89)
    calls = 0
    for cls in ("Y", "K"):
        page = 1
        while True:
            try:
                j = S.get("https://opendart.fss.or.kr/api/list.json", params={"crtfc_key": DART_KEY, "bgn_de": start.strftime("%Y%m%d"), "end_de": TODAY.strftime("%Y%m%d"),
                                                                            "corp_cls": cls, "page_no": page, "page_count": 100}, timeout=30).json()
            except Exception as e:
                log("DART 오류", e); time.sleep(3); continue
            calls += 1
            if j.get("status") == "020":
                log("DART 한도 초과"); break
            for x in j.get("list") or []:
                if x.get("stock_code") and x["rcept_no"] not in have:
                    have.add(x["rcept_no"])
                    rows.append([x["stock_code"], x["rcept_dt"], x["rcept_no"], re.sub(r"\s+", " ", x["report_nm"]).strip(), x.get("flr_nm", "")])
            if page >= int(j.get("total_page") or 0):
                break
            page += 1
            time.sleep(0.15)
    cut = (TODAY - dt.timedelta(days=95)).strftime("%Y%m%d")
    rows = [r for r in rows if r[1] >= cut]
    store = {"last": TODAY.isoformat(), "rows": rows}
    save("filings_raw.json", store)
    log(f"DART 공시 {len(rows)}건, 호출 {calls}건")
    # 사전에 없는 공시 이름 번역 (괄호 앞 기본 이름 기준)
    plain = [re.sub(r"^\[[^\]]+\]", "", r[3]).strip() for r in rows]
    translate([p for p in plain if not any(p.replace(" ", "").startswith(k) for k, _ in NAME_EN)])
    by = {}
    for t, d, no, nm, who in sorted(rows, key=lambda r: (r[1], r[2]), reverse=True):
        lst = by.setdefault(t, [])
        if len(lst) < 60:
            lst.append([d, no, nm, name_en(nm), who])
    save("filings.json", by)
    # 홈 Major Filings: 주주환원, 실적, 자금조달, 대형 계약 공시 (최근 7일, 최신순 80건)
    MAJOR = ("현금ㆍ현물배당결정", "자기주식취득결정", "주식소각결정", "기업가치제고계획", "영업(잠정)실적", "유상증자결정", "전환사채권발행결정", "신주인수권부사채권발행결정",
             "단일판매ㆍ공급계약체결", "타법인주식및출자증권취득결정", "주식분할결정", "무상증자결정", "자기주식처분결정", "회사합병결정", "회사분할결정", "공개매수")
    c7 = (TODAY - dt.timedelta(days=7)).strftime("%Y%m%d")
    major = [[r[1], r[0], r[2], name_en(r[3])] for r in sorted(rows, key=lambda r: (r[1], r[2]), reverse=True)
             if r[1] >= c7 and any(k in r[3].replace(" ", "") for k in MAJOR) and not r[3].startswith("[기재정정]")][:80]
    with open("docs/filings_major.json", "w", encoding="utf-8") as f:
        json.dump({"updated": dt.datetime.now(KST).isoformat(timespec="minutes"), "rows": major}, f, ensure_ascii=False, separators=(",", ":"))
    # 홈 Earnings Release: 최근 14일 잠정실적 공시
    c14 = (TODAY - dt.timedelta(days=14)).strftime("%Y%m%d")
    earn = sorted({(r[1], r[0]) for r in rows if r[1] >= c14 and "잠정)실적" in r[3].replace(" ", "")}, reverse=True)
    os.makedirs("docs", exist_ok=True)
    with open("docs/earnings.json", "w", encoding="utf-8") as f:
        json.dump({"updated": dt.datetime.now(KST).isoformat(timespec="minutes"), "rows": [[d, t] for d, t in earn]}, f, separators=(",", ":"))
    log(f"잠정실적 공시 {len(earn)}건")


if __name__ == "__main__":
    for step in (consensus, filings):
        try:
            step()
        except Exception as e:
            log(f"{step.__name__} 실패: {e}")
