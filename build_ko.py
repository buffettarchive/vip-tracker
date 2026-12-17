"""
build_ko.py - 영문 페이지를 그대로 복제해 한국어판을 만듭니다.

  docs/index.html      ->  docs/ko/index.html
  docs/dashboard.html  ->  docs/ko/dashboard.html
  docs/guru.html       ->  docs/ko/guru.html

디자인과 화면 로직은 영문 파일 하나를 공유합니다. 문서의 lang 속성이 ko이면
페이지 스크립트(대시보드, 투자거장, ks.js)가 한국어 문구와 한국어 공시 제목을 씁니다.
이 스크립트는 HTML에 박힌 고정 문구(머리말, 꼬리말, 알림 창, 메타 정보)만 바꿉니다.

수정은 영문 파일에서 하세요. docs/ko 쪽 두 파일은 실행할 때마다 덮어써집니다.
영문 고정 문구를 바꿔서 아래 치환이 더 이상 맞지 않으면 경고를 출력합니다.
"""

import os, re, sys

GEN_NOTE = "<!-- 자동 생성 파일입니다. 수정은 영문 원본에서 하고 build_ko.py를 실행하세요 -->"

FONTS = """<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" />
<style>
/* 한국어판: 모든 글자를 Pretendard 하나로. 영문판의 얇은 세리프 제목(Crimson Pro Light)은 한글에서 어색하므로
   큰 제목은 국내 금융사 홈페이지처럼 Pretendard 굵은 획과 좁은 자간으로 바꿈 */
:root{--sans:'Pretendard Variable',Pretendard,-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic',sans-serif;--serif:var(--sans)}
body{word-break:keep-all}
.hero h1{font-weight:700;font-size:50px;line-height:68px;letter-spacing:-1.5px;max-width:980px}
.hero .by{font-weight:500;font-size:22px;line-height:30px;letter-spacing:-.3px;margin-top:24px}
.slide h2{font-weight:700;font-size:38px;line-height:48px;letter-spacing:-1.2px}
.dialog h2{font-weight:700;font-size:30px;line-height:38px;letter-spacing:-.8px}
.most li a:before{font-weight:300}
</style>
<script>
/* 기준 주소가 사이트 루트라서 #top 같은 페이지 안 링크가 영문 홈으로 가지 않도록, 같은 페이지 안에서 스크롤만 함 */
document.addEventListener("click", function(e){
  var a = e.target.closest && e.target.closest('a[href^="#"]'); if (!a) return;
  e.preventDefault();
  var id = a.getAttribute("href").slice(1), t = id && document.getElementById(id);
  if (t && t.tagName !== "BODY") t.scrollIntoView({behavior:"smooth"}); else window.scrollTo({top:0, behavior:"smooth"});
});
</script>
"""

# 두 페이지 공통: 머리말, 꼬리말, 이메일 알림 창
COMMON = [
    ('<html lang="en" data-lang="en">', '<html lang="ko" data-lang="ko">'),
    ('<html lang="en">', '<html lang="ko">'),
    ('<a href="dashboard.html?view=insider">Insider Buying</a>', '<a href="ko/dashboard.html?view=insider">내부자 매수</a>'),
    ('<a href="dashboard.html?view=firm">Fund Filings</a>', '<a href="ko/dashboard.html?view=firm">운용사 지분공시</a>'),
    ('<a href="dashboard.html?view=buyback">Buybacks</a>', '<a href="ko/dashboard.html?view=buyback">자사주</a>'),
    ('<a href="guru.html">Gurus</a>', '<a href="ko/guru.html">투자거장</a>'),
    ('<a href="guru.html" aria-current="page">Gurus</a>', '<a href="ko/guru.html" aria-current="page">투자거장</a>'),
    ('<a class="alert-link" href="./#about">About us</a>', '<a class="alert-link" href="ko/#about">소개</a>'),
    ('<li><a href="./#about">About us</a></li>', '<li><a href="ko/#about">소개</a></li>'),
    ('<a class="alert-link" href="#about">About us</a>', '<a class="alert-link" href="#about">소개</a>'),
    ('<li><a href="#about">About us</a></li>', '<li><a href="#about">소개</a></li>'),
    ('<a class="brand" href="./" aria-label="Korean Stocks home">', '<a class="brand" href="ko/" aria-label="Korean Stocks 홈">'),
    ('data-open-alerts>Email alerts</button>', 'data-open-alerts>이메일 알림</button>'),
    ('aria-label="Main"', 'aria-label="주요 메뉴"'),
    # 스크리너는 아직 영문판만 있으므로 한국어판 메뉴에서는 뺌
    (re.compile(r'\n\s*<a href="screener\.html">Screener</a>'), ''),
    (re.compile(r'\n\s*<li><a href="screener\.html">Screener</a></li>'), ''),
    ('stroke-width="1.4"/></svg>Language<svg class="chev"', 'stroke-width="1.4"/></svg>한국어<svg class="chev"'),
    ('<h4>Data</h4>', '<h4>데이터</h4>'),
    ('<h4>Language</h4>', '<h4>언어</h4>'),
    ('Back to top <span>', '맨 위로 <span>'),
    ('aria-label="Close" data-close-alerts', 'aria-label="닫기" data-close-alerts'),
    ('<h2 id="dlg-h">Join the email alert list</h2>', '<h2 id="dlg-h">이메일 알림 신청</h2>'),
    ('<p class="intro">Email alerts for Korean insider buying, fund filings and buybacks are launching soon. Leave your email address and we will write to you when they start.</p>',
     '<p class="intro">내부자 매수, 운용사 지분공시, 자사주 공시 알림 메일을 곧 시작합니다. 이메일 주소를 남겨 주시면 시작할 때 가장 먼저 알려 드리겠습니다.</p>'),
    ('<label for="alert-email">Email address <span class="req">*</span></label>', '<label for="alert-email">이메일 주소 <span class="req">*</span></label>'),
    ('<button class="btn fill" type="submit">Join the list</button>', '<button class="btn fill" type="submit">신청하기</button>'),
    ('<p class="fine">We will send one email to confirm your address. You can unsubscribe at any time.</p>',
     '<p class="fine">주소 확인 메일을 한 번 보내 드립니다. 수신 거부는 언제든 가능합니다.</p>'),
    ('<h2>Check your inbox</h2>', '<h2>메일함을 확인해 주세요</h2>'),
    ('<p class="intro">We have sent a confirmation link to <strong id="done-email"></strong>. Once you confirm, you are on the list and we will email you when alerts begin.</p>',
     '<p class="intro"><strong id="done-email"></strong> 주소로 확인 메일을 보냈습니다. 메일 속 링크를 누르면 신청이 끝나며, 알림이 시작될 때 안내해 드리겠습니다.</p>'),
    ('data-close-alerts style="margin-top:32px">Close</button>', 'data-close-alerts style="margin-top:32px">닫기</button>'),
]

DASH_DESC = "국내 상장사의 내부자 매수, 5% 이상 운용사 지분공시, 자사주 취득과 소각을 DART 공시에서 읽어 정리합니다. 오늘의 공시를 확인하세요."
GURU_DESC = "워런 버핏, 세스 클라만, 리 루 등 미국 투자거장 80여 명의 13F 분기 포트폴리오와 매수, 매도 변동 내역을 정리합니다."

DASH = [
    ('<title>Insider Buying | Korean Stocks</title>', '<title>내부자 매수 | Korean Stocks</title>'),
    (re.compile(r'<meta name="description" content="[^"]*" />'), f'<meta name="description" content="{DASH_DESC}" />'),
    ('<link rel="canonical" href="https://koreanstocks.net/dashboard.html" />', '<link rel="canonical" href="https://koreanstocks.net/ko/dashboard.html" />'),
    ('<h1 id="h1">Insider Buying</h1>', '<h1 id="h1">내부자 매수</h1>'),
    ('placeholder="Search company, ticker or name"', 'placeholder="기업명, 종목코드, 이름 검색"'),
    ('aria-label="Search filings"', 'aria-label="공시 검색"'),
    ('aria-label="Filter"', 'aria-label="필터"'),
    ('<li class="empty">Loading filings</li>', '<li class="empty">공시를 불러오고 있습니다</li>'),
    ('<button type="button" class="dl" id="dl">Download</button>', '<button type="button" class="dl" id="dl">받기</button>'),
    (re.compile(r'<a role="menuitem" href="\./" data-lang="en" aria-current="true">English</a>(\s*)<a role="menuitem" href="ko/dashboard\.html\?view=insider" data-lang="ko" lang="ko">한국어</a>'),
     r'<a role="menuitem" href="dashboard.html?view=insider" data-lang="en">English</a>\1<a role="menuitem" href="ko/dashboard.html?view=insider" data-lang="ko" lang="ko" aria-current="true">한국어</a>'),
]

GURU = [
    ('<title>13F Portfolios of 80+ Investors | Korean Stocks</title>', '<title>미국 투자거장 13F 포트폴리오 | Korean Stocks</title>'),
    (re.compile(r'<meta name="description" content="[^"]*" />'), f'<meta name="description" content="{GURU_DESC}" />'),
    ('<link rel="canonical" href="https://koreanstocks.net/guru.html" />', '<link rel="canonical" href="https://koreanstocks.net/ko/guru.html" />'),
    ('<h1>Gurus</h1>', '<h1>투자거장</h1>'),
    ('placeholder="Search investors"', 'placeholder="투자자 검색"'),
    ('aria-label="Search investors"', 'aria-label="투자자 검색"'),
    ('<p class="dek" id="dek">Quarterly 13F holdings filed with the US Securities and Exchange Commission, with the changes each quarter and every portfolio since 2020.</p>',
     '<p class="dek" id="dek">미국 SEC에 제출된 13F 분기 보유 내역입니다. 분기별 매매와 2020년 이후 포트폴리오를 모두 볼 수 있습니다.</p>'),
    ('aria-label="Investors"', 'aria-label="투자자 목록"'),
    ('<h2 id="name">Loading</h2>', '<h2 id="name">불러오는 중</h2>'),
    ('aria-label="View"', 'aria-label="보기"'),
    ('data-t="holdings" aria-selected="true">Holdings</button>', 'data-t="holdings" aria-selected="true">보유 종목</button>'),
    ('data-t="changes" aria-selected="false">Changes</button>', 'data-t="changes" aria-selected="false">분기 변동</button>'),
    ('data-t="history" aria-selected="false">History</button>', 'data-t="history" aria-selected="false">과거 포트폴리오</button>'),
    ('aria-label="Quarter"', 'aria-label="분기"'),
    (re.compile(r'<a role="menuitem" href="guru\.html" data-lang="en" aria-current="true">English</a>(\s*)<a role="menuitem" href="ko/guru\.html" data-lang="ko" lang="ko">한국어</a>'),
     r'<a role="menuitem" href="guru.html" data-lang="en">English</a>\1<a role="menuitem" href="ko/guru.html" data-lang="ko" lang="ko" aria-current="true">한국어</a>'),
]

# 기존 한국어판에 있던 네이버 서치어드바이저 소유 확인 태그 (지우면 네이버 인증이 풀림)
HEAD_EXTRA = '<meta name="naver-site-verification" content="6a07b5913b5ed5318875354c39e3d21ce086e524" />\n'

INDEX_DESC = "국내 상장사의 내부자 매수, 운용사 지분공시, 자사주 공시와 미국 투자거장의 13F 포트폴리오를 한곳에서 확인하세요."

INDEX = [
    ('<title>Korean Stocks | Korea Market Data, Filings & Analytics</title>', '<title>Korean Stocks | 국내 공시와 시장 데이터</title>'),
    (re.compile(r'<meta name="description" content="[^"]*" />'), f'<meta name="description" content="{INDEX_DESC}" />'),
    (re.compile(r'<meta name="keywords" content="[^"]*" />'), '<meta name="keywords" content="내부자 매수, 임원 매수, 5% 지분공시, 대량보유 보고, 자사주 매입, 자사주 소각, 13F, 가치투자, DART" />'),
    ('<link rel="canonical" href="https://koreanstocks.net/" />', '<link rel="canonical" href="https://koreanstocks.net/ko/" />'),
    ('<meta property="og:title" content="Korean Stocks | Korea Market Data, Filings & Analytics" />', '<meta property="og:title" content="Korean Stocks | 국내 공시와 시장 데이터" />'),
    (re.compile(r'<meta property="og:description" content="[^"]*" />'), f'<meta property="og:description" content="{INDEX_DESC}" />'),
    ('<meta property="og:url" content="https://koreanstocks.net/" />', '<meta property="og:url" content="https://koreanstocks.net/ko/" />'),
    ('<meta property="og:locale" content="en_US" />\n<meta property="og:locale:alternate" content="ko_KR" />', '<meta property="og:locale" content="ko_KR" />\n<meta property="og:locale:alternate" content="en_US" />'),
    ('<meta name="twitter:title" content="Korean Stocks | Korea Market Data, Filings & Analytics" />', '<meta name="twitter:title" content="Korean Stocks | 국내 공시와 시장 데이터" />'),
    (re.compile(r'<meta name="twitter:description" content="[^"]*" />'), f'<meta name="twitter:description" content="{INDEX_DESC}" />'),
    (re.compile(r'("url": "https://koreanstocks.net/",\s*"description": )"[^"]*"'), r'"url": "https://koreanstocks.net/ko/",\n  "inLanguage": "ko",\n  "description": "' + INDEX_DESC + '"'),
    ('alt="Gyeongbokgung Palace and Bugaksan at dusk, Seoul"', 'alt="해 질 녘 경복궁과 북악산"'),
    ('<h1>&ldquo;Insiders might sell their shares for any number of reasons, but they buy them for only one: they think the price will rise.&rdquo;</h1>',
     '<h1>내부자들이 주식을 파는 이유는 수천 가지가 넘지만,<br />그들이 주식을 사는 이유는 단 하나뿐이다.<br />가격이 오를 것이라고 믿기 때문이다.</h1>'),
    ('<p class="by">- Peter Lynch</p>', '<p class="by">- 피터 린치</p>'),
    ('<h2 id="news-h">Korea Filings</h2>', '<h2 id="news-h">주요 공시</h2>'),
    ('<a href="dashboard.html?view=insider">\n          <figure>', '<a href="ko/dashboard.html?view=insider">\n          <figure>'),
    ('alt="Yeouido, Seoul\'s financial district, at night"', 'alt="밤의 여의도 금융가"'),
    ('<h3>Loading the latest filings</h3>', '<h3>최신 공시를 불러오고 있습니다</h3>'),
    ('<h4>Latest</h4>', '<h4>최신 공시</h4>'),
    ('<h4 id="mostH">Most insiders buying</h4>', '<h4 id="mostH">내부자 매수가 많은 기업</h4>'),
    ('aria-label="Featured"', 'aria-label="주요 서비스"'),
    ('alt="Seoul at night"', 'alt="서울의 밤"'),
    ('<h2>What Korean insiders are buying</h2>', '<h2>내부자가 사들이는 종목</h2>'),
    ('<p class="sub">Insider buying</p>', '<p class="sub">내부자 매수</p>'),
    ("<p id=\"s-ins\">Chairmen, chief executives and major shareholders reporting open market purchases of their own company's shares.</p>",
     '<p id="s-ins">회장, 대표이사, 주요주주가 자기 회사 주식을 사들인 공시를 모았습니다.</p>'),
    ('<a class="btn ghost" href="dashboard.html?view=insider">View insider buying</a>', '<a class="btn ghost" href="ko/dashboard.html?view=insider">내부자 매수 보기</a>'),
    ('alt="Yeouido financial district at night"', 'alt="밤의 여의도 금융가"'),
    ('<h2>Where Korean funds are moving</h2>', '<h2>운용사의 지분 변동</h2>'),
    ('<p class="sub">Fund filings</p>', '<p class="sub">운용사 지분공시</p>'),
    ('<p id="s-fund">Stake changes filed by Korean value managers once a holding crosses five per cent.</p>',
     '<p id="s-fund">가치투자 운용사와 해외 행동주의 펀드가 5% 이상 보유한 종목의 지분 변동 공시입니다.</p>'),
    ('<a class="btn ghost" href="dashboard.html?view=firm">View fund filings</a>', '<a class="btn ghost" href="ko/dashboard.html?view=firm">운용사 지분공시 보기</a>'),
    ('alt="Han River and the Seoul skyline at night"', 'alt="밤의 한강과 서울 스카이라인"'),
    ('<h2>Companies buying back their own shares</h2>', '<h2>자사주를 사들이는 기업</h2>'),
    ('<p class="sub">Buybacks</p>', '<p class="sub">자사주</p>'),
    ('<p id="s-bb">Board decisions to repurchase shares, with the amount, the share count and the stated purpose.</p>',
     '<p id="s-bb">자사주 매입 금액과 주식 수, 목적을 담은 이사회 결정입니다.</p>'),
    ('<a class="btn ghost" href="dashboard.html?view=buyback">View buybacks</a>', '<a class="btn ghost" href="ko/dashboard.html?view=buyback">자사주 보기</a>'),
    ('alt="Omaha skyline at dusk"', 'alt="해 질 녘 오마하 스카이라인"'),
    ('<h2>What the great investors own</h2>', '<h2>투자거장의 포트폴리오</h2>'),
    ('<p class="sub">Gurus</p>', '<p class="sub">투자거장</p>'),
    ('<p>Quarterly 13F holdings of Warren Buffett, Seth Klarman, Li Lu, Mohnish Pabrai and more than eighty other investors.</p>',
     '<p>워런 버핏, 세스 클라만, 리 루, 모니시 파브라이 등 투자자 80여 명의 분기별 13F 보유 내역입니다.</p>'),
    ('<a class="btn ghost" href="guru.html">See the portfolios</a>', '<a class="btn ghost" href="ko/guru.html">포트폴리오 보기</a>'),
    ('alt="Gwanghwamun Gate at night"', 'alt="밤의 광화문"'),
    ('<h2>Korean filings in your inbox</h2>', '<h2>공시 알림을 메일로</h2>'),
    ('<p class="sub">Email alerts</p>', '<p class="sub">이메일 알림</p>'),
    ('<p>Email alerts for new insider purchases, fund filings and buybacks are launching soon. Join the list and we will write to you when they start.</p>',
     '<p>내부자 매수, 운용사 지분공시, 자사주 공시를 메일로 알려 드리는 서비스를 곧 시작합니다. 미리 신청해 두시면 시작할 때 안내해 드리겠습니다.</p>'),
    ('<button class="btn ghost" type="button" data-open-alerts>Join the list</button>', '<button class="btn ghost" type="button" data-open-alerts>알림 신청</button>'),
    ('aria-label="Choose slide"', 'aria-label="슬라이드 선택"'),
    (re.compile(r'<a role="menuitem" href="\./" data-lang="en" aria-current="true">English</a>(\s*)<a role="menuitem" href="ko/" data-lang="ko" lang="ko">한국어</a>'),
     r'<a role="menuitem" href="./" data-lang="en">English</a>\1<a role="menuitem" href="ko/" data-lang="ko" lang="ko" aria-current="true">한국어</a>'),
    ('<a class="totop" href="#">', '<a class="totop" href="#top">'),
]

PAGES = [("docs/index.html", "docs/ko/index.html", INDEX),
         ("docs/dashboard.html", "docs/ko/dashboard.html", DASH),
         ("docs/guru.html", "docs/ko/guru.html", GURU)]


def apply(s, rules, name, warn):
    for a, b in rules:
        if isinstance(a, re.Pattern):
            s, n = a.subn(b, s)
        else:
            n = s.count(a)
            s = s.replace(a, b)
        if n == 0:
            warn.append(f"{name}: 치환 대상 없음 -> {a.pattern if isinstance(a, re.Pattern) else a[:70]}")
    return s


def build(src, rules):
    s = open(src, encoding="utf-8").read()
    warn = []
    s = apply(s, rules, src, warn)
    # 영문판에만 해당하는 html lang 치환 중 하나는 항상 비어 있으므로 경고에서 제외
    warn = [w for w in warn if "<html lang" not in w]
    s = apply(s, COMMON, src, warn)
    # 공통 목록에는 한 페이지에만 있는 문구가 섞여 있어, 그런 항목의 빈 치환은 경고에서 뺌
    warn = [w for w in warn if "<html lang" not in w and 'aria-current="page">Gurus' not in w and "About us" not in w]
    if "About us" in s:
        warn.append(f"{src}: About us 문구가 남아 있음")
    if '<html lang="ko"' not in s:
        warn.append(f"{src}: html lang을 ko로 바꾸지 못함")
    # /ko/ 폴더에서도 이미지, 데이터, 스타일 경로가 그대로 맞도록 기준 주소를 사이트 루트로
    s = s.replace("<head>\n", "<head>\n" + GEN_NOTE + '\n<base href="/" />\n' + HEAD_EXTRA, 1)
    s = s.replace("</head>", FONTS + "</head>", 1)
    return s, warn


def main():
    warns = []
    for src, out, rules in PAGES:
        s, w = build(src, rules)
        warns += w
        old = open(out, encoding="utf-8").read() if os.path.exists(out) else ""
        if s != old:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, "w", encoding="utf-8").write(s)
            print(f"[build_ko] {out} 갱신")
        else:
            print(f"[build_ko] {out} 변경 없음")
    for w in warns:
        print("[build_ko] 경고 " + w)
    if warns and "--strict" in sys.argv:
        sys.exit(1)


if __name__ == "__main__":
    main()
