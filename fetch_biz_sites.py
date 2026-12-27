#!/usr/bin/env python3
"""
fetch_biz_sites.py - 사업보고서의 생산 및 설비(공장, 사업장 소재지)와 주요 제품 글, 기업개황의 본사 주소

수출통계 2단계(기업별 수출 추정)의 사업장 근거. 관세청 시군구별 수출은 제조장소 기준이라 공장 위치가 필요하다.
  1. DART 공시 목록에서 최근 사업보고서(A001) 접수번호 (fetch_biz.annual_reports)
  2. document.xml에서 '생산 및 설비' 절과 '주요 제품' 절의 글 (표 숫자는 빼고 이름, 주소 글만)
  3. company.json 기업개황의 본사 주소(adres)
지역 매칭(시도, 시군구)은 build_exports_company_map.py에서 한다 (원문 글을 보관해 매칭 규칙을 바꿔도 다시 받지 않게).

대상: 제조업(KSIC 10~34) 상장사 + 비제조업 수출 기업 목록(NONMFG). 처리한 접수번호는 다시 받지 않는다.
출력: exports_cache/biz_sites.json {종목: {"rcept", "fy", "report", "fac", "prod", "adres", "corp"}}
환경 변수: DART_API_KEY, SITES_BUDGET (이번 실행 document.xml 상한, 기본 1800)
"""
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, ".")
import fetch_biz as fb

OUT = "exports_cache/biz_sites.json"
BUDGET = int(os.environ.get("SITES_BUDGET", "1800"))
# 지주, 도소매, IT서비스로 분류되지만 종속회사나 사업부가 제조, 수출하는 회사 (참고 체크리스트에서 확인된 곳)
NONMFG = {"052400", "086520", "095340"}


def log(*a):
    print("[biz_sites]", *a, flush=True)


def strip(xml):
    t = re.sub(r"<[^>]+>", " ", xml)
    t = re.sub(r"&nbsp;|&#160;", " ", t)
    t = re.sub(r"(?<![가-힣A-Za-z])[\d.,%()\-+/~]+(?![가-힣A-Za-z])", " ", t)   # 표의 숫자 칸
    return re.sub(r"\s+", " ", t).strip()


def facility(x):
    """'생산 및 설비' 절: 그 제목부터 매출, 수주, 연구개발 등 다음 큰 절 제목 전까지 (하위 제목이 있어도 이어서)"""
    titles = list(re.finditer(r"<TITLE[^>]*>(.*?)</TITLE>", x, flags=re.S | re.I))
    names = [re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", m.group(1))) for m in titles]
    for i, n in enumerate(names):
        if any(k in n for k in ("생산및설비", "생산설비", "원재료및생산설비", "생산능력")):
            end = len(x)
            for j in range(i + 1, len(titles)):
                if any(k in names[j] for k in ("매출", "수주", "연구개발", "위험관리", "파생상품", "주요계약", "그밖에", "기타참고")):
                    end = titles[j].start()
                    break
            return x[titles[i].end():min(end, titles[i].end() + 400000)]
    return ""


def one(t, rep, corp):
    d, rno, nm = rep
    x = fb.doc(rno)
    if x is None:
        return t, None
    fy = re.search(r"\((20\d{2})\.\d{2}\)", nm)
    fy = int(fy.group(1)) if fy else int(d[:4]) - 1
    fac = strip(facility(x))[:7000]
    prod = strip(fb.section(x, "주요제품및서비스", "주요제품", "주요상품") or fb.section(x, "사업의개요"))[:2500]
    adres = ""
    j = fb.dart("company.json", corp_code=corp) if corp else {}
    if isinstance(j, dict) and j.get("status") == "000":
        adres = (j.get("adres") or "").strip()
    return t, {"rcept": rno, "fy": fy, "report": nm, "fac": fac, "prod": prod, "adres": adres, "corp": corp}


def main():
    if not fb.KEY:
        log("DART_API_KEY 없음")
        return
    corps = fb.load("screener_cache/corps.json", {})
    comp = fb.load("screener_cache/company.json", {})
    st2cc = {v["stock"]: k for k, v in corps.items() if v.get("stock")}
    sc = json.load(open("docs/screener.json", encoding="utf-8"))
    codes = [r[0] for r in sc["rows"]]
    def mfg(t):
        ind = (comp.get(st2cc.get(t, "")) or {}).get("ind") or ""
        return ind[:2].isdigit() and 10 <= int(ind[:2]) <= 34
    uni = [t for t in codes if mfg(t) or t in NONMFG]
    out = fb.load(OUT, {})
    reps = fb.annual_reports()
    todo = [t for t in uni if t in reps and (out.get(t) or {}).get("rcept") != reps[t][1]]
    log(f"대상 {len(uni)}곳, 사업보고서 있음 {sum(1 for t in uni if t in reps)}곳, 새로 받을 곳 {len(todo)}곳, 목록 호출 {fb.CALLS[0]}건")
    todo = todo[:BUDGET]
    done = 0
    t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        for t, v in ex.map(lambda t: one(t, reps[t], st2cc.get(t)), todo):
            if v:
                out[t] = v
                done += 1
            if done and done % 100 == 0:
                fb.save(OUT, out)
                log(f"{done}/{len(todo)} ({time.time() - t0:.0f}초)")
    fb.save(OUT, out)
    nf = sum(1 for v in out.values() if v.get("fac"))
    na = sum(1 for v in out.values() if v.get("adres"))
    log(f"받음 {done}곳, 누적 {len(out)}곳 (생산설비 글 {nf}, 본사 주소 {na}), DART 호출 {fb.CALLS[0]}건")


if __name__ == "__main__":
    main()
