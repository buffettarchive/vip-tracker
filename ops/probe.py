"""ops/probe.py - 네이버 증권 뉴스 목록 경로 점검"""
import re, requests
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
for u in ["https://m.stock.naver.com/api/news/list?category=mainnews&page=1&pageSize=5",
          "https://m.stock.naver.com/front-api/news/category?category=mainnews&page=1&pageSize=5",
          "https://m.stock.naver.com/front-api/news/list?category=mainnews&page=1&pageSize=5",
          "https://m.stock.naver.com/api/news/mainnews?page=1&pageSize=5",
          "https://m.stock.naver.com/front-api/news/mainnews?page=1&pageSize=5",
          "https://m.stock.naver.com/api/news/category/mainnews?page=1&pageSize=5",
          "https://finance.naver.com/news/mainnews.naver",
          "https://finance.naver.com/news/news_list.naver?mode=LSS2D&section_id=101&section_id2=258",
          "https://m.stock.naver.com/investment/news/mainnews"]:
    try:
        r = S.get(u, timeout=15)
        r.encoding = r.apparent_encoding if "finance.naver.com" in u else r.encoding
        t = r.text
        print("\n==", u, r.status_code, len(t), r.headers.get("content-type"))
        print("   head", t[:500].replace("\n", " "))
        for m in list(re.finditer(r'"(/[^"]*(?:api|news)[^"]*)"', t))[:12]:
            print("   path", m.group(1)[:140])
        for m in list(re.finditer(r'(articleSubject|title)[^>]{0,40}>([^<]{8,80})<', t))[:5]:
            print("   title", m.group(2))
    except Exception as e:
        print("==", u, "ERR", e)
