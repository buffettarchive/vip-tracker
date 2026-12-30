"""fetch_naver_stock.py - 스크리너의 Not available 필터를 채우는 종목별 자료 (네이버 증권 모바일 API, 야후 월봉)

종목마다 (매일)
  integration    : 외국인 보유율, 컨센서스 투자의견 평균과 목표가
  trend          : 최근 20거래일 외국인, 기관 순매수 수량과 외국인 보유율 변화
  finance/annual : 컨센서스 연도(E)의 EPS, 순이익 (Forward P/E, 내년 EPS 성장률, PEG용. 시장 추정치임을 화면에 밝힘)
테마 (매일): 네이버 테마 목록과 구성 종목
야후 월봉 전체 기간 (7일마다): 사상 최고가, 최저가, 첫 거래일(상장일 근사, 2000년 이전 상장은 2000년으로 나옴)
출력: screener_cache/naver_stock.json, screener_cache/themes.json, screener_cache/alltime.json
"""
import datetime as dt
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

CACHE = "screener_cache"
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
API = "https://m.stock.naver.com/api"
TODAY = dt.date.today()


def load(name, d):
    try:
        with open(os.path.join(CACHE, name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return d


def save(name, o):
    with open(os.path.join(CACHE, name), "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, separators=(",", ":"))


def get(url, **p):
    for i in range(3):
        try:
            r = S.get(url, params=p, timeout=20)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (404, 400):
                return None
        except Exception:
            pass
        time.sleep(1 + 2 * i)
    return None


def n(v):
    s = re.sub(r"[^\d.\-+]", "", str(v or ""))
    try:
        return float(s) if s not in ("", "-", "+", ".") else None
    except ValueError:
        return None


def won(v):
    """네이버 금액 표기(1조 3,597억, 124억) → 원"""
    s = str(v or "").replace(",", "").replace(" ", "")
    m = re.fullmatch(r"(?:([\d.]+)조)?(?:([\d.]+)억)?", s)
    if not m or not (m.group(1) or m.group(2)):
        return None
    return float(m.group(1) or 0) * 1e12 + float(m.group(2) or 0) * 1e8


def one(t):
    out = {}
    j = get(f"{API}/stock/{t}/integration")
    if j:
        ti = {x.get("code"): x.get("value") for x in j.get("totalInfos") or []}
        out["mv"] = won(ti.get("marketValue"))          # 시가총액 (억 원 단위로 반올림된 값): DART 주식 총수 점검과 보충용
        # 같은 응답의 최근 종가: 시가총액 / 이 값 = 한국거래소 상장주식수 (자사주 소각, 신주 상장이 바로 반영)
        dti = j.get("dealTrendInfos") or [{}]
        out["mvc"] = n(j.get("closePrice")) or n((dti[0] or {}).get("closePrice"))
        out["per"], out["eps"] = n(ti.get("per")), n(ti.get("eps"))      # 네이버 PER, EPS (대조용)
        out["lc"] = n(ti.get("lastClosePrice"))         # 전일(한국거래소 기준가). 배당락 등으로 전일 종가와 다를 수 있어 등락률 기준으로 씀
        c = j.get("consensusInfo") or {}
        out["rec"], out["tgt"] = n(c.get("recommMean")), n(c.get("priceTargetMean"))
        out["rec_d"] = c.get("createDate")
    tr = get(f"{API}/stock/{t}/trend", pageSize=20) or []
    if tr:
        out["fr"] = n(tr[0].get("foreignerHoldRatio"))
        out["fr20"] = (out["fr"] - n(tr[-1].get("foreignerHoldRatio"))) if out.get("fr") is not None and n(tr[-1].get("foreignerHoldRatio")) is not None else None
        out["f20"] = sum(n(x.get("foreignerPureBuyQuant")) or 0 for x in tr)
        out["o20"] = sum(n(x.get("organPureBuyQuant")) or 0 for x in tr)
        out["td"] = tr[0].get("bizdate")
    fa = get(f"{API}/stock/{t}/finance/annual")
    if fa:
        fi = fa.get("financeInfo") or {}
        cols = fi.get("trTitleList") or []
        est = [c["key"] for c in cols if c.get("isConsensus") == "Y"]
        act = [c["key"] for c in cols if c.get("isConsensus") != "Y"]
        rows = {r.get("title"): r.get("columns") or {} for r in fi.get("rowList") or []}
        def val(title, key):
            return n(((rows.get(title) or {}).get(key) or {}).get("value"))
        if est:
            k = est[0]
            out["fy_e"] = k[:4]
            out["eps_e"] = val("EPS", k)
            out["ni_e"] = val("지배주주순이익", k) or val("당기순이익", k)
            if act:
                out["eps_a"] = val("EPS", act[-1])
    return t, out


def themes():
    groups = []
    for p in range(1, 10):
        j = get(f"{API}/stocks/theme", page=p, pageSize=100) or {}
        g = j.get("groups") or []
        groups += g
        if len(g) < 100:
            break
    out = {}
    for g in groups:
        mem = []
        for p in range(1, 6):
            j = get(f"{API}/stocks/theme/{g['no']}", page=p, pageSize=100) or {}
            st = j.get("stocks") or []
            mem += [x.get("itemCode") for x in st if x.get("itemCode")]
            if len(st) < 100:
                break
        out[str(g["no"])] = {"name": re.sub(r"\s+", " ", g.get("name", "")).strip(), "t": mem}
        time.sleep(0.15)
    return out


def naver_alltime(t):
    """Yahoo가 월봉을 주지 않는 종목(정리매매, 오래 거래정지 후 재개 등): 네이버 월봉 전체 기간에서 최고가, 최저가, 첫 달"""
    try:
        j = S.get(f"https://api.stock.naver.com/chart/domestic/item/{t}/month",
                  params={"startDateTime": "198001010000", "endDateTime": dt.date.today().strftime("%Y%m%d") + "2359"}, timeout=25).json()
        rows = [x for x in j or [] if x.get("localDate")]
        if not rows:
            return None
        hi = [x["highPrice"] for x in rows if x.get("highPrice")]
        lo = [x["lowPrice"] for x in rows if x.get("lowPrice")]
        d = rows[0]["localDate"]
        return {"ath": max(hi) if hi else None, "atl": min(lo) if lo else None, "first": f"{d[:4]}-{d[4:6]}-{d[6:8]}", "src": "naver"}
    except Exception:
        return None


def alltime(t, x):
    r_ = _alltime_yahoo(t, x)
    if r_[1] and r_[1].get("first"):
        return r_
    return t, naver_alltime(t) or r_[1]


def _alltime_yahoo(t, x):
    sym = t + (".KS" if x == "KOSPI" else ".KQ")
    try:
        r = S.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"range": "max", "interval": "1mo"}, timeout=25)
        res = r.json()["chart"]["result"][0]
        q = res["indicators"]["quote"][0]
        hi = [h for h in q.get("high") or [] if h]
        lo = [l for l in q.get("low") or [] if l]
        ft = res["meta"].get("firstTradeDate")
        return t, {"ath": max(hi) if hi else None, "atl": min(lo) if lo else None,
                   "first": dt.datetime.utcfromtimestamp(ft).date().isoformat() if ft else None}
    except Exception:
        return t, None


def main():
    scr = json.load(open("docs/screener.json", encoding="utf-8"))
    F = scr["meta"]["fields"]
    rows = [dict(zip(F, r)) for r in scr["rows"]]
    tickers = [r["t"] for r in rows]
    t0 = time.time()
    data = load("naver_stock.json", {})
    with ThreadPoolExecutor(6) as ex:
        for f in as_completed([ex.submit(one, t) for t in tickers]):
            t, o = f.result()
            if o:
                data[t] = o
    data = {t: v for t, v in data.items() if t in set(tickers)}
    save("naver_stock.json", data)
    print(f"종목 자료 {len(data)}곳, {time.time() - t0:.0f}초", flush=True)
    # 컨센서스 EPS 추정치 기록 (EPS Revision 필터: 30일 전 같은 회계연도 추정치와 비교). 하루 한 번, 120일 보관
    hist = load("est_hist.json", {})
    today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600))
    for t, o in data.items():
        if o.get("eps_e") is None or not o.get("fy_e"):
            continue
        h = [x for x in hist.get(t, []) if x[0] != today and x[0] >= time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600 - 120 * 86400))]
        h.append([today, o["fy_e"], o["eps_e"]])
        hist[t] = h
    save("est_hist.json", hist)
    th = themes()
    if len(th) > 100:
        save("themes.json", th)
    print(f"테마 {len(th)}개", flush=True)
    at = load("alltime.json", {})
    # 주간 전체 갱신 사이에도 값이 없는 종목(신규 상장, Yahoo 일시 오류)은 매번 다시 받음
    miss = [r for r in rows if not at.get(r["t"])]
    if miss and at.get("_d", "") >= (TODAY - dt.timedelta(days=7)).isoformat() and os.environ.get("ALLTIME") != "1":
        got = 0
        with ThreadPoolExecutor(4) as ex:
            for f in as_completed([ex.submit(alltime, r["t"], r["x"]) for r in miss]):
                t, o = f.result()
                if o and o.get("first"):
                    at[t] = o; got += 1
        if got:
            save("alltime.json", at)
        print(f"사상 최고가 누락 {len(miss)}곳 중 {got}곳 보충", flush=True)
    if at.get("_d", "") < (TODAY - dt.timedelta(days=7)).isoformat() or os.environ.get("ALLTIME") == "1":
        res = {}
        with ThreadPoolExecutor(4) as ex:
            for f in as_completed([ex.submit(alltime, r["t"], r["x"]) for r in rows]):
                t, o = f.result()
                if o:
                    res[t] = o
        if len(res) > len(rows) * 0.7:
            res["_d"] = TODAY.isoformat()
            save("alltime.json", res)
        print(f"사상 최고가 {len(res)}곳", flush=True)
    s = data.get("005930")
    print("표본 005930", s)


if __name__ == "__main__":
    main()
