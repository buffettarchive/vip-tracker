"""점검: 네이버 통합 정보의 시가총액과 같은 응답의 종가 위치"""
import requests
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0"
for t in ("005930", "000660", "207940", "035720"):
    j = S.get(f"https://m.stock.naver.com/api/stock/{t}/integration", timeout=20).json()
    ti = {x.get("code"): x.get("value") for x in j.get("totalInfos") or []}
    d = (j.get("dealTrendInfos") or [{}])[0]
    print(t, "top closePrice", j.get("closePrice"), "| mv", ti.get("marketValue"), "| lastClose", ti.get("lastClosePrice"), "| deal[0]", {k: d.get(k) for k in ("bizdate", "closePrice")})
