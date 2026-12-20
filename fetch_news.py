"""fetch_news.py - News 페이지(Finviz News 배치)용 뉴스와 리서치 목록

네이버 증권 모바일 뉴스(front-api/news/category)의 주요 뉴스, 많이 본 뉴스, 해외 증시 뉴스.
영문 제목은 DeepL로 번역해 screener_cache/news_tr.json에 캐시 (한 번에 TR_MAX건까지, 무료 한도 보호).
오른쪽 열(Finviz의 Blogs 자리)은 증권사 리포트 제목: screener_cache/consensus_summary.json의 최근 리포트.
출력: docs/news.json
"""
import datetime as dt
import json
import os
import re
import time

import requests

DEEPL = os.environ.get("DEEPL_API_KEY", "")
TR_MAX = int(os.environ.get("NEWS_TR_MAX", "300"))
KST = dt.timezone(dt.timedelta(hours=9))
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
CATS = [("market", "mainnews", 3), ("stocks", "ranknews", 2), ("breaking", "flashnews", 2)]


def load(p, d):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return d


def save(p, o):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, separators=(",", ":"))


def epoch(s):
    """네이버 일시(20261221 0712 또는 2026-12-21 07:12:00 등)를 epoch 초로"""
    d = re.sub(r"[^\d]", "", str(s or ""))
    if len(d) < 12:
        return None
    try:
        return int(dt.datetime(int(d[:4]), int(d[4:6]), int(d[6:8]), int(d[8:10]), int(d[10:12]), tzinfo=KST).timestamp())
    except ValueError:
        return None


def fetch(cat, pages):
    out = []
    for p in range(1, pages + 1):
        try:
            j = S.get("https://m.stock.naver.com/front-api/news/category", params={"category": cat, "page": p, "pageSize": 20}, timeout=20).json()
        except Exception as e:
            print(cat, "실패", e)
            break
        res = j.get("result") if isinstance(j, dict) else j
        if isinstance(res, dict):
            res = res.get("list") or res.get("items") or []
        if p == 1 and res:
            print(cat, "표본 키", sorted(res[0].keys()))
        for x in res or []:
            title = (x.get("title") or x.get("tit") or "").strip()
            oid, aid = x.get("officeId") or x.get("oid"), x.get("articleId") or x.get("aid")
            when = epoch(x.get("datetime") or x.get("dt") or x.get("date") or x.get("createdAt"))
            if not title or not oid or not aid:
                continue
            title = re.sub(r"<[^>]+>|&quot;|&#39;", "", title)
            out.append({"t": when, "o": (x.get("officeName") or x.get("ohnm") or "").strip(), "ko": title,
                        "u": f"https://n.news.naver.com/mnews/article/{oid}/{aid}"})
        if not res:
            break
        time.sleep(0.3)
    return out


def translate(texts, tr):
    todo = [t for t in dict.fromkeys(texts) if t and t not in tr][:TR_MAX]
    if not todo or not DEEPL:
        return 0
    host = "https://api-free.deepl.com" if DEEPL.endswith(":fx") else "https://api.deepl.com"
    # 월 한도 보호: 이번 달 사용량이 한도의 90%를 넘으면 이번 실행은 번역하지 않음
    try:
        u = S.get(host + "/v2/usage", headers={"Authorization": "DeepL-Auth-Key " + DEEPL}, timeout=15).json()
        used, lim = u.get("character_count", 0), u.get("character_limit") or 0
        print(f"DeepL 사용량 {used:,}/{lim:,}")
        if lim and used + sum(len(t) for t in todo) > lim * 0.9:
            print("DeepL 월 한도 90% 도달, 번역 건너뜀")
            return 0
    except Exception as e:
        print("DeepL 사용량 확인 실패", e)
    n = 0
    for i in range(0, len(todo), 40):
        chunk = todo[i:i + 40]
        try:
            r = S.post(host + "/v2/translate", headers={"Authorization": "DeepL-Auth-Key " + DEEPL},
                       data=[("text", t) for t in chunk] + [("source_lang", "KO"), ("target_lang", "EN-US")], timeout=30)
            if r.status_code != 200:
                print("DeepL", r.status_code, r.text[:200])
                break
            for t, x in zip(chunk, r.json().get("translations", [])):
                tr[t] = [x.get("text") or "", int(time.time())]
                n += 1
        except Exception as e:
            print("DeepL 오류", e)
            break
    return n


def main():
    tr = load("screener_cache/news_tr.json", {})
    out = {"updated": dt.datetime.now(KST).isoformat(timespec="minutes")}
    allk = []
    for key, cat, pages in CATS:
        items = fetch(cat, pages)
        items.sort(key=lambda x: x["t"] or 0, reverse=True)
        out[key] = items[:60]
        allk += [x["ko"] for x in out[key]]
        print(key, len(items))
    for key, _, _ in CATS:
        for x in out[key]:
            x["en"] = (tr.get(x["ko"]) or [None])[0]
        out[key] = [[x["t"], x["o"], x["ko"], x["en"], x["u"]] for x in out[key]]
    # 증권사 리포트 (최근 7일, 최신 순)
    cs = load("screener_cache/consensus_summary.json", {}) or {}
    names = {}
    scr = load("docs/screener.json", {})
    if scr:
        f = scr["meta"]["fields"]
        for r in scr["rows"]:
            names[r[f.index("t")]] = r[f.index("name")]
    rs = []
    for t, v in cs.items():
        for h in v.get("hist") or []:
            i = str(h.get("i") or "")
            url = f"https://m.stock.naver.com/research/company/{i[1:]}" if i.startswith("n") else (f"https://consensus.hankyung.com/analysis/downpdf?report_idx={i}" if i else "")
            rs.append([h.get("d"), h.get("b"), t, names.get(t, ""), h.get("ti"), h.get("en"), url, h.get("o"), h.get("p")])
    rs.sort(key=lambda r: (r[0] or "", r[2]), reverse=True)
    rs = rs[:80]
    # 번역: 리포트 제목(번역본이 없는 것)과 뉴스 제목을 한 번에. 리포트는 하루에 수십 건이라 먼저 넣음
    n = translate([r[4] for r in rs if r[4] and not r[5]] + allk, tr)
    for key, _, _ in CATS:
        for x in out[key]:
            x[3] = x[3] or (tr.get(x[2]) or [None])[0]
    for r in rs:
        r[5] = r[5] or (tr.get(r[4]) or [None])[0]
    out["research"] = rs
    save("docs/news.json", out)
    # 번역 캐시는 30일 지난 것을 지움
    cut = time.time() - 30 * 86400
    save("screener_cache/news_tr.json", {k: v for k, v in tr.items() if (v[1] if isinstance(v, list) else 0) >= cut})
    print(f"번역 {n}건, 리포트 {len(out['research'])}건")


if __name__ == "__main__":
    main()
