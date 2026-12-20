"""fetch_class.py - 네이버 증권 업종 분류(WICS 기반 79개 업종)를 종목별로 저장

KSIC(통계청 산업분류)는 삼성전자를 통신장비 제조업으로 묶는 등 투자 관점의 분류와 맞지 않아
업종과 피어그룹의 바탕을 네이버 업종으로 바꿈.
출력: screener_cache/upjong.json  {"asof": "YYYY-MM-DD", "names": {no: 업종명}, "map": {종목코드: no}}
"""
import datetime as dt
import json
import os
import re
import sys
import time

import requests

CACHE = "screener_cache"
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
BASE = "https://finance.naver.com/sise/"


def get(url):
    for i in range(3):
        try:
            r = S.get(url, timeout=20)
            r.encoding = "euc-kr"
            if r.ok:
                return r.text
        except Exception:
            pass
        time.sleep(2 + i * 3)
    return ""


def jget(url):
    for i in range(3):
        try:
            r = S.get(url, timeout=20)
            if r.ok:
                return r.json()
        except Exception:
            pass
        time.sleep(2 + i * 3)
    return None


def groups_api():
    """모바일 증권 API의 업종 목록과 구성 종목"""
    j = jget("https://m.stock.naver.com/api/stocks/industry?page=1&pageSize=200")
    print("업종 목록 응답", str(j)[:400])
    lst = []
    if isinstance(j, dict):
        for k in ("groups", "industries", "result", "list"):
            if isinstance(j.get(k), list):
                lst = j[k]
                break
    elif isinstance(j, list):
        lst = j
    groups = {}
    for g in lst:
        no = str(g.get("no") or g.get("industryCode") or g.get("code") or "")
        nm = g.get("name") or g.get("industryName") or ""
        if no and nm:
            groups[no] = re.sub(r"\s+", "", nm)
    mp = {}
    for no in groups:
        page = 1
        while page < 20:
            j = jget(f"https://m.stock.naver.com/api/stocks/industry/{no}?page={page}&pageSize=100")
            if page == 1 and no == next(iter(groups)):
                print("구성 종목 응답", str(j)[:400])
            st = (j or {}).get("stocks") or []
            for x in st:
                c = x.get("itemCode") or x.get("code")
                if c:
                    mp[c] = no
            if len(st) < 100:
                break
            page += 1
        time.sleep(0.2)
    return groups, mp


def main():
    groups, mp = groups_api()
    print(f"API: 업종 {len(groups)}개, 종목 {len(mp)}개")
    if len(groups) < 50 or len(mp) < 2000:
        sys.exit("업종 분류를 충분히 받지 못함, 저장하지 않음")
    for no, nm in groups.items():
        print(no, nm, sum(1 for v in mp.values() if v == no))
    out = {"asof": dt.date.today().isoformat(), "names": groups, "map": mp}
    with open(os.path.join(CACHE, "upjong.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"업종 {len(groups)}개, 종목 {len(mp)}개")


if __name__ == "__main__":
    main()
