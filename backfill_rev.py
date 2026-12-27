"""backfill_rev.py - 수출 추적 종목의 과거 분기 매출 (DART 주요계정, 2015년부터)

build_screener.py의 fin3 캐시는 최근 두 해 보고서뿐이라 종목별 수출 추적(build_export_co.py)의 매출이 2024년 1분기부터만 있었다.
DART 다중회사 주요계정(fnlttMultiAcnt)을 2015~2024년 분기, 반기, 3분기, 사업보고서로 받아 screener_cache/rev3_<연도>_<보고서>.json에 쌓는다.
형식은 fin3와 같고(parse_multi), 이미 받은 회사는 다시 부르지 않는다. 환경 변수 DART_API_KEY, REV_FROM(기본 2015)
"""
import json
import os
import sys

os.environ.setdefault("DART_BUDGET", "3000")
os.environ.setdefault("DART_MINUTES", "150")
import build_screener as B

C = "screener_cache"
YEAR_FROM = int(os.environ.get("REV_FROM", "2015"))
YEAR_TO = 2024


def main():
    if not B.DART_KEY:
        sys.exit("DART_API_KEY 없음")
    items = json.load(open("exports_companies.json", encoding="utf-8"))["items"]
    want = {c["t"] for it in items for c in it.get("co", [])}
    corps = json.load(open(f"{C}/corps.json", encoding="utf-8"))
    codes = sorted(cc for cc, v in corps.items() if v.get("stock") in want)
    B.log(f"수출 추적 종목 {len(want)}개, DART 고유번호 {len(codes)}개, {YEAR_FROM}~{YEAR_TO}")
    for y in range(YEAR_TO, YEAR_FROM - 1, -1):
        for rc in ("11011", "11014", "11012", "11013"):
            name = f"rev3_{y}_{rc}.json"
            cache = B.load(name, {})
            todo = [c for c in codes if c not in cache]
            for i in range(0, len(todo), 20):
                chunk = todo[i:i + 20]
                j = B.dart("fnlttMultiAcnt.json", corp_code=",".join(chunk), bsns_year=str(y), reprt_code=rc)
                if j is None:
                    B.save(name, cache)
                    B.log(f"한도나 시간 초과로 {y} {rc}에서 멈춤, 다음 실행에서 이어서")
                    return
                got = B.parse_multi(j.get("list", []) or [])
                for c in chunk:
                    cache[c] = got.get(c) or {"_empty": "none"}
            B.save(name, cache)
            B.log(f"{y} {rc}: {sum(1 for v in cache.values() if not v.get('_empty'))}/{len(codes)}곳, 호출 누계 {B._calls}")


if __name__ == "__main__":
    main()
