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


def main():
    html = get(BASE + "sise_group.naver?type=upjong")
    groups = dict((no, re.sub(r"\s+", "", nm)) for no, nm in re.findall(r'sise_group_detail\.naver\?type=upjong&(?:amp;)?no=(\d+)"[^>]*>([^<]+)</a>', html))
    if len(groups) < 50:
        i = html.find("upjong")
        sys.exit(f"업종 목록을 읽지 못함 ({len(groups)}개, 본문 {len(html)}자) {html[max(0, i - 200):i + 300]!r}")
    mp = {}
    for no, nm in groups.items():
        page = get(BASE + f"sise_group_detail.naver?type=upjong&no={no}")
        codes = set(re.findall(r'/item/main\.naver\?code=(\d{6})', page))
        for c in codes:
            mp[c] = no
        print(f"{no} {nm} {len(codes)}")
        time.sleep(0.3)
    if len(mp) < 2000:
        sys.exit(f"분류된 종목이 너무 적음 ({len(mp)}개), 저장하지 않음")
    out = {"asof": dt.date.today().isoformat(), "names": groups, "map": mp}
    with open(os.path.join(CACHE, "upjong.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"업종 {len(groups)}개, 종목 {len(mp)}개")


if __name__ == "__main__":
    main()
