"""
ops/indexnow.py - 바뀐 페이지 주소를 IndexNow(Bing 등)에 알림

사용
  python ops/indexnow.py            직전 커밋(HEAD~1..HEAD)에서 바뀐 docs/ 아래 HTML 페이지만 제출
  python ops/indexnow.py --all      sitemap.xml의 주소 전체를 제출 (처음 한 번)
  python ops/indexnow.py --dry      제출하지 않고 목록만 출력

인증 키는 docs/<키>.txt 파일(내용이 파일 이름과 같은 32자리 16진수)로 사이트에 올라가 있음.
noindex, 자동 이동(meta refresh) 페이지와 404.html은 제출하지 않음.
실패해도 종료 코드는 0 (빌드와 배포를 막지 않음).
"""
import os, re, sys, json, glob, subprocess
import urllib.request

SITE = "https://koreanstocks.net"
HOST = "koreanstocks.net"
DOCS = "docs"
ENDPOINT = "https://api.indexnow.org/indexnow"
MAX = 10000                      # IndexNow 한 번 요청의 상한


def key():
    for p in glob.glob(f"{DOCS}/*.txt"):
        k = os.path.basename(p)[:-4]
        if re.fullmatch(r"[0-9a-f]{32}", k) and open(p, encoding="utf-8").read().strip() == k:
            return k
    return None


def url_of(path):
    """docs/stock/005930/index.html → https://koreanstocks.net/stock/005930/"""
    rel = path[len(DOCS) + 1:]
    if rel.endswith("index.html"):
        rel = rel[:-len("index.html")]
    return f"{SITE}/{rel}"


def indexable(path):
    if not os.path.exists(path) or os.path.basename(path) == "404.html":
        return False
    head = open(path, encoding="utf-8", errors="replace").read(6000).lower()
    return "noindex" not in head and 'http-equiv="refresh"' not in head


def changed():
    try:
        out = subprocess.run(["git", "diff", "--name-only", "HEAD~1", "HEAD", "--", DOCS],
                             capture_output=True, text=True, check=True).stdout.split()
    except Exception as e:
        print("[indexnow] git diff 실패:", e)
        return []
    return [url_of(p) for p in out if p.endswith(".html") and indexable(p)]


def from_sitemap():
    try:
        x = open(f"{DOCS}/sitemap.xml", encoding="utf-8").read()
    except Exception:
        return []
    return re.findall(r"<loc>\s*(https://koreanstocks\.net/[^<\s]*)\s*</loc>", x)


def submit(k, urls):
    for i in range(0, len(urls), MAX):
        body = json.dumps({"host": HOST, "key": k, "keyLocation": f"{SITE}/{k}.txt", "urlList": urls[i:i + MAX]}).encode()
        req = urllib.request.Request(ENDPOINT, data=body, headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                print(f"[indexnow] {len(urls[i:i + MAX])}건 제출, 응답 {r.status}")
        except urllib.error.HTTPError as e:
            print(f"[indexnow] 응답 {e.code}: {e.read()[:300]!r}")
        except Exception as e:
            print("[indexnow] 제출 실패:", e)


def main():
    k = key()
    if not k:
        print("[indexnow] docs/ 아래 키 파일 없음, 건너뜀")
        return
    urls = from_sitemap() if "--all" in sys.argv else changed()
    urls = list(dict.fromkeys(urls))
    print(f"[indexnow] 대상 {len(urls)}건", *urls[:5], "..." if len(urls) > 5 else "", sep="\n  ")
    if urls and "--dry" not in sys.argv:
        submit(k, urls)


if __name__ == "__main__":
    main()
