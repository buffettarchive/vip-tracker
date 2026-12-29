"""fetch_ewy.py - iShares MSCI South Korea ETF (EWY) 보유 종목과 비중 -> docs/ewy.json

iShares 공식 보유 종목 CSV. 받지 못하거나 형식이 다르면 기존 파일을 그대로 둔다 (잘못된 비중을 내지 않게).
출력: {"asof": "YYYY-MM-DD", "n": 보유 종목 수, "w": {"005930": 22.1, ...}}  (w는 비중 %, 주식만)
"""
import csv
import datetime as dt
import io
import json
import re
import sys

import requests

URL = "https://www.ishares.com/us/products/239681/ishares-msci-south-korea-etf/1467271812596.ajax"
OUT = "docs/ewy.json"


def main():
    H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36", "Accept": "text/csv,text/html,*/*"}
    # 상품 페이지에서 보유 종목 CSV 링크를 찾음 (주소의 이름 부분이 바뀌어도 되게)
    url = None
    try:
        pg = requests.get("https://www.ishares.com/us/products/239681/", headers=H, timeout=60)
        m = re.search(r'href="([^"]*\.ajax\?fileType=csv[^"]*dataType=fund[^"]*)"', pg.text)
        if m:
            url = "https://www.ishares.com" + m.group(1).replace("&amp;", "&") if m.group(1).startswith("/") else m.group(1).replace("&amp;", "&")
        print("상품 페이지", pg.status_code, pg.url, "CSV 링크", url)
    except Exception as e:
        print("상품 페이지 실패", e)
    cands = ([url] if url else []) + [f"https://www.ishares.com/us/products/239681/{slug}/1467271812596.ajax?fileType=csv&fileName=EWY_holdings&dataType=fund"
                                      for slug in ("ishares-msci-south-korea-capped-etf", "ishares-msci-south-korea-etf", "fund")]
    r = None
    for u in cands:
        try:
            r = requests.get(u, headers=H, timeout=60)
        except Exception as e:
            print("실패", u, e)
            continue
        print("HTTP", r.status_code, len(r.text), u, repr(r.text[:80]))
        if r.status_code == 200 and "Ticker," in r.text[:5000]:
            break
    if r is None:
        sys.exit(0)
    if r.status_code != 200:
        sys.exit(0)
    text = r.text.lstrip("\ufeff")
    lines = text.splitlines()
    asof = None
    for ln in lines[:12]:
        m = re.search(r'Fund Holdings as of,"?([A-Za-z]{3} \d{1,2}, \d{4})', ln)
        if m:
            asof = dt.datetime.strptime(m.group(1), "%b %d, %Y").date().isoformat()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("Ticker,")), None)
    if start is None:
        print("형식이 다름: Ticker 머리 행 없음")
        sys.exit(0)
    w, total = {}, 0.0
    for row in csv.DictReader(io.StringIO("\n".join(lines[start:]))):
        t = (row.get("Ticker") or "").strip()
        if (row.get("Asset Class") or "").strip() != "Equity":
            continue
        try:
            wt = float((row.get("Weight (%)") or "").replace(",", ""))
        except ValueError:
            continue
        total += wt
        if re.fullmatch(r"\d{1,6}", t):
            w[t.zfill(6)] = round(wt, 2)
        elif re.fullmatch(r"[0-9A-Z]{6}", t):
            w[t] = round(wt, 2)
    # 점검: 주식 비중 합이 90~101%이고 종목이 30곳 이상이어야 씀
    print(f"종목 {len(w)}곳, 주식 비중 합 {total:.2f}%, 기준일 {asof}")
    if len(w) < 30 or not (90 <= total <= 101) or not asof:
        print("점검 실패: 파일을 바꾸지 않음")
        sys.exit(0)
    json.dump({"asof": asof, "n": len(w), "w": dict(sorted(w.items(), key=lambda x: -x[1]))}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("상위", list(w.items())[:5])


if __name__ == "__main__":
    main()
