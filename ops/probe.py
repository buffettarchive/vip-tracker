"""ops/probe.py - 한국 국고채 10년물 금리와 원/달러 일별 출처 후보 점검 (메인 상단 차트용)"""
import requests
S = requests.Session(); S.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"})
C = [
    ("naver bond prices", "https://m.stock.naver.com/front-api/marketIndex/prices", {"category": "bond", "reutersCode": "KR10YT=RR", "page": 1, "pageSize": 5}),
    ("naver bond basic", "https://m.stock.naver.com/front-api/marketIndex/productDetail", {"category": "bond", "reutersCode": "KR10YT=RR"}),
    ("naver api bond", "https://api.stock.naver.com/marketindex/bond/KR10YT=RR", None),
    ("naver api bond prices", "https://api.stock.naver.com/marketindex/bond/KR10YT=RR/prices", {"page": 1, "pageSize": 5}),
    ("stooq 10kry", "https://stooq.com/q/d/l/", {"s": "10kry.b", "i": "d"}),
    ("ecos sample", "https://ecos.bok.or.kr/api/StatisticSearch/sample/json/kr/1/5/817Y002/D/20261201/20261224/010210000", None),
    ("yahoo KRW=X 1d", "https://query1.finance.yahoo.com/v8/finance/chart/KRW=X", {"range": "1d", "interval": "5m"}),
    ("yahoo KRW=X 6mo", "https://query1.finance.yahoo.com/v8/finance/chart/KRW=X", {"range": "6mo", "interval": "1d"}),
]
for name, url, p in C:
    try:
        r = S.get(url, params=p, timeout=20)
        print(f"== {name}: {r.status_code} {r.headers.get('content-type')}\n{r.text[:700]}\n")
    except Exception as e:
        print(f"== {name}: error {e}\n")
