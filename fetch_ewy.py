"""fetch_ewy.py - iShares MSCI South Korea ETF (EWY) 보유 종목 비중 -> docs/ewy.json

공식 공개 자료인 SEC EDGAR의 N-PORT 보고서(펀드가 SEC에 내는 보유 종목 보고)를 씀.
  1) www.sec.gov/files/company_tickers_mf.json 에서 EWY의 CIK, series id
  2) data.sec.gov/submissions/CIK##########.json 에서 NPORT-P 제출 목록 (최신순)
  3) 각 제출의 primary_doc.xml에서 seriesId가 EWY인 것 하나: 보유 종목 ISIN(KR7xxxxxx...)과 pctVal(순자산 대비 %)
SEC 규칙대로 User-Agent에 연락처를 넣고 초당 10건 안으로 부른다. 점검을 통과하지 못하면 기존 파일을 그대로 둔다.
출력: {"asof": 보고 기준일, "n": 종목 수, "w": {"005930": 22.1, ...}}
"""
import json
import re
import sys
import time
import xml.etree.ElementTree as ET

import requests

UA = {"User-Agent": "koreanstocks.net data contact@koreanstocks.net", "Accept-Encoding": "gzip, deflate"}
OUT = "docs/ewy.json"


def get(url, **kw):
    time.sleep(0.15)
    r = requests.get(url, headers=UA, timeout=60, **kw)
    r.raise_for_status()
    return r


def local(tag):
    return tag.split("}", 1)[-1]


def main():
    mf = get("https://www.sec.gov/files/company_tickers_mf.json").json()
    f = mf["fields"]
    row = next((dict(zip(f, x)) for x in mf["data"] if dict(zip(f, x)).get("symbol") == "EWY"), None)
    if not row:
        print("EWY를 찾지 못함")
        sys.exit(0)
    cik, sid = int(row["cik"]), row["seriesId"]
    print("CIK", cik, "series", sid)
    sub = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").json()
    rec = sub["filings"]["recent"]
    cands = [(rec["accessionNumber"][i], rec["reportDate"][i], rec["primaryDocument"][i]) for i in range(len(rec["form"])) if rec["form"][i] == "NPORT-P"]
    print("NPORT-P 제출", len(cands))
    for acc, rdate, doc in cands[:400]:
        url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/primary_doc.xml"
        try:
            x = get(url).content
        except Exception as e:
            print("실패", acc, e)
            continue
        if sid.encode() not in x[:20000]:
            continue
        root = ET.fromstring(x)
        w, total = {}, 0.0
        for el in root.iter():
            if local(el.tag) != "invstOrSec":
                continue
            d = {local(c.tag): c for c in el}
            try:
                pct = float(d["pctVal"].text)
            except Exception:
                continue
            isin = None
            ids = d.get("identifiers")
            if ids is not None:
                for c in ids.iter():
                    if local(c.tag) == "isin":
                        isin = c.get("value")
            ac = (d.get("assetCat").text if d.get("assetCat") is not None else "")
            if ac != "EC":
                continue
            total += pct
            if isin and re.fullmatch(r"KR7[0-9A-Z]{6}[0-9A-Z]{3}", isin):
                code = isin[3:9]
                w[code] = round(w.get(code, 0) + pct, 2)
        print(f"{acc} 기준일 {rdate}: 종목 {len(w)}곳, 주식 비중 합 {total:.2f}%")
        if len(w) < 30 or not (90 <= total <= 101):
            print("점검 실패: 파일을 바꾸지 않음")
            sys.exit(0)
        json.dump({"asof": rdate, "n": len(w), "w": dict(sorted(w.items(), key=lambda t: -t[1]))}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print("상위", list(sorted(w.items(), key=lambda t: -t[1]))[:5])
        return
    print("EWY N-PORT를 찾지 못함")


if __name__ == "__main__":
    main()
