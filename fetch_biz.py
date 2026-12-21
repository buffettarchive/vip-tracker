#!/usr/bin/env python3
"""
fetch_biz.py - 사업보고서의 부문별, 지역별 매출 (종목 페이지 Revenue Breakdown, Finviz Sankey의 왼쪽 칸)과 사업 개요 글

  1. DART 공시 목록에서 상장사 최근 사업보고서(A001) 접수번호를 모음
  2. 보고서 본문(document.xml)에서 'II. 사업의 내용'의 '주요 제품 및 서비스', '매출 및 수주상황' 절을 잘라 bizlib로 매출 표를 읽음
     (세부 행의 합이 표의 합계와 맞는 표만, bizlib 규칙)
  3. 표 합계가 DART 재무제표 매출액(stmtlib)과 2% 안에서 맞을 때만 채택 (빌드 단계 build_stocks.py에서 다시 확인)
  4. '1. 사업의 개요' 앞부분 글은 같은 업종 비슷한 회사 찾기(peerlib)에 씀

출력: screener_cache/biz_seg.json  {종목: {"fy", "rcept", "total", "seg": [[이름, 금액]], "reg": [[이름, 금액]]}}
      screener_cache/biz_text.json {종목: 사업 개요 앞부분}
      screener_cache/biz_state.json (처리한 접수번호)
"""
import datetime as dt
import io
import json
import os
import re
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

import requests

sys.path.insert(0, ".")
import bizlib

KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()
KEY = os.environ.get("DART_API_KEY", "")
DART = "https://opendart.fss.or.kr/api"
BUDGET = int(os.environ.get("BIZ_BUDGET", "700"))
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0"
CALLS = [0]


def log(*a):
    print(dt.datetime.now(KST).strftime("%H:%M:%S"), *a, flush=True)


def load(p, d):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return d


def save(p, o):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, separators=(",", ":"))


def dart(ep, **p):
    CALLS[0] += 1
    p["crtfc_key"] = KEY
    for i in range(3):
        try:
            r = S.get(f"{DART}/{ep}", params=p, timeout=60)
            return r.json() if ep.endswith(".json") else r
        except Exception:
            time.sleep(2 + 3 * i)
    return {} if ep.endswith(".json") else None


def annual_reports():
    """최근 사업보고서: {종목코드: (접수일, 접수번호, 보고서명)}. 검색 기간 제한(3개월) 때문에 나눠서 조회"""
    out = {}
    y = TODAY.year
    wins = [(f"{y}0101", f"{y}0331"), (f"{y}0401", f"{y}0630"), (f"{y - 1}0101", f"{y - 1}0331"), (f"{y - 1}0401", f"{y - 1}0630")]
    for b, e in wins:
        if b > TODAY.strftime("%Y%m%d"):
            continue
        for page in range(1, 60):
            j = dart("list.json", bgn_de=b, end_de=min(e, TODAY.strftime("%Y%m%d")), pblntf_detail_ty="A001", page_no=page, page_count=100)
            for x in j.get("list") or []:
                t = x.get("stock_code")
                if not t:
                    continue
                cur = out.get(t)
                if not cur or x["rcept_no"] > cur[1]:
                    out[t] = (x["rcept_dt"], x["rcept_no"], x["report_nm"])
            if page >= int(j.get("total_page") or 1):
                break
    return out


def doc(rno):
    r = dart("document.xml", rcept_no=rno)
    if r is None or getattr(r, "content", b"")[:2] != b"PK":
        return None
    try:
        z = zipfile.ZipFile(io.BytesIO(r.content))
        raw = z.read(max(z.namelist(), key=lambda n: z.getinfo(n).file_size))
    except Exception:
        return None
    for enc in ("utf-8", "euc-kr", "cp949"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", "ignore")


def section(x, *keys):
    """제목(TITLE)에 keys 중 하나가 들어간 절의 본문 (다음 같은 수준 제목 전까지)"""
    titles = list(re.finditer(r"<TITLE[^>]*>(.*?)</TITLE>", x, flags=re.S | re.I))
    for i, m in enumerate(titles):
        name = re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", m.group(1)))
        if any(k in name for k in keys):
            end = titles[i + 1].start() if i + 1 < len(titles) else len(x)
            return x[m.end():end]
    return ""


def pick_period(periods, fy):
    """사업연도 열: 머리글에 그 해(2025)나 '당기'가 있는 열, 없으면 '제N기'의 N이 가장 큰 열, 그것도 없으면 첫 열"""
    for i, p in enumerate(periods):
        if str(fy) in p and not re.search(r"전기|전전기", p):
            return i
    for i, p in enumerate(periods):
        if "당기" in p:
            return i
    nums = [(int(m.group(1)), i) for i, p in enumerate(periods) for m in [re.search(r"제\s*(\d+)\s*기", p)] if m]
    return max(nums)[1] if nums else 0


def best(tbls, fy):
    """여러 매출 표에서 부문 보기와 지역 보기를 하나씩: 항목 수가 2~15개이고 합계가 가장 큰 표의 사업연도 열"""
    seg = reg = None
    for t in tbls:
        i = pick_period(t["periods"], fy)
        for kind, items in bizlib.views(t):
            if not 2 <= len(items) <= 15 or any(not re.search(r"[A-Za-z가-힣]", k) for k, _, _ in items):
                continue
            tot = t["total"][i]
            cand = {"total": tot, "period": t["periods"][i], "items": [[k, v[i]] for k, v, _ in items if v[i]]}
            if kind == "seg" and (seg is None or tot > seg["total"]):
                seg = cand
            if kind == "reg" and (reg is None or tot > reg["total"]):
                reg = cand
    return seg, reg


def one(t, rep):
    d, rno, nm = rep
    x = doc(rno)
    if x is None:
        return t, None, None
    sec = section(x, "매출및수주", "매출에관한사항", "매출현황") + section(x, "주요제품및서비스", "주요제품", "주요상품")
    tbls = bizlib.tables(sec) if sec else []
    fy = re.search(r"\((20\d{2})\.\d{2}\)", nm)
    fy = int(fy.group(1)) if fy else int(d[:4]) - 1
    seg, reg = best(tbls, fy)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", section(x, "사업의개요")))[:2500].strip()
    return t, {"fy": fy, "rcept": rno, "seg": seg, "reg": reg, "v": 2}, text


REG_EN = {"수출": "Exports", "내수": "Domestic", "국내": "Domestic", "해외": "Overseas", "국외": "Overseas", "미국": "United States", "미주": "Americas", "북미": "North America", "남미": "South America",
          "중국": "China", "일본": "Japan", "유럽": "Europe", "구주": "Europe", "아시아": "Asia", "동남아": "Southeast Asia", "중동": "Middle East", "아프리카": "Africa", "대만": "Taiwan",
          "홍콩": "Hong Kong", "베트남": "Vietnam", "인도": "India", "인도네시아": "Indonesia", "영국": "United Kingdom", "독일": "Germany", "프랑스": "France", "러시아": "Russia",
          "호주": "Australia", "캐나다": "Canada", "멕시코": "Mexico", "브라질": "Brazil", "태국": "Thailand", "싱가포르": "Singapore", "말레이시아": "Malaysia", "필리핀": "Philippines",
          "한국": "Korea", "기타": "Other", "기타지역": "Other regions", "기타국가": "Other countries", "기타해외": "Other overseas", "중남미": "Latin America", "오세아니아": "Oceania",
          "직수출": "Direct exports", "간접수출": "Indirect exports", "로컬": "Local", "튀르키예": "Turkey", "터키": "Turkey"}


def translate(names, cache):
    """부문, 지역 이름 영문화: 지역은 사전, 나머지는 DeepL (DEEPL_API_KEY가 있을 때, 결과는 cache에 저장)"""
    key = os.environ.get("DEEPL_API_KEY", "")
    todo = [n for n in dict.fromkeys(names) if n not in cache and re.search(r"[가-힣]", n)]
    for n in list(todo):
        k = re.sub(r"\s+", "", n)
        if k in REG_EN:
            cache[n] = REG_EN[k]; todo.remove(n)
    if not key or not todo:
        return
    host = "https://api-free.deepl.com" if key.endswith(":fx") else "https://api.deepl.com"
    for i in range(0, min(len(todo), 3000), 50):
        chunk = todo[i:i + 50]
        try:
            r = S.post(host + "/v2/translate", headers={"Authorization": "DeepL-Auth-Key " + key},
                       data=[("text", t) for t in chunk] + [("source_lang", "KO"), ("target_lang", "EN-US")], timeout=60)
            if r.status_code != 200:
                log("DeepL", r.status_code); return
            for t, x in zip(chunk, r.json().get("translations", [])):
                if x.get("text") and not re.search(r"[가-힣]", x["text"]):
                    cache[t] = x["text"].replace("·", ", ").replace('"', "")
        except Exception as e:
            log("DeepL 오류", e); return


def main():
    if not KEY:
        log("DART_API_KEY 없음"); return
    st = load("screener_cache/biz_state.json", {})
    segs = load("screener_cache/biz_seg.json", {})
    texts = load("screener_cache/biz_text.json", {})
    reps = annual_reports()
    log(f"사업보고서 {len(reps)}건, 목록 호출 {CALLS[0]}건")
    # 새 보고서, 그리고 예전 규칙(v1)으로 읽은 보고서
    todo = [(t, r) for t, r in sorted(reps.items(), key=lambda kv: kv[1][1], reverse=True) if st.get(t) != r[1] or (t in segs and segs[t].get("v") != 2)]
    todo = todo[:max(0, BUDGET - CALLS[0])]
    log(f"새로 읽을 보고서 {len(todo)}건")
    n_seg = n_reg = 0
    with ThreadPoolExecutor(4) as ex:
        for t, res, text in ex.map(lambda a: one(*a), todo):
            st[t] = reps[t][1]
            if res is None:
                continue
            if res["seg"] or res["reg"]:
                segs[t] = res
                n_seg += bool(res["seg"]); n_reg += bool(res["reg"])
            else:
                segs.pop(t, None)
            if text:
                texts[t] = text
    en = load("screener_cache/biz_en.json", {})
    translate([it[0] for v in segs.values() for k in ("seg", "reg") for it in ((v.get(k) or {}).get("items") or [])], en)
    save("screener_cache/biz_en.json", en)
    save("screener_cache/biz_seg.json", segs)
    save("screener_cache/biz_text.json", texts)
    save("screener_cache/biz_state.json", st)
    log(f"부문 표 {n_seg}건, 지역 표 {n_reg}건 (누적 {len(segs)}곳), 개요 {len(texts)}곳, DART 호출 {CALLS[0]}건")


if __name__ == "__main__":
    main()
