"""
fetch_market.py — 시장 지표 수집 → docs/market.json
──────────────────────────────────────────────────────
KOSPI, KOSDAQ, S&P 500, USD/KRW, KOSPI 200 야간선물, 국고채 10년(홈 상단 차트)
Yahoo Finance API 사용 (무료, 인증 불필요)
GitHub Actions cron에서 5분마다 실행.

2026-12-01 수정
  - 전일종가를 meta.chartPreviousClose 대신 같은 응답의 일봉에서 고른다.
    (range=2d일 때 chartPreviousClose가 이틀 전 종가라 KOSPI +2%가 +8.5%로 부풀려졌다)
  - 야간선물(KM=F)은 Yahoo에서 내려가 404가 되므로 선택 항목으로 돌리고, 없으면 건너뛴다.
"""

import os, sys, json, time, base64
import datetime as dt
from zoneinfo import ZoneInfo
import requests

GH_TOKEN = os.environ["GH_TOKEN"]

GH_OWNER = "buffettarchive"
GH_REPO  = "vip-tracker"
GH_PATH  = "docs/market.json"
GH_BRANCH = "main"
GH_API   = "https://api.github.com"

s = requests.Session()
s.headers.update({"User-Agent": "Mozilla/5.0"})

GH_HEADERS = {
    "Authorization": f"Bearer {GH_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

TICKERS = {
    "KOSPI":    "^KS11",
    "KOSDAQ":   "^KQ11",
    "S&P 500":  "^GSPC",
    "USD/KRW":  "KRW=X",
    # 홈 화면 지수와 환율 표 (Finviz 홈의 Futures, Forex & Bonds 표 자리)
    "KOSPI 200":   "^KS200",
    "Nasdaq 100":  "^NDX",
    "Dow":         "^DJI",
    "Nikkei 225":  "^N225",
    "Hang Seng":   "^HSI",
    "Shanghai":    "000001.SS",
    "Crude Oil":   "CL=F",
    "Gold":        "GC=F",
    "JPY/KRW":     "JPYKRW=X",
    "EUR/KRW":     "EURKRW=X",
    "CNY/KRW":     "CNYKRW=X",
    "USD/JPY":     "JPY=X",
    "10-Year Treasury": "^TNX",
}

# 홈 화면 지수 차트의 예비 자료 (Cloudflare 워커가 실시간 5분봉을 주지 못할 때만 씀)
INTRADAY = {"KOSPI": "^KS11", "KOSDAQ": "^KQ11", "KOSPI 200": "^KS200"}

# 시세가 없어도 나머지 지표는 계속 올린다.
# 야간선물(KOSPI 200): Yahoo가 KM=F를 내려 404(No data found, symbol may be delisted)가 된다.
# 무료 대체 소스가 없어 지금은 항목이 빠지고, 후보가 살아나면 자동으로 다시 표시된다.
OPTIONAL_TICKERS = {
    "야간선물":  ["KM=F"],
}

# 전일종가를 일봉에서 직접 고르므로 봉이 최소 2개는 들어오게 넉넉히 받는다.
QUOTE_RANGE = "1mo"


def _exchange_tz(meta):
    """Yahoo meta의 거래소 시간대. 없거나 이상하면 UTC."""
    try:
        return ZoneInfo(meta.get("exchangeTimezoneName") or "UTC")
    except Exception:
        return dt.timezone.utc


def daily_closes(result):
    """차트 응답에서 (거래일, 종가) 목록을 오래된 순으로 뽑는다. 휴장·미체결 봉(null)은 버린다."""
    ts = result.get("timestamp") or []
    quote = ((result.get("indicators") or {}).get("quote") or [{}])[0]
    closes = quote.get("close") or []
    tz = _exchange_tz(result.get("meta") or {})
    out = []
    for i, t in enumerate(ts):
        c = closes[i] if i < len(closes) else None
        if c is None:
            continue
        day = dt.datetime.fromtimestamp(t, dt.timezone.utc).astimezone(tz).date()
        out.append((day, float(c)))
    return out


def previous_close(meta, bars):
    """직전 거래일 종가.

    마지막 일봉이 '오늘' 봉이면 그 앞 봉이 직전 거래일 종가이고,
    마지막 봉이 오늘보다 앞서면(장 시작 전·휴장) 그 봉이 직전 거래일 종가다.
    meta.chartPreviousClose는 조회 구간 시작 '직전' 종가라서 쓰지 않는다.
    """
    if not bars:
        return meta.get("previousClose") or 0
    t = meta.get("regularMarketTime")
    tz = _exchange_tz(meta)
    market_day = (dt.datetime.fromtimestamp(t, dt.timezone.utc).astimezone(tz).date()
                  if t else bars[-1][0])
    if bars[-1][0] >= market_day and len(bars) >= 2:
        return bars[-2][1]
    if bars[-1][0] < market_day:
        return bars[-1][1]
    # 봉이 하나뿐이면(신규 상장·데이터 결손) Yahoo의 종가 값을 그대로 쓴다.
    return meta.get("previousClose") or meta.get("chartPreviousClose") or bars[-1][1]


def fetch_quote(symbol):
    """Yahoo Finance에서 현재가, 직전 거래일 종가, 변동률 가져오기."""
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        params = {"interval": "1d", "range": QUOTE_RANGE}
        r = s.get(url, params=params, timeout=10)
        data = r.json()
        chart = data.get("chart") or {}
        result = chart.get("result")
        if not result:
            err = (chart.get("error") or {}).get("description") or "no data"
            raise ValueError(err)
        result = result[0]
        meta = result.get("meta") or {}
        bars = daily_closes(result)
        price = meta.get("regularMarketPrice")
        if not isinstance(price, (int, float)) or not price:
            price = bars[-1][1] if bars else 0
        prev = previous_close(meta, bars)
        change = price - prev if prev else 0
        change_pct = (change / prev * 100) if prev else 0
        # Yahoo가 계산한 등락률과 어긋나면 조용히 틀린 값을 올리지 않고 알린다.
        # 환율(=X)은 Yahoo의 하루 경계가 달라(24시간 시장) 일봉 종가 기준과 늘 조금 다르므로 건너뛴다.
        ref = meta.get("regularMarketChangePercent")
        if isinstance(ref, (int, float)) and prev and not symbol.endswith("=X") \
                and abs(ref - change_pct) > 0.2:
            print(f"[warn] {symbol}: 계산 {change_pct:+.2f}% vs Yahoo {ref:+.2f}% (전일종가 확인 필요)",
                  file=sys.stderr)
        return {
            "price": round(price, 2),
            "prev_close": round(prev, 2),
            "change": round(change, 2),
            "change_pct": round(change_pct, 2),
        }
    except Exception as e:
        print(f"[warn] {symbol}: {e}", file=sys.stderr)
        return None


def fetch_history(symbol, interval="1d", rng="1y"):
    """Yahoo Finance에서 OHLC를 가져와 캔들차트용 배열로 반환.
    interval: '1d'(일봉), '1mo'(월봉) 등. rng: '1y', 'max' 등."""
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        params = {"interval": interval, "range": rng}
        r = s.get(url, params=params, timeout=10)
        data = r.json()
        result = data["chart"]["result"][0]
        ts = result.get("timestamp") or []
        q = result["indicators"]["quote"][0]
        opens = q.get("open", [])
        highs = q.get("high", [])
        lows = q.get("low", [])
        closes = q.get("close", [])
        candles = []
        for i, t in enumerate(ts):
            o, h, l, c = opens[i], highs[i], lows[i], closes[i]
            # null 값(휴장 등)은 건너뜀
            if None in (o, h, l, c):
                continue
            # Lightweight Charts는 time을 YYYY-MM-DD 문자열로 받음
            day = dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%d")
            candles.append({
                "time": day,
                "open": round(o, 2),
                "high": round(h, 2),
                "low": round(l, 2),
                "close": round(c, 2),
            })
        return candles
    except Exception as e:
        print(f"[warn] history {symbol} {interval}/{rng}: {e}", file=sys.stderr)
        return None


def aggregate_candles(daily, period="weekly"):
    """일봉 데이터를 주봉/월봉으로 집계."""
    if not daily:
        return []
    from collections import OrderedDict
    buckets = OrderedDict()
    for c in daily:
        d = c["time"]  # "YYYY-MM-DD"
        if period == "weekly":
            date = dt.date.fromisoformat(d)
            monday = date - dt.timedelta(days=date.weekday())
            key = monday.isoformat()
        else:  # monthly
            key = d[:7] + "-01"
        if key not in buckets:
            buckets[key] = {"time": key, "open": c["open"], "high": c["high"], "low": c["low"], "close": c["close"]}
        else:
            b = buckets[key]
            b["high"] = max(b["high"], c["high"])
            b["low"] = min(b["low"], c["low"])
            b["close"] = c["close"]
    return list(buckets.values())


def fetch_intraday(symbol):
    """당일 5분봉 (t, o, h, l, c, v)과 전일종가."""
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
        r = s.get(url, params={"interval": "5m", "range": "1d"}, timeout=10)
        res = r.json()["chart"]["result"][0]
        q = res["indicators"]["quote"][0]
        out = {"t": [], "o": [], "h": [], "l": [], "c": [], "v": []}
        for i, t in enumerate(res.get("timestamp") or []):
            c = q["close"][i]
            if c is None:
                continue
            out["t"].append(t); out["c"].append(round(c, 2))
            for k in ("o", "h", "l"):
                v = q[{"o": "open", "h": "high", "l": "low"}[k]][i]
                out[k].append(round(v if v is not None else c, 2))
            out["v"].append(q["volume"][i] or 0)
        m = res.get("meta") or {}
        out["prev"] = m.get("chartPreviousClose") or m.get("previousClose")
        return out if out["t"] else None
    except Exception as e:
        print(f"[warn] intraday {symbol}: {e}", file=sys.stderr)
        return None


def daily_yahoo(symbol, n=125, rng="1y"):
    """일봉 (t, o, h, l, c) 최근 n개, 오래된 순. 홈 상단 원/달러 차트용"""
    try:
        r = s.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}", params={"interval": "1d", "range": rng}, timeout=10)
        res = r.json()["chart"]["result"][0]
        q = res["indicators"]["quote"][0]
        out = {"t": [], "o": [], "h": [], "l": [], "c": []}
        for i, t in enumerate(res.get("timestamp") or []):
            row = [q["open"][i], q["high"][i], q["low"][i], q["close"][i]]
            if None in row:
                continue
            out["t"].append(t)
            for k, v in zip("ohlc", row):
                out[k].append(round(v, 2))
        for k in out:
            out[k] = out[k][-n:]
        out["src"] = "Yahoo Finance"
        return out if len(out["t"]) > 1 else None
    except Exception as e:
        print(f"[warn] daily {symbol}: {e}", file=sys.stderr)
        return None


def daily_ktb10(n=125):
    """국고채 10년 금리 일별 (연%). 한국은행 ECOS 키(ECOS_API_KEY)가 있으면 ECOS 817Y002 국고채(10년) 종가,
    없으면 네이버 증권 시장지표(KR10YT=RR) 일별 시가, 고가, 저가, 종가."""
    key = os.environ.get("ECOS_API_KEY", "")
    out = {"t": [], "o": [], "h": [], "l": [], "c": []}
    try:
        if key:
            end = dt.datetime.now(ZoneInfo("Asia/Seoul")).date()
            url = (f"https://ecos.bok.or.kr/api/StatisticSearch/{key}/json/kr/1/{n + 20}/817Y002/D/"
                   f"{(end - dt.timedelta(days=n * 2)).strftime('%Y%m%d')}/{end.strftime('%Y%m%d')}/010210000")
            rows = s.get(url, timeout=15).json()["StatisticSearch"]["row"]
            for x in rows:
                d = dt.datetime.strptime(x["TIME"], "%Y%m%d").replace(hour=15, minute=30, tzinfo=ZoneInfo("Asia/Seoul"))
                v = float(x["DATA_VALUE"])
                out["t"].append(int(d.timestamp()))
                for k in "ohlc":
                    out[k].append(v)
            out["src"] = "Bank of Korea ECOS"
        else:
            rows = []
            for page in (1, 2, 3):
                j = s.get("https://api.stock.naver.com/marketindex/bond/KR10YT=RR/prices", params={"page": page, "pageSize": 60}, timeout=15).json()
                if not j:
                    break
                rows += j
                if len(rows) >= n:
                    break
            for x in reversed(rows[:n]):
                t = int(dt.datetime.fromisoformat(x["localTradedAt"]).timestamp())
                out["t"].append(t)
                for k, f in zip("ohlc", ("openPrice", "highPrice", "lowPrice", "closePrice")):
                    out[k].append(float(x[f]))
            out["src"] = "Naver Finance"
        for k in "tohlc":
            out[k] = out[k][-n:]
        return out if len(out["t"]) > 1 else None
    except Exception as e:
        print(f"[warn] daily KTB 10Y: {e}", file=sys.stderr)
        return None


def gh_get_file():
    url = f"{GH_API}/repos/{GH_OWNER}/{GH_REPO}/contents/{GH_PATH}?ref={GH_BRANCH}"
    r = s.get(url, headers=GH_HEADERS, timeout=15)
    if r.status_code == 200:
        return r.json()["sha"]
    return None


def gh_put_file(data, sha, _retry=0):
    url = f"{GH_API}/repos/{GH_OWNER}/{GH_REPO}/contents/{GH_PATH}"
    blob = json.dumps(data, ensure_ascii=False, indent=2)
    body = {
        "message": f"market: {dt.datetime.now(dt.UTC).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        "content": base64.b64encode(blob.encode("utf-8")).decode("ascii"),
        "branch": GH_BRANCH,
    }
    if sha:
        body["sha"] = sha
    r = s.put(url, headers=GH_HEADERS, json=body, timeout=15)
    if r.status_code in (409, 422) and _retry < 4:
        # 다른 실행(5분 크론·백필)이 먼저 저장함 → 최신 sha를 다시 받아 재시도
        print(f"[info] market.json 저장 충돌({r.status_code}) → 최신 sha로 재시도 {_retry + 1}/4", file=sys.stderr)
        time.sleep(3 * (_retry + 1))
        return gh_put_file(data, gh_get_file(), _retry + 1)
    if r.status_code in (200, 201):
        print("[ok] market.json push 완료")
        return True
    print(f"[err] push 실패: {r.status_code} {r.text[:200]}", file=sys.stderr)
    return False


def collect(name, symbol, quotes, history):
    """지표 하나를 받아 quotes/history에 넣는다. 시세가 없으면 False."""
    q = fetch_quote(symbol)
    if not q:
        return False
    quotes[name] = q
    print(f"  {name}: {q['price']} ({q['change_pct']:+.2f}%)")
    # 차트용 일봉, 주봉, 월봉(history)은 사이트에서 쓰지 않아 더 받지 않음 (market.json 391KB → 수 KB)
    time.sleep(0.3)
    return True


def main():
    sha = gh_get_file()
    quotes = {}
    history = {}
    for name, symbol in TICKERS.items():
        if not collect(name, symbol, quotes, history):
            print(f"[err] {name} 시세 없음 ({symbol})", file=sys.stderr)
    for name, symbols in OPTIONAL_TICKERS.items():
        if not any(collect(name, sym, quotes, history) for sym in symbols):
            print(f"[info] {name}: 시세 소스 없음 (후보 {', '.join(symbols)}) - 이 항목은 건너뜀")

    if not quotes:
        print("[info] 데이터 없음")
        return

    intraday = {}
    for name, symbol in INTRADAY.items():
        bars = fetch_intraday(symbol)
        if bars:
            intraday[name] = bars
        time.sleep(0.3)

    # 홈 상단 차트 3, 4번째 칸: 원/달러, 국고채 10년 (일봉)
    daily = {}
    fx = daily_yahoo("KRW=X")
    if fx:
        daily["USD/KRW"] = fx
    kt = daily_ktb10()
    if kt:
        daily["Korea 10Y"] = kt
        c = kt["c"]
        quotes["Korea 10Y"] = {"price": c[-1], "prev_close": c[-2], "change": round(c[-1] - c[-2], 4),
                               "change_pct": round((c[-1] / c[-2] - 1) * 100, 2) if c[-2] else 0}
        print(f"  Korea 10Y: {c[-1]} ({kt['src']})")

    # 원/달러 2년 종가: 수출통계 기업별 추정의 포착률(달러 수출을 원화 매출과 비교)에 쓰는 기간 평균 환율
    fxl = daily_yahoo("KRW=X", 520, "2y")
    payload = {
        "updated_at": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "quotes": quotes,
        "intraday": intraday,
        "daily": daily,
    }
    if fxl:
        payload["daily_long"] = {"USD/KRW": {"t": fxl["t"], "c": fxl["c"], "src": fxl["src"]}}
    if not gh_put_file(payload, sha):
        sys.exit(1)


if __name__ == "__main__":
    main()
