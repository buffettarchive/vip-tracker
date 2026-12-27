"""
build_shell.py - 모든 페이지에 Finviz식 머리말(로고, 검색창, 메뉴)과 꼬리말을 채우고 한국어판을 만듭니다.

  영문 원본: docs/index.html, screener.html, map.html, groups.html, insider.html, 404.html
  한국어판:  docs/ko/<같은 이름> (영문 원본을 복제해 lang, 메뉴, 메타 정보만 바꿈)

원본 HTML에는 <!--fv:top--><!--/fv:top--> 와 <!--fv:foot--><!--/fv:foot--> 자리만 두고,
화면 문구는 페이지 스크립트가 document.documentElement.lang 으로 언어를 골라 씁니다.
수정은 영문 원본에서 하고 이 스크립트를 실행하세요. docs/ko 쪽 파일은 매번 덮어씁니다.
"""
import os, re

PAGES = ["index.html", "screener.html", "etf.html", "vip.html", "map.html", "news.html", "groups.html", "insider.html", "404.html", "privacy.html", "contact.html", "terms.html", "refund.html", "pricing.html", "account.html", "calendar.html", "watchlist.html", "portfolio.html", "charts.html", "exports.html"]
NAV = [("index.html", "./", "Home", "홈"), ("screener.html", "screener.html", "Stock Screener", "주식 스크리너"), ("etf.html", "etf.html", "ETF Screener", "ETF 스크리너"), ("vip.html", "vip.html", "VIP Screener", "VIP 스크리너"),
       ("map.html", "map.html", "Maps", "지도"), ("charts.html", "charts.html", "Charts", "차트"), ("news.html", "news.html", "News", "뉴스"), ("groups.html", "groups.html", "Groups", "업종"), ("exports.html", "exports.html", "Exports", "수출"),
       ("insider.html", "insider.html", "Insider", "내부자"), ("watchlist.html", "watchlist.html", "Watchlist", "관심종목"), ("portfolio.html", "portfolio.html", "Portfolio", "포트폴리오"), ("calendar.html", "calendar.html", "Calendar", "일정")]

# 한국어판 메타 정보 (제목, 설명)
KO_META = {
    "index.html": ("koreanstocks - 한국 주식 스크리너, 시장 지도, 내부자 거래",
                   "코스피와 코스닥 지수 차트, 시장 지도, 상승과 하락 상위, 이상 거래량, 신고가, DART 내부자 매수를 한 화면에서 봅니다."),
    "screener.html": ("한국 주식 스크리너 | koreanstocks",
                      "코스피와 코스닥 전 종목을 시가총액, 밸류에이션, 재무, 기술적 지표, 내부자 매수로 걸러 봅니다."),
    "etf.html": ("한국 ETF 스크리너 | koreanstocks",
                 "국내 상장 ETF 전 종목을 운용사, 총보수, 순자산, 자금 유입, 수익률, 기술적 지표로 걸러 봅니다."),
    "vip.html": ("VIP 스크리너: 한국 시장 전용 필터 | koreanstocks",
                 "내부자 매수, 자사주 매입과 소각, 5% 이상 운용사 보유, 외국인 지분과 순매수 등 한국 공시와 수급으로 종목을 걸러 봅니다."),
    "map.html": ("한국 주식 시장 지도 | koreanstocks",
                 "코스피와 코스닥 종목을 업종별로 묶어 시가총액 크기와 등락률 색으로 보여주는 지도입니다."),
    "groups.html": ("업종별 수익률 | koreanstocks",
                    "한국 상장사의 섹터, 업종, 시가총액, 시장별 수익률과 밸류에이션을 비교합니다."),
    "insider.html": ("내부자 거래 | koreanstocks",
                     "한국 상장사 임원과 주요주주의 매수, 매도, 스톡옵션 행사 등 소유상황보고를 DART에서 모아 최신순으로 보여줍니다."),
    "news.html": ("한국 증시 뉴스 | koreanstocks",
                  "국내 증시 주요 뉴스, 많이 본 종목 뉴스, 해외 증시 뉴스와 증권사 기업 분석 리포트를 한 화면에서 봅니다."),
    "404.html": ("페이지를 찾을 수 없습니다 | koreanstocks", ""),
    "exports.html": ("한국 수출통계: 10일 잠정과 업종별 월간 수출 | koreanstocks",
                     "관세청 수출통계: 2016년부터 전체와 10대 품목의 10일 단위 잠정 수출, 2010년부터 15개 업종의 월간 수출과 전년 대비 변화를 봅니다."),
    "charts.html": ("차트 | koreanstocks", "한국 주식과 ETF 차트를 여러 개 나란히 비교합니다: 캔들, 이동평균, 거래량, 분봉부터 월봉까지."),
    "watchlist.html": ("관심종목 | koreanstocks", "한국 주식과 ETF를 관심종목 목록으로 지켜봅니다: 현재가, 등락률, 거래량, PER, 시가총액, 수익률."),
    "portfolio.html": ("포트폴리오 | koreanstocks", "보유한 한국 주식과 ETF의 매입금액, 평가금액, 손익을 원화나 달러로 추적합니다."),
    "calendar.html": ("실적, 배당, 경제지표 일정 | koreanstocks", "DART에 제출된 잠정실적(매출, 영업이익), 배당결정(기준일, 지급일), 한국과 미국 경제지표 발표 일정을 봅니다."),
    "pricing.html": ("요금제: koreanstocks Elite", "무료 요금제와 Elite 비교: 10년 DART 재무제표, 스몰캡 분석 노트 전문, 광고 없음, CSV 내보내기."),
    "account.html": ("계정 | koreanstocks", "koreanstocks 계정과 Elite 구독."),
}

SEARCH_ICON = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M6.5 1a5.5 5.5 0 0 1 4.38 8.83l3.65 3.64-1.06 1.06-3.64-3.65A5.5 5.5 0 1 1 6.5 1zm0 1.5a4 4 0 1 0 0 8 4 4 0 0 0 0-8z"/></svg>'


def top(page, ko, self_url=None):
    pre = "ko/" if ko else ""
    home = "ko/" if ko else "./"
    navs = []
    for f, href, en, k in NAV:
        h = (pre + href) if href != "./" else home
        navs.append(f'    <a class="nl{" on" if f == page else ""}" href="{h}">{k if ko else en}</a>')
    other = page if page in PAGES and page not in ("index.html", "404.html") else ""
    en_href = self_url or other or "./"
    ko_href = "ko/" + (other if other not in ("privacy.html", "contact.html", "terms.html", "refund.html") else "")   # 영문만 있는 페이지는 한국어판 홈으로
    ph = "종목 코드, 회사명, 영문명 검색" if ko else "Search ticker, company or Korean name"
    return f'''<script src="/ks-config.js?v=2"></script>
<script src="/auth.js?v=1" defer></script>
<script src="/ads.js?v=2"></script>
<div class="ad adtop" data-ad="leader" hidden></div>
<header class="fv-header">
  <div class="fv-hc">
    <a class="fv-logo" href="{home}" aria-label="koreanstocks {'홈' if ko else 'home'}"><b>koreanstocks</b><i>Korean Stock<br>Visualizations</i></a>
    <div class="fv-search">
      {SEARCH_ICON}
      <input type="text" placeholder="{ph}" aria-label="{'검색' if ko else 'Search'}" autocomplete="off" spellcheck="false" maxlength="100" />
      <div class="fv-sr" role="listbox"></div>
    </div>
    <div class="fv-flex"></div>
    <div class="fv-lang"><a{' class="on"' if not ko else ''} href="{en_href}" data-lang="en">English</a><a{' class="on"' if ko else ''} href="{ko_href}" data-lang="ko">한국어</a></div>
  </div>
</header>
<nav class="fv-nav" aria-label="{'주요 메뉴' if ko else 'Main'}">
  <div class="fv-nc">
''' + "\n".join(navs) + '''
    <div class="fv-flex"></div>
    <div class="fv-status" id="fv-status"></div>
    <a class="nl" href="''' + pre + '''pricing.html">''' + ('요금제' if ko else 'Pricing') + '''</a>
    <a class="nl" href="contact.html">''' + ('문의' if ko else 'Contact') + '''</a>
  </div>
</nav>'''


def foot(ko):
    pre = "ko/" if ko else ""
    links = '<span></span>'.join([f'<a href="{pre}{h}">{k if ko else en}</a>' for f, h, en, k in NAV[1:]] + ['<a href="contact.html">' + ("문의" if ko else "Contact") + '</a>', '<a href="privacy.html">' + ("개인정보 처리방침" if ko else "Privacy") + '</a>'])
    note = ("한국거래소 시세는 지연 시세입니다. 공시는 금융감독원 전자공시시스템(DART)에서 가져옵니다." if ko
            else "Korea Exchange prices are delayed. Filings from DART, the Financial Supervisory Service disclosure system.")
    return f'''<footer class="fv-foot">
  <div class="links">{links}</div>
  <p>{note}</p>
  <p>Copyright &copy; 2026 koreanstocks.net. All Rights Reserved.</p>
</footer>'''


ADS_HEAD = '<meta name="google-adsense-account" content="ca-pub-6607259439200306" />\n<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6607259439200306" crossorigin="anonymous"></script>\n'


def ads_head(html):
    """AdSense 코드를 head에 한 번만 (심사와 광고 단위가 이 코드를 씀)"""
    if "google-adsense-account" in html:
        return html
    return html.replace("</head>", ADS_HEAD + "</head>", 1)


def fill(html, page, ko):
    html = ads_head(html)
    html = re.sub(r"<!--fv:top-->.*?<!--/fv:top-->", lambda m: "<!--fv:top-->\n" + top(page, ko) + "\n<!--/fv:top-->", html, flags=re.S)
    html = re.sub(r"<!--fv:foot-->.*?<!--/fv:foot-->", lambda m: "<!--fv:foot-->\n" + foot(ko) + "\n<!--/fv:foot-->", html, flags=re.S)
    return html


def to_ko(html, page):
    t, d = KO_META[page]
    url = "https://koreanstocks.net/ko/" + ("" if page == "index.html" else page)
    html = html.replace('<html lang="en">', '<html lang="ko">', 1)
    # 영문 원본에 한국어 요약이 주석으로 있으면(build_exports_ld.py) 한국어판 본문에 넣음
    kn = re.search(r"<!--ko-note:(.*?)-->", html, flags=re.S)
    if kn:
        html = re.sub(r'(<div class="note" id="note">).*?(</div>)', lambda m: m.group(1) + kn.group(1) + m.group(2), html, count=1, flags=re.S)
    html = re.sub(r"<title>.*?</title>", f"<title>{t}</title>", html, count=1, flags=re.S)
    if d:
        html = re.sub(r'<meta name="description" content="[^"]*" />', f'<meta name="description" content="{d}" />', html, count=1)
        html = re.sub(r'<meta property="og:description" content="[^"]*" />', f'<meta property="og:description" content="{d}" />', html, count=1)
    html = re.sub(r'<meta property="og:title" content="[^"]*" />', f'<meta property="og:title" content="{t}" />', html, count=1)
    # 한국어판 h1: 영문 원본의 고정 h1(화면 밖 제목 포함)을 한국어 제목으로. 스크립트가 쓰는 h1(따옴표 포함)은 건드리지 않음
    h1 = "한국 주식 시장 개요" if page == "index.html" else t.split(" | ")[0]
    html = re.sub(r'(<h1(?![^>]*id="t-h1")[^>]*>)[^<\'"]+(</h1>)', lambda m: m.group(1) + h1 + m.group(2), html, count=1)
    html = re.sub(r'<link rel="canonical" href="[^"]*" />', f'<link rel="canonical" href="{url}" />', html, count=1)
    html = re.sub(r'<meta property="og:url" content="[^"]*" />', f'<meta property="og:url" content="{url}" />', html, count=1)
    html = html.replace('<meta property="og:locale" content="en_US" />', '<meta property="og:locale" content="ko_KR" />')
    # 한글 글꼴 (Pretendard)
    html = html.replace('<link rel="stylesheet" href="fv.css',
                        '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" />\n<link rel="stylesheet" href="fv.css', 1)
    return "<!-- 자동 생성 파일입니다. 수정은 영문 원본에서 하고 build_shell.py를 실행하세요 -->\n" + html


def make_etf():
    """ETF 스크리너는 주식 스크리너와 같은 화면: screener.html을 복제해 제목과 주소, ETF 표시만 바꿈"""
    html = open("docs/screener.html", encoding="utf-8").read()
    t = "Korean ETF Screener - Every ETF Listed in Korea | koreanstocks"
    d = "Screen every ETF listed on the Korea Exchange by sponsor, expense ratio, assets, fund flows, returns and technicals. Free, in English."
    html = re.sub(r"<title>.*?</title>", f"<title>{t}</title>", html, count=1, flags=re.S)
    html = re.sub(r'<meta name="description" content="[^"]*" />', f'<meta name="description" content="{d}" />', html, count=1)
    html = re.sub(r'<meta property="og:title" content="[^"]*" />', '<meta property="og:title" content="Korean ETF Screener | koreanstocks" />', html, count=1)
    html = re.sub(r'<meta property="og:description" content="[^"]*" />', '<meta property="og:description" content="Screen every ETF listed in Korea, free and in English." />', html, count=1)
    html = html.replace("koreanstocks.net/screener.html", "koreanstocks.net/etf.html").replace("koreanstocks.net/ko/screener.html", "koreanstocks.net/ko/etf.html")
    html = html.replace('<base href="/" />', '<base href="/" />\n<script>window.KS_ETF = 1;</script>', 1)
    html = html.replace('aria-label="My Stock Presets"', 'aria-label="My ETF Presets"')
    html = re.sub(r'<h1([^>]*)>[^<]*</h1>', r'<h1\1>Korean ETF Screener</h1>', html, count=1)
    open("docs/etf.html", "w", encoding="utf-8").write("<!-- 자동 생성 파일입니다. 수정은 screener.html에서 하고 build_shell.py를 실행하세요 -->\n" + html.split("\n", 1)[1] if html.startswith("<!--") else "<!-- 자동 생성 파일입니다. 수정은 screener.html에서 하고 build_shell.py를 실행하세요 -->\n" + html)


def make_vip():
    """VIP 스크리너: 주식 스크리너(Finviz와 같음)에 한국 전용 필터, 신호, 보기를 더한 화면. screener.html을 복제해 표시만 바꿈"""
    html = open("docs/screener.html", encoding="utf-8").read()
    t = "Korean Stock VIP Screener - Insider Buying, Buybacks, Fund Stakes | koreanstocks"
    d = "Screen Korean stocks with filters built on Korean filings and flows: insider buying clusters, buybacks and share cancellations, 5% fund stakes, treasury shares and foreign buying."
    html = re.sub(r"<title>.*?</title>", f"<title>{t}</title>", html, count=1, flags=re.S)
    html = re.sub(r'<meta name="description" content="[^"]*" />', f'<meta name="description" content="{d}" />', html, count=1)
    html = re.sub(r'<meta property="og:title" content="[^"]*" />', '<meta property="og:title" content="Korean Stock VIP Screener | koreanstocks" />', html, count=1)
    html = re.sub(r'<meta property="og:description" content="[^"]*" />', '<meta property="og:description" content="Korean filings and flows as stock screener filters." />', html, count=1)
    html = html.replace("koreanstocks.net/screener.html", "koreanstocks.net/vip.html").replace("koreanstocks.net/ko/screener.html", "koreanstocks.net/ko/vip.html")
    html = html.replace('<base href="/" />', '<base href="/" />\n<script>window.KS_VIP = 1;</script>', 1)
    html = re.sub(r'<h1([^>]*)>[^<]*</h1>', r'<h1\1>Korean stock VIP screener</h1>', html, count=1)
    if html.startswith("<!--"):
        html = html.split("\n", 1)[1]
    open("docs/vip.html", "w", encoding="utf-8").write("<!-- 자동 생성 파일입니다. 수정은 screener.html에서 하고 build_shell.py를 실행하세요 -->\n" + html)


def main():
    os.makedirs("docs/ko", exist_ok=True)
    make_etf()
    make_vip()
    for p in PAGES:
        src = f"docs/{p}"
        if not os.path.exists(src):
            continue
        html = open(src, encoding="utf-8").read()
        if "<!--fv:top-->" not in html:
            print(f"[skip] {p}: 머리말 자리 없음")
            continue
        en = fill(html, p, False)
        if en != html:
            open(src, "w", encoding="utf-8").write(en)
        if p in ("404.html", "privacy.html", "contact.html", "terms.html", "refund.html"):
            continue
        ko = to_ko(fill(html, p, True), p)
        open(f"docs/ko/{p}", "w", encoding="utf-8").write(ko)
    print("[build_shell] done")


if __name__ == "__main__":
    main()
