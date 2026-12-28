"""
ops/indexnow.py - 바뀐 페이지 주소를 IndexNow(Bing 등)에 알림

사용
  python ops/indexnow.py            지난 제출 지점(태그 indexnow-last) 이후 바뀐 docs/ 아래 HTML 페이지만 제출하고 태그를 HEAD로 옮김.
                                    누가 커밋했든(봇, 사람) 바뀐 페이지는 한 번씩 제출됨. 태그가 없으면 HEAD~1 기준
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


TAG = "indexnow-last"


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True)


def base():
    if os.environ.get("INDEXNOW_BASE"):
        git("fetch", "-q", "--depth=1", "origin", os.environ["INDEXNOW_BASE"])
        return os.environ["INDEXNOW_BASE"]
    # 얕은 checkout에서도 태그가 가리키는 커밋 하나만 받아 오면 두 커밋의 파일 목록을 비교할 수 있음
    if git("fetch", "-q", "--depth=1", "origin", f"+refs/tags/{TAG}:refs/tags/{TAG}").returncode == 0 and git("rev-parse", "-q", "--verify", TAG).returncode == 0:
        return TAG
    git("fetch", "-q", "--deepen=1", "origin")       # 얕은 checkout에는 HEAD~1이 없을 수 있음
    return "HEAD~1"


def mark():
    """제출을 마친 지점을 태그로 남김 (GitHub Actions에서만)"""
    if not os.environ.get("GITHUB_ACTIONS"):
        return
    git("tag", "-f", TAG, "HEAD")
    r = git("push", "-q", "-f", "origin", f"refs/tags/{TAG}")
    print("[indexnow] 기준 태그 이동" if r.returncode == 0 else f"[indexnow] 태그 push 실패: {r.stderr.strip()[-600:]}")


def changed():
    b = base()
    print(f"[indexnow] 비교 기준 {b}")
    try:
        out = subprocess.run(["git", "diff", "--name-only", b, "HEAD", "--", DOCS],
                             capture_output=True, text=True, check=True).stdout.split()
    except Exception as e:
        print("[indexnow] git diff 실패:", e)
        return None             # 태그를 옮기지 않음
    return [url_of(p) for p in out if p.endswith(".html") and indexable(p)]


def from_sitemap():
    """sitemap.xml이 색인 파일이면 하위 사이트맵(sitemap-*.xml)의 주소를 모두"""
    out = []
    for n in ("sitemap.xml", "sitemap-pages.xml", "sitemap-stocks.xml", "sitemap-etf.xml"):
        try:
            x = open(f"{DOCS}/{n}", encoding="utf-8").read()
        except Exception:
            continue
        out += [u for u in re.findall(r"<loc>\s*(https://koreanstocks\.net/[^<\s]*)\s*</loc>", x) if not u.endswith(".xml")]
    return list(dict.fromkeys(out))


def submit(k, urls):
    ok = True
    for i in range(0, len(urls), MAX):
        body = json.dumps({"host": HOST, "key": k, "keyLocation": f"{SITE}/{k}.txt", "urlList": urls[i:i + MAX]}).encode()
        req = urllib.request.Request(ENDPOINT, data=body, headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                print(f"[indexnow] {len(urls[i:i + MAX])}건 제출, 응답 {r.status}")
                ok = ok and r.status in (200, 202)
        except urllib.error.HTTPError as e:
            print(f"[indexnow] 응답 {e.code}: {e.read()[:300]!r}"); ok = False
        except Exception as e:
            print("[indexnow] 제출 실패:", e); ok = False
    return ok


def main():
    k = key()
    if not k:
        print("[indexnow] docs/ 아래 키 파일 없음, 건너뜀")
        return
    urls = from_sitemap() if "--all" in sys.argv else changed()
    if urls is None:
        return
    urls = list(dict.fromkeys(urls))
    print(f"[indexnow] 대상 {len(urls)}건", *urls[:5], "..." if len(urls) > 5 else "", sep="\n  ")
    if "--dry" in sys.argv:
        return
    if not urls or submit(k, urls):
        if "--all" not in sys.argv:
            mark()          # 실패하면 태그를 그대로 두어 다음 실행에서 다시 제출


if __name__ == "__main__":
    main()
