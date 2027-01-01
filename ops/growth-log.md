# 성장 업무 기록

판정 기준: 한국 제외, 참여 세션만, 데이터센터 도시와 (not set) 도시 제외. facebook.com, m.facebook.com 유입으로 Springfield, Fort Worth, Lulea, Prineville, Forest City에서 6~14초 머문 세션은 링크 미리보기 봇으로 보고 제외. Groningen도 데이터센터 의심으로 제외.
2026-12-21 사용자 지시: 7일 합계가 아니라 1일 단위로 기록하고 전일과 비교. 28일은 참고만.
날짜 구간은 GA4는 어제까지, Search Console은 화면에 나온 마지막 날짜까지.

## 2026-12-21

- 해외 실제 이용자(GA4): 어제 0명, 7일(12/14~12/20) 2명, 전주(12/7~12/13) 0명, 28일(11/23~12/20) 4명 (Seattle 1분 26초, Berkeley 30초, Sydney 1분 52초, Toronto 25초). 기준 적용 전 해외 참여 세션은 7일 7건, 28일 16건.
- 해외 google / organic(GA4 28일): 3세션. Seattle은 /guru.html, Berkeley는 /ko/dashboard.html, Schlieren은 /stock/004430/ (4초, 비참여).
- Search Console 7일(12/13~12/19): 클릭 3, 노출 280, CTR 1.1%, 순위 12.1. 28일(데이터는 11/28부터): 클릭 5, 노출 453, CTR 1.1%, 순위 14.
- 색인: 생성 1.41천, 미생성 223 (크롤링됨 미색인 219, 대체 페이지 2, 5xx 2). 사이트맵 발견 2,566 (12/19 읽음).
- 벤치마크: Finviz AAPL 종목 페이지(title은 AAPL - Apple Inc Stock Price and Quote, Rating Change 칸은 Hold → Buy처럼 전부 영문), StockAnalysis 005930(title은 Samsung Electronics (KRX:005930) Stock Price & Overview, 실적과 애널리스트를 문장으로 요약).
- 한 일: 종목 페이지의 한글 투자의견(없음, 투자의견없음)을 Not Rated로, 대표자 이름에 직함이 섞여 로마자로 적히던 오류를 이름만 남기도록 수정 (build_stocks.py의 rating_en, ceo_names).
- 제안(미실행): 1) 종목 페이지 title에 거래소 표기 KOSPI:005930 넣기 2) 옛 주소 dashboard.html, guru.html의 noindex 제거 3) 종목 페이지에 실적과 애널리스트 요약 문장 넣기.
- 장애 수정: 스크리너 시세 갱신(price)이 09:44에 KeyError 'pc'로 멈춤. 재무 지표가 없는 종목에서 빈 값으로 두도록 build_screener.py 한 줄 수정.
- 색인된 페이지 예시 10개는 모두 /stock/ 페이지이며 최종 크롤링 12/19. /stock/만의 색인 수는 화면에 따로 나오지 않아 미확인.
- 다음 실행(12/22)의 직접 개선 1건: 위 제안 2) 옛 주소 dashboard.html, guru.html(ko, en 폴더 포함)의 noindex 제거. 사용자에게 다른 말씀이 없으면 적용하겠다고 보고함.

## 2026-12-22

- 해외 실제 이용자(GA4, 12/21 하루): 6명 (Turku 1분 20초 google/organic /stock/000660/, Wroclaw 30초 google/organic /stock/204320/, Jakarta 28초 /stock/033540/, Casablanca 20초 /stock/009150/, Seattle 14초 /, Kolkata 2초 /stock/413390/; 마지막 넷은 direct). 단순 평균 참여 29초. 전일(12/20) 0명. 참여 0초인 Columbus(데이터센터 의심), Tucson은 제외.
- 해외 google / organic(GA4, 12/21): 2명 (핀란드, 폴란드), 모두 종목 페이지 랜딩. 28일 기준 해외 실제 이용자 약 10명.
- Search Console(12/20 하루): 클릭 2, 노출 666, CTR 0.3%, 순위 11.1 (12/19: 클릭 1, 노출 209, 순위 12.2). 해외 노출 573(전일 190), 해외 클릭 1(핀란드). 28일: 클릭 7, 노출 1.12천, CTR 0.6%, 순위 12.2.
- 주목 검색어(12/20): kosdaq: 046120, kospi samsung stock, kospi sk hynix, kospi samsung 등 거래소:코드 형식 검색. /stock/000660/ 노출 41, 순위 17.9.
- 색인: 생성 1.41천, 미생성 223 (변동 없음).
- 벤치마크: Finviz AAPL 종목 페이지의 Peers, Held by 티커 hover 상자(data-boxover: 466x219 일봉 차트 + 회사명, 업종, 국가, 시가총액 또는 AUM; 폭 482px, 배경 #22262f, 테두리 #4c5263, 하단 #353945 12px). Peers 제목은 /screener?t=AAPL,MSFT,... 로 연결.
- 한 일: 종목 페이지 Peers, Held by 코드에 Finviz와 같은 hover 상자 추가(build_stocks.py BOX, stock.js boxShow, stock.css .bo). 옛 주소 dashboard.html, guru.html(ko, en 포함)의 noindex 제거.
- 관찰: 종목 페이지 2,557개 전부 Business profile 칸이 준비 중 문구(빈 데이터).
- 제안(미실행): 1) 종목 페이지 Business profile을 DART 사업보고서 사업의 내용 요약으로 채우기 2) Peers 제목 링크를 screener.html?t=자기,동종 목록으로 3) Bing Webmaster Tools 등록과 사이트맵 제출(사용자 계정 작업). 어제 제안 1(title에 KOSPI:005930 형식)은 거래소:코드 검색어 근거로 재요청.
- 추가 반영(사용자 승인): 종목 페이지 title을 Name (KOSPI:005930) Stock Price and Quote 형식으로, Peers 제목 링크를 screener.html?t=자기,동종 목록으로 변경(Finviz /screener?t=AAPL,MSFT,...). 배포 확인.
- 사업 개요 미작성 원인: research.yml의 fetch_ir.py 단계에 ANTHROPIC_API_KEY 시크릿이 비어 있어 작성을 건너뜀(12/21 22:47 UTC 로그). 시크릿 등록 시 하루 400종목씩 자동 작성. Bing 등록은 사용자가 별도 에이전트(피클)에 위임.

## 2026-12-23

- Bing Webmaster Tools 등록 완료(피클 대행, 사용자 보고): Google Search Console 가져오기로 소유권 확인. sitemap.xml 처리 성공, 발견 URL 3.8K, 오류 0, 경고 0. URL Inspection 결과 홈은 Indexed, /stock/005930/과 /stock/000660/은 Not discovered. 세 URL 모두 색인 요청(일일 할당 100건 중 3건 사용). 데이터 반영까지 최대 48시간.
- IndexNow 도입: 키 파일 docs/385e932fa0ca98ff544a1f97549a3e76.txt, 제출 스크립트 ops/indexnow.py, i18n.yml에 단계 추가(종목 페이지 갱신 커밋이 push되면 바뀐 HTML 주소만 제출, 수동 실행 시 indexnow_all로 사이트맵 전체 제출). 첫 전체 제출(3,770건)은 403 SiteVerificationNotCompleted(키 확인 대기). 90분 뒤 재시도 예약.
- IndexNow 재시도(12/22 17:07 UTC 실행): 사이트맵 전체 3,770건 제출, 응답 200(성공). 이후 종목 페이지 갱신 커밋마다 바뀐 주소만 자동 제출.
- 해외 실제 이용자(GA4, 12/22 하루): 2명 (Mumbai 12초 direct /stock/005940/, Dubai 0초 direct /stock/234300/ 참여 세션이나 참여 시간 0초). 전일(12/21) 6명, 29초. 제외: Council Bluffs 4, Glenview 4, Osaka 2(모두 비참여 0초), (not set) 1, Kuala Lumpur 1(google/organic, 비참여 3초), Lulea와 Springfield(m.facebook.com 미리보기 봇).
- 해외 google / organic 실제 이용자(12/22): 0명. 28일(11/25~12/22) 해외 실제 이용자 12명, 그중 google/organic 4명(Berkeley, Seattle, Turku, Wroclaw).
- 한국(12/22): 3명 (Seoul ig 35초, Busan google/organic 1분 36초 랜딩 /screener.html?t=389020, Bucheon ig 37초).
- Search Console(12/22 하루, 속보치): 클릭 5, 노출 422, CTR 1.2%, 순위 10.6. 해외 노출 395, 해외 클릭 4(인도, 일본, 말레이시아, 체코). 12/21: 클릭 1, 노출 851, 순위 11.8, 해외 노출 745, 해외 클릭 1(폴란드). 28일(11/28~12/20 확정): 클릭 7, 노출 1.12천.
- 주목 검색어(12/22): jyp entertainment stock 순위 20.8, sm entertainment stock 25.3, doosan bobcat stock 32.2, sk hynix korea stock 41.5 (회사명 + stock 검색어, 순위 낮음). kosdaq: 060250 클릭 1. /stock/000660/ 노출 16, 순위 37.9.
- 색인: 생성 1.41천, 미생성 223 (변동 없음).
- 벤치마크: Finviz MSFT 종목 페이지. title MSFT - Microsoft Corp Stock Price and Quote, meta description은 짧은 고정 문구, canonical은 /stock?t=MSFT, h1 티커 + 회사명, 회사 소개 문단(Microsoft Corp. engages in ...)이 페이지 상단 근처. 시세에는 항상 최신 시각 표시.
- 발견(데이터 정확성): 화~토 05:20 KST 전체 갱신(full)이 Yahoo에서 1~3일 늦은 일봉을 받아 공개 시세를 되돌림. 12/23 06:23 갱신본 기준일 12/21(전날 17:00엔 12/22), 12/22 07:16 갱신본 기준일 12/18, 12/19 05:58 갱신본 12/17. 다음 price 갱신(09:40 KST)까지 약 4시간, 미국 동부 오후 3시~8시 동안 해외 이용자가 하루 이상 지난 시세를 봄.
- 한 일: build_screener.py에 전체 갱신의 시세 기준일이 이미 공개된 기준일보다 오래되면 docs/screener.json과 업종 시계열을 덮어쓰지 않는 보호 장치 추가(DART 캐시는 그대로 저장, 다음 price 갱신에서 반영). 토요일 전체 갱신이 막히면 그 DART 변경은 월요일 09:40에 반영됨.
- 제안(미실행): 1) 종목 페이지 meta description의 Business profile 문구를 실제로 채워진 항목만 나열하도록 수정 2) 회사명 + stock 검색어 대응으로 영문 별칭(JYP Ent., SM Ent. 등)과 한글명을 h2 회사명 줄에 표시하는지 점검, title은 유지 3) screener.html?t= 주소가 검색 결과에 노출되므로 canonical과 noindex 정책 결정.
- 12/23 수정: hover 상자의 시가총액을 빌드 때 페이지에 넣었더니 시세 갱신마다 종목 페이지 약 2,250개가 다시 쓰이고 IndexNow에 반복 제출됨(12/23 09:00~15:49 KST 회당 2,2xx건). 시가총액과 AUM을 hover 때 시세 묶음에서 읽도록 바꿈. 재빌드 시 변경 0건 확인, 실제 사이트에서 값 표시 확인.
- 12/23 사용자 승인 3건 반영: 1) meta description은 실제 있는 항목만 나열(예: JYP는 revenue mix, ownership and governance, financial statements from DART and analyst targets) 2) 회사명 줄 점검 결과 영문명(링크)과 한글명 표시는 이미 Finviz 구성과 같음. 사업 개요가 없는 종목은 Profile 칸(Finviz 회사 소개 자리, 페이지 하단)에 DART 기업개황과 스크리너 분류로 확인되는 사실만으로 소개 문단을 넣음(거래소, 코드, 분류, DART 영문 법인명, 설립일, 대표이사, 결산월). JSON-LD에 legalName 추가 3) robots.txt에 /screener.html?, /etf.html?(ko 포함) Disallow 추가(Finviz robots.txt의 Disallow: /screener?* 따름). 배포 확인 뒤 IndexNow 전체 3,769건 1회 제출, 응답 200.
- 12/23 ANTHROPIC_API_KEY 등록(사용자). 사업 개요 시험 실행 5종목(profiles_only): 005930, 000660, 373220, 032830, 105560 작성, 402340과 207940은 응답 JSON 실패(출력 한도 6000 의심), 005380은 사업보고서 본문 추출 부족(short). 입력 32,540, 출력 20,680 토큰. 한 종목 약 2분.
- 수정: 작성 순서를 시가총액 큰 순으로, 출력 한도 16000, 4개 동시 작성, research.yml에 profiles_only 입력 추가. 400종목 실행 디스패치(12/23 18:58 KST), 결과 확인 예약.
- 12/23 사업 개요 400종목 실행(19:58~21:06 KST, 4개 동시): 400종목 작성, 입력 4,304,758 토큰, 출력 3,688,817 토큰. 실패 32건(사업보고서 본문 못 찾음 31, 응답 오류 1). 종목 페이지 400개 재빌드, IndexNow 400건 제출 응답 200. 실제 사이트 /stock/005930/ 사업 개요 표시 확인.
- 본문 못 찾음 원인과 수정: 겸업 회사의 절 제목에 (제조서비스업), (금융업)이 붙음(현대차, 카카오), 최신 보고서가 정정 신고라 원문 파일이 없거나(014) 감사보고서만 있음(한화에어로스페이스, 삼성화재, 메리츠금융). 괄호 업종 표시 무시, 이전 사업보고서로 넘어가도록 수정. 재시도 6종목 중 현대차, 카카오, KT, 한화에어로스페이스, 삼성화재, 메리츠금융 작성. DB손해보험은 아직 실패. 나머지는 매일 07시 실행에서 재시도.

## 2026-12-24

- 해외 실제 이용자(GA4, 12/23 하루): 3명 (Chennai 1분 08초 gemini.google.com/ai-assistant 랜딩 /stock/357250, Kuala Lumpur 1분 04초 google/organic 랜딩 /stock/004090, Coimbatore 1초 google/organic 랜딩 /stock/329180). 단순 평균 참여 44초. 전일(12/22) 2명. 제외: (not set) 5, Singapore 4와 Chicago, Great Neck, Konya(모두 aocr.org / referral 0초, 스팸 리퍼러 12세션), The Dalles 3, Council Bluffs 2, Beijing 2, Dublin 2, Hyderabad 2 등 비참여.
- 첫 AI 어시스턴트 유입: gemini.google.com 2세션(인도 Chennai), 참여 1. 28일 해외 실제 참여 세션 약 15건(google/organic 6).
- 한국(12/23): 4명 (Seoul 2, Daegu, Incheon; ig 3, direct 1 /insider.html 1분 44초).
- Search Console(12/22 확정, 하루): 클릭 8, 노출 1,010, CTR 0.8%, 순위 10.3 (12/21: 클릭 1, 노출 851, 순위 11.8). 해외 노출 922, 해외 클릭 7(말레이시아 3, 인도 2, 일본 1, 체코 1). 미국 노출 352 클릭 0. 12/23 속보치: 클릭 1, 노출 467, 순위 10.5. 28일(11/28~12/22): 클릭 16, 노출 2.98천, 순위 11.5.
- 주목 검색어(12/22): koos group 순위 3.3(노출 11), kospi samsung 8.3, artist company stock 12.7, lg energy solution stock 12.4, jyp entertainment stock 20.8, sk hynix korea stock 41.5. 12/23 속보치 samsung 순위 2.0, cổ phiếu krafton hôm nay(베트남어) 12.0. 페이지: /stock/004090/ 클릭 2(순위 4.5), /stock/000660/ 노출 33 순위 35.4, /stock/005930/ 노출 21 순위 14.5.
- 색인: 생성 1.41천, 미생성 223 (변동 없음).
- 벤치마크: Finviz NVDA 종목 페이지 구성(Peers/Held by, 스냅숏, 애널리스트 21행, 뉴스 100행 target=_blank rel=nofollow, 재무, Insider Trading 56행, Profile, 기관 보유 10행). Insider Trading 표의 내부자 이름은 내부 페이지 /insidertrading?oc=<보고자>&tc=7로 연결(색은 행 색 그대로, 밑줄 없음), 그 페이지는 h1 Teter Timothy S. - Insider Transactions(가운데, 굵게 16px/24px, #f3f3f5, 위 20px) 아래에 같은 보기 버튼과 표.
- 한 일: 종목 페이지 내부자 표의 이름을 insider.html?oc=<DART 보고자명>&t=<종목>으로 연결하고, insider.html에 보고자별 보기(제목, 표, 필터 유지, noindex) 추가. 최근 몇 주만 담은 insider_all.json에 5월 이후 장내매수(insider.json)를 합쳐 과거 거래도 표시. 동명이인 방지를 위해 종목코드로 함께 거름.
- 데이터 수정: 지분, 계열사 이름의 사업보고서 각주 (주1), (주2)가 Ju1로 로마자화되던 오류(46종목) 제거, 위촉임원을 Contract Executive로 표기.
- 제안(미실행): 1) 종목 페이지 정적 HTML의 스냅숏 값이 모두 - (JS로 채움). 핵심 몇 칸(시가총액, P/E, 가격)을 빌드 때 넣어 크롤러와 첫 화면에 보이게 2) aocr.org 스팸 리퍼러를 GA 데이터 필터나 보고서 제외 3) Gemini 유입 대응으로 종목 페이지 사업 개요 확충(남은 2,100여 종목) 우선순위 상향.

## 2026-12-24

- 사용자 방향(피클 전달): 외부 커뮤니티 배포 없음, 검색 유입, 고유 데이터, 체류 UX에 집중. 장기 목표 검색만으로 하루 실제 이용자 100명. 12/31 중간 체크: 봇과 0~12초 direct 제외 실제 체류자 5명 이상.
- IndexNow 보완: 다른 커밋(사람, 다른 봇)으로 바뀐 페이지가 빠지던 문제. 태그 indexnow-last 이후 바뀐 페이지를 매 i18n 실행에서 제출하고 태그를 옮기도록 변경(diff 실패나 제출 실패 시 태그 유지). 12/24 09:50 이후 누락분 1,127건 제출, 응답 200.
- 12/24 09:50 2,432건 제출은 research 전체 재무제표 단계가 과거 연도(FY2020~FY2022)를 추가한 실제 내용 변경(커밋 98078fa8).
- 벤치마크: Finviz Elite 비교표(finviz.com/elite) Free는 기본 필터, 쪽당 20행, 재무제표 3년, 내보내기와 알림 없음. Elite는 고급 필터, 100행, 10년, CSV 내보내기, 알림. 스크리너의 Elite 전용 필터는 Elite only 라벨의 비활성 선택칸(opacity .5, cursor not-allowed). 무료도 결과 전체를 쪽 단위로 볼 수 있음(#1 / 5549 Total).
- VIP Screener 공개 범위 설계안 제출(미실행).
- 12/24 저녁 반영(피클 전수 점검 후속): 1) 메인 상단 차트 3, 4칸을 원/달러(Yahoo KRW=X 일봉)와 국고채 10년(네이버 증권 KR10YT=RR 일봉, ECOS_API_KEY 시크릿이 있으면 한국은행 ECOS 817Y002로 전환)로 교체. 1465px 미만에서는 Finviz처럼 4번째 칸 숨김. 2) GSC 리디렉션(watchlist.html?add=): 종목, ETF 페이지의 관심종목 추가와 스크리너 버튼에 rel=nofollow, robots.txt에 /watchlist.html? Disallow. 3) 종목 페이지 정적 HTML에 전일 종가 기준 시가총액, 시가총액($), P/E, 전일 종가(하루 한 번만 바뀌어 페이지 반복 재작성 없음, 재빌드 0건 확인). 4) 사업 개요 1000종목 실행(6개 동시) 디스패치.
- 12/24 screener.json 결함 진단(사용자 요청): 1) 영문명 잘림은 버그. 회사 형태 접미어 규칙이 이름 끝의 CO, INC를 단어 경계 없이 지움(KOREA ZINC INC가 Korea Z, KANGNAM JEVISCO가 Kangnam Jevis 등 약 37종목). 규칙 수정, i18n 사전에 저장된 잘린 이름 10건 복구, 재빌드 후 Korea Zinc, Kangnam Jevisco 확인. 2) tgt는 한경 컨센서스(90일)만 쓰고 네이버 컨센서스 목표가를 안 쓰던 누락. rec처럼 보완해 436에서 560으로. 3) epsrev 0%는 추정치 이력(est_hist.json)이 12/22부터 쌓여 25일이 안 됨. 2027-01-16경부터 값이 생김. 4) fpe, peg, rec는 애널리스트 커버리지 한계(네이버 추정 EPS 666종목). 5) evebitda 12%는 DART 현금흐름표에 감가상각비가 없는 회사가 대부분(삼성전자, SK하이닉스, 현대차, 카카오도 없음, 주석에만 기재). 출처 한계.
- 12/24 23시 확정 사항 반영(커밋 4a5abf69d): Contact 페이지(contact.html, 문의 메일), 머리말 메뉴 Pricing 옆과 꼬리말에 Contact 링크(Finviz 꼬리말에 Contact). Pricing은 결제 운영 전까지 Launching soon 표시와 안내 문단, A안 비교표(결과 전체 무료, 쪽당 20 대 100행, VIP 필터 8개 중 3개 대 전체, 재무제표 5년 대 10년, CSV는 Elite). 실재하지 않는 스몰캡 분석 노트 문구 삭제. 사이트맵에 vip, pricing, contact 추가. privacy.html hreflang 오류 수정.
- screener.json 추가 결함(커밋 7167ee74e): stt, epst 0%는 8개 분기가 없어 계산을 건너뛰던 것. 최근 보고서의 전년 동기 누적 열로 직전 TTM을 만들어 stt 91.5%, epst 58.5%(삼성전자 매출 TTM +88.39%, 수기 계산과 일치). p5y 0%는 월말 종가를 5년만 받아 60개월 전 값이 없던 것, 6년으로 늘림(다음 전체 갱신 05:20부터). mcap 누락 210곳은 주식 총수 표의 구분명이 정확히 보통주가 아니면 버리고 빈 값을 영구 저장하던 버그, 규칙 완화와 빈 캐시 6,327건 삭제(다음 전체 갱신에서 재조회). 30% 초과 등락 3종목(476040, 489460, 435570)은 거래정지 뒤 재개일로 정지 전 종가 대비 값이라 비움.
- 12/24 23시 추가 감사 반영(커밋 d356119aa, 08b4af16d): 1) 목표주가 이상치: 한경 리포트 중 증권사 자기 종목코드로 붙은 4건(한화투자증권 3건, 대신증권 1건, 실제로는 다른 회사 리포트)이 원인. 증권사 이름과 종목 한글명이 같은 리포트 제외, 목표가가 현재가 5배 초과나 0.2배 미만이면 비움. 대신증권 목표가 240,000에서 30,000(SK증권), 한화투자증권은 없음. 2) 시총 누락: DART 응답으로 구분명이 보통주식, 보통주(미래에셋증권), 의결권 있는 주식(KCC)인 것 확인. 두산, 미래에셋증권은 최신 3분기 보고서가 합계 -만 있어 앞 보고서로 넘어감. 05:20 전체 갱신에서 재조회. 3) 30% 초과 등락 0건 라이브 확인(476040, 489460은 12/17~12/23 거래량 0 뒤 12/24 재개). 4) 영문명: &와 마침표로 붙은 단어 조각별 대소문자(Hanwha Investment&Securities, Samsung E&A, Hyundai G.F. Holdings, J.Estina, Samil C&S), 사전 19건 복구, 중복명 Polaris Sewon, SG Segye Mulsan으로 구분. ALT 두 회사(172670, 459550)와 Dcksung, HeunguOil, SillaTextile은 DART 등록 영문명이라 유지.

## 2026-12-25

- 2차 QA 반영(커밋 e1a88bdd8, 6f69f09fc, 5090a1215): PEG 폭발은 시가총액 의심으로 P/E를 비운 뒤 PEG가 남은 것(229640, 092730)과 성장률 0.09%(089860). P/E 1000 이하, 성장률 1% 이상일 때만 계산, 시가총액 의심 시 배수 전부 비움. 최댓값 13.77. 가격이 고가, 저가 밖이던 4종목은 Yahoo 마지막 일봉의 종가가 고저보다 늦게 갱신되는 문제, 범위에 현재가 포함. ETF도 네이버 현재가와 Yahoo 52주 고저 시차, 같은 방식으로 0건. ETF 괴리율 30% 초과(ACE 러시아 +17,429%) 비표시. ETF athp, atlp는 출처 없음(ETF 화면에서 해당 필터 이미 제외). fpe 500 초과 5종목은 추정 EPS가 매우 작은 실제 계산값(Finviz도 표시), 유지.
- ipo 누락 9종목은 Yahoo 전체 기간 자료가 없는 종목. 일봉 첫날로 채우는 대안은 DestinPower가 2026-12-22로 나와 폐기, 누락 종목만 매 실행 재조회하도록 변경. 12/25 00:37 실행에서 Yahoo가 신규 상장 6종목에 404를 내 스크리너에서 빠짐, 재시도와 직전 공개본 행 유지 추가, 6종목 복구.
- 내부자 미래 날짜 5건: DART 세부변동내역의 변동일이 장내 매매는 결제일(T+2) 기준이라 생긴 것(매핑 오류 아님, 12/27 인바이오는 원 공시 기재값). Date 머리말에 결제일 설명 툴팁, 한국어 라벨 거래일을 변동일로.
- 유입, 체류 개선: 종목 페이지 검색 설명문에 사업 한 줄과 전일 종가 시가총액, P/E 추가. 사이트맵 종목 페이지에 실제 변경일 lastmod.
- 12/25 01시 ipo, 시세 정정(커밋 4328622d0, f87314a07): 앞선 보고의 476040, 489460 거래정지 재개 진단은 틀림. Yahoo 일봉이 신규 상장 등 18종목에서 몇 주째 같은 가격, 거래량 0으로 멈춰 있었음(476040 실제 12/24 종가 10,210원, +15.24%, 네이버 확인). Yahoo가 멈추면 네이버 일봉으로 대체해 18종목 교정, 거래정지로 잘못 빠졌던 4종목 추가로 2,559종목. 상장일 9종목은 Yahoo 전체 기간 재조회로 채움. DestinPower, Dabeeo, InterX, MDS Korea는 DART 증권신고서(발행조건확정)와 투자설명서로 2026년 12월 신규 상장 확인(앞서 오류로 본 판단 정정). ipo 누락 0.
- 12/25 01:30 AdSense 재제출(피클, 사용자 승인). 사업 개요 1,000종목 실행 완료(입력 10,534,632, 출력 9,173,646 토큰, 실패 62건 중 short 42건은 금융사), 프로필 1,819개. 남은 740종목 800종목 실행 디스패치. 금융사는 1. 사업의 개요가 짧아 II. 사업의 내용 장 전체를 쓰도록 수정(커밋 2ae17c052).
- 시세 기준일이 12/23에 머문 문제: Yahoo 12/24 일봉의 종가, 거래량이 비어 있었음. 그날 봉이면 Yahoo 현재가와 당일 시고저, 거래량으로 채우도록 수정(커밋 2ae17c052, 21dd75b06), asof 2026-12-24. 493260의 섞인 값은 Yahoo 12/23 종가 7,180(네이버 7,220)이 원인, 지금은 12/24 6,930. Yahoo 현재가가 정규장 종가와 조금 다를 수 있음(삼성전자 183,700, 네이버 종가 183,900). 마지막 봉만 거래량이 있고 앞이 멈춘 경우도 네이버로(커밋 3번째).
- insider.html 정적 HTML: 최근 장내 매수 50건을 페이지 HTML에 직접(커밋 d74a53590), 15분마다 갱신.
- 12/25 03:18 사업 개요 800종목 실행 완료(입력 8,812,432, 출력 6,763,096 토큰). 스크리너 2,559종목 중 2,410종목에 사업 개요, 남은 149종목은 대부분 보험, 증권, 카드(본문이 짧아 실패). 실패 기록을 지우고 II. 사업의 내용 장 전체 사용 수정이 적용된 200종목 실행 디스패치. i18n 재빌드 591개 페이지, IndexNow 591건 200.
- 12/25 04:29 사업 개요 200종목 실행(입력 2,402,095, 출력 1,645,198 토큰): DB손해보험, 삼성카드, 한국금융지주 등 금융사 작성됨. 스크리너 2,559종목 중 사업 개요 없는 종목 81개, 대부분 최근 상장으로 사업보고서가 아직 없는 회사(인제니아테라퓨틱스, 마키나락스, 에이엘로봇 등). 다음 후보: 증권신고서(투자설명서)의 사업의 내용으로 작성.
- 12/25 06시 3차 QA 반영(커밋 7ddcda929 외): 네이버 시가총액(integration marketValue)을 받아 DART 주식 총수를 점검. 3배 넘게 어긋나면 1,000이나 1,000,000으로 나눠 맞으면 단위 오기(LS에코에너지, 소프트캠프, 네오팜 등 6종목), 아니면 네이버 시가총액 / 현재가. 액면분할, 감자 뒤 DART 값이 옛 주식 수인 종목 다수 교정(LS일렉트릭 30,000,000에서 149,711,723 등), 스팩 4종목, 시총 누락 21종목 0으로. EPS 0 이하면 P/E 비움, 한 달 85% 하락이나 6.7배 상승 월이 있으면 그 구간 p3y, p5y 비움(27종목). 상호 변경 5종목 영문명 교정(ONGIL Next, DK Centellian, Wonik H&X, Oatox, ONE), 영문명 비교를 매일 갱신되는 corps.json 기준으로. 프로필: 사업보고서가 없는 신규 상장사는 상장 증권신고서의 사업 절로. 효성, 강원랜드, HD현대중공업 등은 시가총액이 비어 작성 순서가 밀렸던 것, 200종목 재실행.
- p5y 없음 498건 중 486건은 상장 5년 미만, 12건은 분할 미조정 월. 거래정지(10거래일 거래량 0) 2종목(050110, 355390)은 기존 규칙대로 제외.
- 12/25 05:24 전체 갱신(run 51661067610): 주식 총수 재조회 1,226곳 등 정상, DART 한도 문제 없음. 06:36 라이브: 시총 없음 0(어제 210), 미래에셋증권 567,085,734주, 두산 16,193,835주, KCC 8,886,471주, p5y 80.5%, stt 91.4%, epst 58.5%, 30% 초과 등락 0, 목표가 5배 초과 0.
- 12/25 07시 4차 QA(커밋 f541be9fe): P/E를 Finviz 정의(현재가 / EPS (ttm), EPS는 최근 4개 분기 기본주당이익 합)로 통일, 불일치 691건에서 0건. 매출총이익률은 매출총이익을 적은 회사만(FnGuide, 네이버 방식), 영업비용 한 줄 회사의 -438,151% 제거, 500% 초과는 1건(348080, 보고된 매출총이익 그대로). 최근 보고서 뒤 상장한 신규 스팩은 P/B 비움(0205H0, 0127E0, 0222E0). 스팩 P/E는 네이버(0131D0 PER 85.26배)와 Finviz처럼 표시 유지. 사업 개요 200종목 실행 완료, 스크리너 종목 중 사업 개요 없음 10.
- 12/25 07:18 4차 QA 후속(커밋 080171cc2, 67126839a): 달러, 위안, 엔으로 보고하는 23개사(두산밥캣, 아남전자, 잉글우드랩, 중국 기업 등)의 전체 재무제표를 원으로 환산(stmtlib.RATE, market.json 환율). 두산밥캣 P/E 13,315에서 9.99(네이버 9.13). EPS 없으면 P/E 없음(LG 등 25종목 정리). 계산한 TTM EPS가 네이버 EPS와 3배 넘게 다르면 네이버 EPS(에코프로비엠 6원에서 111원, 스팩 0096D0 0.2원에서 28원, P/E 71.25로 네이버와 같음). 네이버 PER과 3배 넘게 다른 종목 0/1,490, P/E 5,000 초과 0. 사업 개요: 리포트 PDF를 못 받은 종목도 사업보고서로(APS이노베이션, 하이즈에어로, 프로티아), 20종목 실행.

## 2026-12-25 08:30 KST 번역 경로 DeepL → Gemini → Workers AI
- trlib.py 신설: DeepL(월 90%까지, 456 등 오류 시 즉시 전환) → Gemini 무료 티어 REST(gemini-flash-lite-latest, 404면 gemini-flash-latest, 4.5초 간격, 일일 한도면 중단). 금융 용어집 프롬프트, JSON 배열 스키마, 개수 불일치 시 반으로 나눠 재시도, 한글 남은 결과 버림.
- build_i18n, fetch_news, fetch_etf, fetch_biz, fetch_extras가 모두 trlib 사용. 워크플로 5개에 GEMINI_API_KEY 비밀값, GEMINI_MODEL 변수 추가.
- 워커 dart-pdf-worker.js: DeepL → Gemini(GEMINI_KEY) → Workers AI(AI 바인딩). 제목별 번역 30일 캐시(SHA-1 키), DeepL 456/403/429면 1시간, Gemini 429면 1분 건너뜀. 일부만 번역되면 1분 캐시 후 재시도. 배포는 Cloudflare 대시보드에서 수동.
- DeepL 사용량 기록: 12/24 02:54Z 701,118 → 10:54Z 706,222 → 17:55Z 838,560 → 23:10Z 855,451. 급증 원인은 ETF 설명 백필(실행당 150개, 약 55,000자, 12/24 2회 실행). 남은 ETF 설명 154개(57,527자), 다음 ETF 실행에서 끝남. 그 외 소비는 하루 2만~6만 자 수준.

## 2026-12-25 일일 성장 업무

- 해외 실제 이용자(GA4, 12/24 하루): 1명 (Melbourne, google/organic, 랜딩 /stock/004920/, 참여 28초). 전일(12/23) 3명, 44초. 제외: (not set) 3, The Dalles 2(/stock/332570/), Council Bluffs 1(모두 비참여 0~2초), Tyvriv(우크라이나, 비참여 2초).
- 28일(11/27~12/24) 해외 실제 이용자 16명(참여 세션 기준, Springfield, Fort Worth, Lulea, Prineville, Forest City, Groningen, Columbus, Tucson, (not set), 데이터센터 도시 제외).
- 한국(12/24): 5명(Busan 2, Seoul 2, Gimpo 1), 참여 세션 2. pricing.html?internal=0 랜딩 2건은 운영자 점검으로 보임. Seoul gemini.google.com 1(비참여).
- Search Console(12/23 확정, 하루): 클릭 2, 노출 1,004, CTR 0.2%, 순위 10.3 (12/22: 클릭 8, 노출 1,010, 순위 10.3). 해외 노출 919, 해외 클릭 2(일본, 호주). 미국 노출 301, 인도 76. 노출 발생 페이지 565개. 28일(11/28~12/23): 클릭 18, 노출 3.98천, CTR 0.5%, 순위 11.2.
- 주목 검색어(12/23): koos group 순위 4.4, kospi samsung 10.6, krx: 005930 28.3, krx 005930 40.0, krx: 373220 11.0, kosdaq: 402030 10.6, hanwha aerospace 4.2, smec holdings 6.0, 128660(숫자만) 노출 20 순위 9.4. KRX:코드 형식 검색어는 순위가 낮음.
- 색인: 생성 2.54천(전 1.41천), 미생성 75(발견됨 미색인 56, 크롤링됨 미색인 13, 대체 페이지 5, 리디렉션 1, 5xx 0).
- 벤치마크: Finviz AMD 종목 페이지 Profile은 Advanced Micro Devices, Inc. engages in the semiconductor business. 처럼 회사를 직접 서술(출처 언급 없음, 12px/16px IBM Plex Sans, #c3c6d0). StockAnalysis CITECH(KRX:004920) 페이지는 title, h1, meta description 모두 KRX:004920 표기.
- 발견: 우리 사업 개요 영문에 The source says, The source does not state 같은 출처 서술 문장이 1,740개 종목 페이지에 있음(DART 기반 1,924종목, KIRS 1,071종목).
- 한 일: build_stocks.py tidy_en. 출처가 무엇을 적지 않았는지만 말하는 문장 삭제, DART 사업보고서 기반은 The source says that 같은 머리말만 떼어 회사 직접 서술로(블록 아래 출처 표기는 유지). KIRS 리포트 기반은 리포트 견해일 수 있어 머리말 유지, 전망(The report expects)은 그대로. fetch_ir.py 프롬프트에 규칙 9(출처 서술 금지, 제59기 같은 한글 기수 금지) 추가. 종목 페이지 1,9xx개 갱신.
- 제안(미실행): 1) 종목 페이지 meta description 앞부분에 KRX:004920 표기 추가(title은 유지) 2) 사업 개요의 과도한 자릿수(KRW 41.449801bn)를 소수 첫째 자리로 단위 환산만(원문 숫자 동일) 3) 노출은 많은데 순위 15위 밖인 /stock/005930/(노출 38, 16.1), /stock/352820/(16.8)에 Finviz처럼 동종 종목 링크 외 업종 페이지(groups) 링크와 이동 경로 보강 점검.

## 2026-12-25 13:25 KST CRIT 094800 맵스리얼티 시세 교정과 재발 방지
- 원인: Yahoo 12/24 일봉 종가만 11,731.53 (고가 7,170 초과). 시가총액 6,591억 / 깨진 가격으로 주식 수 56,181,929가 나옴 (리츠라 DART 주식 총수 없음).
- 가드 bad_bars(): 최근 60개 봉에서 원화 종가 소수점, 종가가 고가 저가 밖, 또는 마지막 봉 등락 30.5% 초과면 네이버 일봉으로 대체. 네이버도 이상하면 직전 공개 행 유지(직전 행이 |chg| 30.5% 초과면 유지 안 함). 거래정지 종목은 기존 정지 처리 유지.
- 첫 실행에서 14종목이 네이버 일봉으로 대체됨 (Yahoo 수정주가 소수점 포함). 주식 수 점검 기준 3배 → 2.5배.
- 등락률 기준: 네이버 통합 정보 lastClosePrice(전일, 거래소 기준가)를 naver_stock.json lc로 저장, 같은 거래일이면 chg, prev, gap에 사용. 094800 12/24는 전일 종가 7,240, 기준가 7,100, 공식 0.00%.
- 결과: 094800 price 7,100 prev 7,100 chg 0.00 시가 7,170 고가 7,170 저가 6,970 52주 8,190/4,900 mcap 6,591억. 소수점 가격 0, |chg|>30 0, mcap≠price×shs 0.
- 남은 점: 094800 shs 92,830,986은 네이버 시가총액(억 반올림)/가격 추정. 실제 상장주식수 92,834,331과 0.004% 차이.

## 2026-12-26 일일 성장 업무

- 해외 실제 이용자(GA4, 12/25 하루): 1명 (Chuo City 일본, block.sse.cisco.com 리퍼럴(회사 보안 게이트웨이), 랜딩 /stock/005930, 참여 5초). 전일(12/24) 1명(Melbourne, 28초). 제외: Glenview 3, Council Bluffs 1, Wickliffe 1(미국, 모두 비참여 0초), Hyderabad 1(비참여 2초). google/organic 세션 0.
- 28일(11/28~12/25) 해외 참여 세션 약 30건(도시별 참여 세션 합, 한국과 (not set), Council Bluffs, Ashburn, Boardman, The Dalles 제외): Springfield 6, Seattle 2, 그 외 Sydney, Turku, Chennai, Toronto, Melbourne 등 1건씩. 28일 소스(한국 포함): direct 192, ig 40, google/organic 17(참여 12, 평균 45초).
- 한국(12/25): 활성 3명, 참여 세션 4(Daejeon 1분 43초, Ulsan 58초, Pyeongtaek chatgpt.com 1초).
- Search Console(12/24, 최신일): 클릭 0, 노출 143, 순위 13.9, 노출 페이지 105 (12/23: 클릭 2, 노출 1,004, 순위 10.3, 565페이지). 해외 노출 134(미국 34, 인도 11, 캐나다 8). 최신일이라 집계 미완 가능성, 내일 재확인. 28일: 클릭 18, 노출 4.13천, CTR 0.4%, 순위 11.3.
- 검색어(12/24): kosdaq: 402030 순위 10.5, hybe stock 58.7, sk square stock 49.5, krx: 005935 34.5, samsung forward pe 1.0. site:30596.hos.999120.net 검색어 2회(우리 콘텐츠 복제 사이트 여부 미확인).
- 색인: 생성 2.54천, 미생성 75(발견됨 56, 크롤링됨 13, 대체 5, 리디렉션 1), 전일과 같음(보고서 미갱신).
- 벤치마크: Finviz AMD 종목 페이지 Peers 줄은 동종 10종목(INTC, NVDA, AVGO ...)이 HTML에 바로 링크로 있고, Held by 줄도 같은 방식. title은 AMD - Advanced Micro Devices Inc Stock Price and Quote, meta description은 일반 문구.
- 발견: 우리 종목 페이지 Peers 줄은 stock.js가 그려서 정적 HTML에는 동종 종목 링크가 0개(3,771개 페이지 전부). 크롤러 첫 단계와 스크립트 실패 시 내부 링크 없음.
- 한 일: build_stocks.py가 Peers 링크를 HTML에 직접 기록(JS와 같은 마크업, hover 상자 속성 포함), 동종 없으면 줄 숨김. stock.js는 이미 있으면 건너뜀, v=11. 2,557개 페이지 갱신(동시에 12/25 23:14 gov.json 갱신분이 반영되어 Governance 섹션이 생긴 페이지 있음).
- 제안(미실행): 1) 종목 페이지 스냅숏 정적 값(EV, Income, Sales 등 - 표시) 빌드 때 채우기(12/22 제안 재요청, Finviz는 모두 HTML) 2) hybe stock(58.7), sk square stock(49.5)처럼 회사명 + stock 검색어 순위가 낮은 종목은 title 앞부분을 Finviz처럼 회사명 Stock Price and Quote 순으로 유지하되 h1을 코드 대신 회사명 포함으로 검토 3) 12/24 노출 급감이 확정 데이터에서도 유지되면 사이트맵 lastmod와 URL 검사로 원인 점검.

## 2026-12-26 수출통계 1단계 프로브 (probe.yml, DATA_GO_KR_KEY, 호출 21회)
- A 10일 잠정: 2016-01~2026-12(12월은 1~20일까지), 10년 초과 99, 2015 0건, 누적 단조성 위반 0, 품목 순서는 B1 성질 코드 합과 100.0% 일치로 확인.
- B1 성질별: 2010년부터 가용, 5자리 코드 150~152개(값 없는 코드는 행 없음), 1년 초과 99. 10대 품목 성질 코드 확정(반도체 44301~44308, 철강제품은 중분류 나 전체 42101~42B01 등). B1 전 코드 합 = A 월간 = C 총계 100.00%.
- B2 품목별: 2010 가용, numOfRows 무시, 총계 행 = 접두 합계, 8524는 2020년 0건(HS 개정 단절). C는 진행 중인 달(2026-12)도 값을 줌: 쓰지 않음.

## 2026-12-26 19:00 KST 수출통계 1단계 배포 (/exports.html, /ko/exports.html)
- fetch_exports.py + exports_taxonomy.json(15개 업종, 성질 코드 배열) + ops/exports_check.py + exports.yml(10:10, 16:10 KST, pull --rebase --autostash).
- backfill 호출 36회: A 2016-01~2026-12(1~20일) 4,345행, 업종 월별 2010-01~2026-11 3,248행, 확정월 131개월 A 월간 = B1 합 = C 총계 (차 1,000달러 이하), CRIT 0, WARN 15(반도체, 컴퓨터 주변기기 YoY 200% 초과 등 기저효과).
- 메뉴 Groups 뒤 Exports/수출, 사이트맵, 스모크 테스트 추가. 종목 페이지 메뉴는 i18n 푸시 복구 뒤 반영됨.

## 2026-12-26 21:00 KST 종목별 수출 추적 (/exports.html 첫 탭)
- 사용자 요청: 업종 수출이 아니라 koreaexportdata.com 같은 기업별 수출 추적. 그 사이트도 기업 신고값이 아니라 관세청 시군구별 품목별 통계로 만든 추정치(안내문 확인). 값은 긁지 않음.
- 원자료 API: data.go.kr 15134343 (apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs, HsSgn 6자리, sidoCd 필수, 1년 이하). 우리 키로 403 코드 30 등록되지 않은 서비스키: 활용신청 필요(사용자 작업, 개발계정 자동승인). 승인 후 probe.yml(ops/probe_sgg.py)로 바로 확인. 2026-07부터 인천, 전남광주 시군구 코드 변경 주의.
- 먼저 한 것: 전국 HS 품목 수출(품목별 API)과 DART 분기 매출을 맞댐. exports_companies.json(37개 품목, 87종목, 사업보고서나 사업 개요에 품목이 있는지 확인), fetch_exports.py fetch_hs, build_export_co.py. 공개 기준은 값을 보기 전에 정함: 분기 매출 상관 0.7 이상, 증가율 상관 0.5 이상, 8개 분기 이상. 87종목 중 20종목 통과(SK하이닉스 1.00, 삼성전자 0.99, 삼양식품 0.98, 코스맥스 0.97). 기간이 11개 분기로 짧음.
- 화면 문구: 수출액은 전국 합계이고 그 기업만의 수출액이 아니라고 표 위와 정의에 표시.
- 품목별(HS) 탭 추가(메모리, 화장품, 라면, 리튬이온, 유입식 변압기, 2010년부터). 표를 HTML에 미리 넣음. 월 선택 시 주소가 홈으로 바뀌던 오류(base href) 수정.
- ETF 페이지 1,206개의 Peers도 HTML 링크로 바꿈 (오전 작업에서 빠져 있던 부분). 홈 차트 현재가 표시 끝자리 잘림 수정(1332.78).
- 사용자 지시: 홈의 환율, 금리 차트를 지수 차트로 바꾸자는 제안은 다시 하지 말 것.
- 이번 주(12/21~12/26) GA4 해외 실제 이용자, 데이터센터 도시와 12초 이하 제외: Turku, Chennai, Kuala Lumpur, Wroclaw, Jakarta, Melbourne, Casablanca, Springfield, Seattle 9명. Springfield는 28일간 6명이 비슷한 13초대라 봇일 수 있음.

## 2026-12-27 i18n 푸시 복구, SEO와 LLM 유입
- i18n.yml: page_lastmod.json 함께 커밋, pull --rebase --autostash -X theirs, 실패 시 job 실패. 복구 확인: run 52069375265 PUSHED 1, b5ec008 푸시, IndexNow 79건 200.
- 종목 페이지: title을 회사명 Stock Price and Quote (거래소:코드)로, h1에 코드와 회사명, 한글명. 정적 HTML에 재무 기반 스냅숏 값(EV, EV/EBITDA, Sales, Income, 마진, 성장률, 보유 비율 등)과 손익계산서 연간 표. 가격 비율은 전일 종가 기준이라 장중에 다시 쓰이지 않음. 005930 스냅숏 빈칸은 장중 시세 항목만 남음.
- exports.html: Dataset JSON-LD(build_exports_ld.py, 출처, 기간, 단위, 배포 JSON)와 기준월 요약 문단. llms.txt 신설. robots.txt는 Allow: / 로 AI 봇 차단 없음 확인.
- GA4, GSC 12/27 수치는 이 세션에서 접속 경로가 없어 미반영.

## 2026-12-27 일일 성장 업무

- 해외 실제 이용자(GA4, 12/26 하루): 엄격 기준 0명. 참여 세션은 Hyderabad 1건(direct, 홈, 평균 9초, 12초 이하 direct라 제외). 전일(12/25) 1명(Chuo City 5초). 제외: Council Bluffs 1(비참여 0초). google/organic 0, chatgpt.com 3세션은 모두 Seoul.
- 28일(11/29~12/26, 한국 포함) 활성 233, 참여 세션 111. 소스: direct 204(참여 56), ig 41, google/organic 17(참여 12, 45초), aocr.org 12(스팸), chatgpt.com 4, gemini 3.
- 한국(12/26): Seoul 4, Busan 2, Gimpo 2, Suwon 2, Incheon 1, Daejeon 1 활성, 참여 세션 12. 스크리너(국문) 위주, Busan 1명 ig 25분.
- Search Console(12/25, 최신일): 클릭 1(인도, 홈), 노출 56, 순위 26.1, 노출 페이지 35. 12/24 확정: 클릭 0, 노출 143, 순위 13.9. 12/22~12/23 하루 1,000 수준에서 급감 2일째. 해외 노출 52(미국 15, 영국 12). 28일 기준 7일(12/19~12/25): 클릭 15, 노출 3.94천, 순위 11.2.
- 검색어(12/25): south korea steel index 59.5, finger stocks 73.2, hybe entertainment stocks 59.7, sk square stock 50.5, hyundai motor company stock symbol 1.0, hyundai stock 2.0. site:22250.mhos.999120.net 등 999120.net 하위 도메인 site: 검색에 우리 페이지 노출 계속(복제 사이트 여부 미확인).
- 색인: 생성 2.54천, 미생성 75(변동 없음).
- 벤치마크: Finviz AAPL 스냅숏 Earnings 칸 값 Nov 02 AMC(월 일 형식, 라벨 hover 상자 Earnings date, BMO/AMC 설명). StockAnalysis SK Square(KRX:402340) title SK Square (KRX:402340) Stock Price & Overview, h1 SK Square Co., Ltd. (KRX:402340), 하위 페이지 financials, forecast, statistics, dividend, history, company 8개로 검색어별 URL 분리, 동종 종목 링크 없음.
- 한 일: 종목 페이지 Earnings 칸이 2,557개 중 2,072개에서 - 였음. 원인은 영업(잠정)실적 공시만 보고, 공시가 많은 회사는 최근 60건에서 밀려남(삼성전자 등). 정기보고서(분기, 반기, 사업보고서 원본) 제출일을 보완하고 실적 일정(calendar.json) 분기 실적으로도 보완, 자회사 실적 공시와 기재정정 제외. 2,539종목 채움. 표시는 Finviz처럼 Oct 29 형식(stock.js v=12).
- 제안(미실행): 1) 노출 급감 원인 점검: 12/26 이후 확정치에서도 100 미만이면 GSC URL 검사로 /stock/000660/, /stock/005930/ 색인 상태와 Google 선택 표준 URL 확인 2) 999120.net 복제 여부 확인 후 복제면 표준 URL 자기 참조 유지와 스크레이퍼 차단 검토 3) 회사명 + stocks 복수형(hybe entertainment stocks, finger stocks) 순위 낮음: meta description 앞부분에 영문 별칭과 업종 명시.

## 2026-12-27 전체 점검 (사용자 요청)
- 점검 범위: 영문, 한국어판 주요 페이지 28개 로컬 렌더링(콘솔 오류, 빈 값, 404 요청), 실제 사이트 홈, 종목, 업종 페이지, Finviz 홈과 업종 화면 비교, GSC URL 검사.
- 수정 1 홈 Major News: 가장 최근 뉴스 날짜의 종목만 남겨서 주말에는 1종목(127120)만 표시. 최근 날짜순, 같은 날짜는 시가총액 순으로 17종목(Finviz와 같은 수).
- 수정 2 Peers: 사업 설명 유사도 기준을 넘는 회사만 써서 331개 종목이 동종 1개, 70개는 0개. 수동 지정(삼성전자, SK하이닉스는 서로 1개만)도 그 뒤를 채우지 않았음. 기준 이상 회사 뒤에 같은 업종 시가총액 가까운 순으로 10개까지(Finviz AMD, NVDA Peers는 10개). 10개 미만은 업종 종목 수가 적은 곳뿐.
- 수정 3 한국어판 h1이 영문 그대로(14개 페이지). 한국어 제목으로.
- 수정 4 상장폐지, 거래정지로 목록에서 빠진 옛 종목 페이지 9개(048550, 224060, 355390 등)가 색인 가능 상태로 남아 있었음. noindex.
- 확인만 함: SK하이닉스 TTM 매출 269조는 DART 3분기 보고서 누적 236.51조 + 2025 연간 97.15조 - 2025 3분기 누적 64.32조로 계산이 맞음. GSC URL 검사 /stock/000660/은 색인됨, 최근 크롤링 12/19. 노출 급감은 색인 탈락 때문은 아님.

## 2026-12-27 수출통계 2단계: 기업별 수출 추정 (시군구 x HS6)
- DART 사업장: fetch_biz_sites.py, 제조업 1,564곳 대상, 사업보고서 1,496곳 (생산설비 글 1,480, 본사 주소 1,496), DART 호출 3,100건. 시군구 코드표 build_exports_sgg.py (15134344, 19회).
- 수집: fetch_exports_company.py, (시도, HS6) 2,895쌍, 15134343 호출 5,641회 (run 52105570771). 앵커 854232 2026-10 시군구 합 34,327,936,000달러, 전국 대비 차 3,699달러.
- 결과: 986곳 (A 12, B 199, C 775), 제외 510곳. QA CRIT 0. 참고 80곳 회수 68곳.
- UI: /exports.html?v=firm 탭 "Company Estimates (Region) / 기업별 추정 (지역)", 종목 페이지 #exports 블록.

## 2026-12-28 사용자 지시 반영 (오전)
- VIP 스크리너를 일반 스크리너로 통합: 한국 전용 필터 8개는 Fundamental 탭(Finviz 소유 관련 필터 옆), 신호는 Signal 목록. vip.html, ko/vip.html은 조건을 유지해 screener.html로 이동(noindex, canonical). 메뉴, 사이트맵, llms.txt, 요금제 문구 정리. Watchlist와 Portfolio는 Finviz 메뉴에도 둘 다 있어 유지.
- 수출 데이터베이스: DART 분기 매출 2015Q4~(rev3 캐시, backfill_rev.py, 호출 200회), 품목 수출 2010-01~(관세청 B2 전체 다시 받기 733회). 종목별 수출 추적 분기 47개, 공개 기준(상관 0.7, 증가율 상관 0.5, 8분기)은 그대로 두고 공개 28종목(전 20). 2024년 분기 매출 YoY 빈칸 해소.
- 수출 페이지 By Company 탭 검색창(기업명, 종목코드, 품목, HS, ?q= 유지). 없으면 Company Estimates 검색으로 안내.
- 로그인, 결제 간소화: Google One Tap과 자동 재로그인, 세션 180일, Paddle 한 페이지 결제. 로그인 없이 결제(guestCheckout)는 ks-api 워커 재배포 뒤 켜야 함(사용자 작업, 워커가 결제 이메일로 구독을 보관했다가 같은 이메일 구글 로그인 때 연결).
- 공급계약 데이터베이스(fetch_contracts.py, contracts.yml 매일): 단일판매ㆍ공급계약 체결, 해지 공시 2016년부터. 목록 22,000건(2021Q4 이후)까지, 본문은 최신부터 하루 3,500호출. 기재정정은 원 계약에 합쳐 최신 금액과 최초 금액, 해지는 원 계약에 표시. 종목 페이지 Contracts 표와 탭, 스크리너 Supply Contracts 90 Days 필터와 New Supply Contract 신호.
- 나라장터(조달청) 낙찰, 계약 API는 우리 키로 403 코드 30(활용신청 필요, 사용자 작업).
- 경쟁 서비스: 국내 유료 데이터 서비스의 공급계약 구조화 여부는 확인하지 못함.

## 2026-12-28 일일 성장 업무
- 해외 실제 이용자(GA4, 12/27 하루): 0명. 해외 활성 6명(미국 Glenview 3, Council Bluffs 2, New York 1) 모두 참여 세션 0, 참여 0초로 봇 판단. 전일(12/26) 0명(엄격 기준). 12/27 소스는 전부 direct(27세션), google/organic 0.
- 28일(11/30~12/27): 전체 활성 215, 한국 60, 해외 활성 155 중 참여 세션 25(미국 98명 중 참여 8, 평균 2초).
- 한국(12/27): 활성 12, 참여 세션 14, 평균 참여 2분 30초(Suwon 2명 9분 59초).
- Search Console: 12/27(잠정) 클릭 0, 노출 14, 순위 33.0. 12/26 클릭 0, 노출 24, 순위 20.0. 12/18 이전도 하루 23 수준이라 12/19~12/23(666~1,010)은 일시 급증이었고 기준선으로 돌아온 모양. 28일 클릭 19, 노출 4.22천, 순위 11.6. 12/26~27 해외 노출 미국 20(순위 31.9).
- 검색어: cube entertainment stock 46.0, aribio stock 51.0, sm entertainment stock 40.0, abl bio stock 58.0, lg chem stock 68.0, cj cheiljedang stock 51.0, stock ticker for samsung 1.0, samsung share price 2.0.
- 색인: 생성 2.55천(+10), 미생성 1.28천(전 75). 대부분 발견됨-현재 색인 미생성 1,264. 12/24 이후 ETF 페이지 약 1,200개(/stock/<ETF코드>/)가 사이트맵에 추가된 영향으로 보임(사이트맵 /stock/ 3,763개).
- 벤치마크: Finviz SPY(ETF) 종목 페이지. title SPY - SPDR S&P 500 ETF Trust Stock Price and Quote, canonical /stock?t=SPY, Peers 줄과 Held by 줄, 스냅숏(Category, Sponsor, Index, Expense, AUM, NAV/sh, Flows% 등), Top Holdings 표 각 종목명이 /stock?t=AAPL 내부 링크, 표 열은 Name, % Holdings, Sector. 우리 ETF 페이지는 Peers, Top 10 Holdings 내부 링크, Flows 모두 이미 있음.
- 한 일: 영문 종목 페이지 뉴스 출처명 중 한글 그대로 표시되던 언론사 23곳을 영문명으로(fv.js ORG). 상위 39종목 표본 760건 중 148건(19%)이 한글 출처(더팩트 28, 디지털데일리 24, 한경비즈니스 14, 비즈워치 14 등). 시대신문, 여성신문은 공식 영문명을 확인하지 못해 그대로 둠.
- 제안(미실행): 1) 엔터, 바이오 종목 영문 검색어(cube entertainment stock 46위, aribio stock 51위) 대응: 종목 페이지 title을 Finviz처럼 고정하되 h1 아래 Profile 첫 문장에 영문 통칭(Cube Entertainment, AriBio)을 확실히 노출 2) ETF 신규 페이지 1,200개 크롤링 우선순위: 사이트맵을 stock, etf로 나누고 lastmod 정확히, 상위 AUM ETF만 먼저 제출 3) stock ticker for samsung, samsung share price처럼 1~2위인데 클릭 0인 검색어: 홈과 005930 meta description에 티커와 현재가 문구.
- 실행(12/28 오후): 0158J0 제논 신규상장 CRIT 수정. 네이버 일일 파일에 없는 시세 있는 종목은 빌드 때 네이버 통합 정보로 시가총액과 기준가를 바로 받음, 상장일은 일봉 첫 거래일. 결과 prev 22,850, chg 29.98%, 시총 4,127억, 주식 수 13,895,623(네이버 시총 억 반올림 추정, 실제 13,896,900), ipo 2026-12-24. mcap, shs 빈 종목 0.
- 실행: 제안 1) 프로필 첫 문장을 영문 회사명으로 시작(834곳이 The company 등으로 시작했음) 2) 사이트맵을 색인 + pages 18, stocks 2,558, etf 1,206(순자산 순, 상위 200 우선순위 0.6)으로 분리, IndexNow --all도 하위 사이트맵을 읽게 3) 종목 페이지 설명문을 티커와 전일 종가로 시작, 홈 설명문에 005930, 000660 티커.

## 2026-12-29 GA4 12/28 분석 후속
- /stock/273640/ 점검: 렌더 루프, 새로고침, 콘솔 오류 없음(로컬 재현). 같은 URL 5pv는 페이지 안 탭(Overview, Financials, News, Profile) 클릭이 해시(#statements 등) 이동이라 GA4 향상된 측정의 기록 변경 page_view로 같은 경로에 잡힌 것. 버그 아님.
- 종목 페이지 한국어 링크: href="ko/"(base 태그 기준 /ko/ 홈)였음. 종목 페이지에는 한국어판이 없어 /ko/screener.html?t=<코드>(rel=nofollow)로 바꿈. 모든 페이지 언어 링크를 /ko/ 절대 경로로.
- 봇 분리: GA config에 자동화 브라우저(navigator.webdriver, HeadlessChrome, bot, crawl, spider 등)면 traffic_type=bot. GA4 관리 > 데이터 필터에 traffic_type 값 bot 필터를 추가하면 보고서에서 빠짐(피클 작업).
- 리포트 기준(앞으로): 실제 이용자 = 참여 세션 있음. 제외: 참여 0초이면서 direct 1pv, 데이터센터 도시(Council Bluffs, The Dalles, Glenview, Ashburn, Boardman, Santa Clara 0초 세션, London 0초 직행), aocr.org 등 스팸 리퍼럴.
- 사이트 단에서 막기: GitHub Pages라 서버 차단 불가. Cloudflare가 DNS 전용이라 프록시를 켜고 무료 Bot Fight Mode를 쓰면 데이터센터 봇을 막을 수 있음(결제 없음, 설정 변경은 화진 님 결정).
- 링크 점검: 주요 페이지와 한국어판, 종목 표본 4곳의 정적 내부 링크 404 없음.

## 2026-12-29 AI 티 제거 (0순위), Finviz 대조, 1~2번 실행
Before -> After
- 종목 재무표 각주: values in Billions, KRW. Source: DART, consolidated statements -> Values in KRW billions. Consolidated financial statements. (2,024쪽)
- 프로필 소제목: What the Report Highlights -> Highlights
- 프로필 본문: the source says, according to the report, the report expects 등이 든 문단 약 1.9만 개 -> 출처 언급 없이 사실만 (Claude Haiku로 문단 단위 재작성, 숫자가 하나라도 바뀌면 원문 유지, fix_profile_style.py, style.yml). 예: net profit of KRW 0.8bn according to the source -> net profit of KRW 0.8bn / The report expects 2H23 results to improve -> 2H23 results are expected to improve
- humanizer 규칙(Wikipedia Signs of AI writing): delve, leverage, underscore, robust, showcase, pivotal, landscape, serves as, stands as, not just X but Y 등이 몰린 문단도 같은 단계에서 고침
- 수출 페이지: Source: Korea Customs Service trade statistics through data.go.kr ... Figures are shown as published, without estimates or adjustments. + For information only... 면책 문단 -> Data: Korea Customs Service via data.go.kr (데이터셋 링크). 면책 문단 삭제
- 기업별 추정 배너: Company export estimates: ... These are estimates, not a company's confirmed exports. -> Estimated from Korea Customs Service exports by district and HS code, matched to the plant locations and products in each company's DART filings. Not company reported.
- 종목 페이지 수출 블록 제목: Export Estimate (Korea Customs Service, by plant region) -> Export Estimate
- ETF 설명: 번역문에 그대로 보이던 <br> 표시 2,024곳, Please note that ... -> 제거
- 꼬리말: Korea Exchange prices are delayed. Filings from DART, the Financial Supervisory Service disclosure system. -> Korea Exchange quotes delayed. Filings from DART. (Finviz: Stock quotes delayed by 1 minute.)
- 홈 Elite 문구: Unlock ten years of DART financial statements, full small cap notes, ... an ad-free experience, all in one place. -> Ten years of DART financial statements, saved screens and watchlists, CSV export and no ads.
- 관심종목, 포트폴리오 빈 화면: Track and analyze your favorite Korean stocks and ETFs in one place. -> No watchlist yet. Add Korean stocks and ETFs to follow them here.
- 요금제: Elite subscriptions open shortly. The whole site stays free until then. (중복 안내) -> Launching soon.
- 법적 필수 표기로 남김: 관세청 자료(공공누리 제1유형 출처표시) 한 줄 Data: Korea Customs Service, 꼬리말 지연 시세 한 줄.
- 1번: 시총 상위 100 제목 Samsung Electronics (005930.KS) Stock Price and Quote, 설명문에 원화와 달러 주가, 시총 (ae0b0f2b5)
- 2번: /list/ 영문 목록 16개 (반도체, 배터리, 방산, 조선, 바이오, 제약, 의료기기, 뷰티, 엔터, 게임, 자동차, 철강, 화학, 디스플레이, 은행, 수출 상위) (0958ed6fc)
- 5번 999120.net: 하위 도메인이 robots.txt 응답도 없어 내용을 열어 보지 못함. 우리 페이지는 모두 자기 참조 canonical이 있어 복제본이 있어도 원본 판단은 우리 쪽. 다음 GSC 점검에서 링크 보고서로 다시 확인.

## 2026-12-29 1차 3번: 수출 발표 요약 페이지, 기업별 수출 추정 오매칭 수정

- 새 페이지 /exports-report/ (최신)와 /exports-report/<연-월-구간>/ (보관). 관세청 10일 단위 발표(1일, 11일, 21일 무렵) 뒤 exports.yml과 i18n.yml에서 다시 만듦.
  - 내용: 품목별 수출, 전년 같은 구간, 전년 대비, 비중. 품목마다 기업별 추정 수출이 큰 상장사 5곳(A, B 등급, 주력 HS가 그 품목인 회사만).
  - 공유용 한 줄 요약과 주소: docs/exports-report/latest.txt. 외부 게시는 하지 않음.
  - 예: Korea exports December 1 to 20, 2026: $78.9B, +83.5% y/y. Computer peripherals +382.2%. Customs data and the KRX stocks most exposed: https://koreanstocks.net/exports-report/2026-12-20/
  - sitemap-pages, llms.txt, exports.html 기준월 요약에 링크.
- 페이지를 만들다 기업별 수출 추정의 품목 오매칭을 찾음 (화면에 이미 나가던 값):
  - 선진, 팜스코(사료) → 자동차 부품. 사업 개요의 제동 한 단어.
  - 텔레칩스, 레이저옵텍 → 승용차. 본문의 완성차, 자동차 제조 한 번.
  - 피제이메탈, 제일연마 → 선박. 제품 표의 구체적용도 칸(자동차, 선박의 연마작업 등).
  - LG디스플레이 → 광학 필름, PCB. 패널 규칙이 Display 패널, TFT-LCD를 못 잡음.
  - 인텔리안테크 → 통신 장비(본문의 기지국 한 번). 위성 안테나가 맞음.
- 수정: 규칙은 제품 표에 한 번 나오거나 사업 개요 본문에 두 번 이상 나올 때만 인정. 선박 규칙은 건조, 조선소, 운반선 등으로 좁힘. 패널 규칙에 Display 패널, TFT-LCD. 위성 안테나 규칙(852910) 추가.
  - 기존 996곳 중 73곳이 매칭 없음으로 빠지고 166곳에서 곁가지 품목이 빠짐(삼성SDI 디스플레이 패널, KCC 선박, 코아시아 승용차 등).
  - 기업별 수집을 force로 다시 돌려 반영.

## 2026-12-29 Finviz 대조 감사 (빈 값, 문장부호)

- 렌더링 본문 점검(종목 0158J0, 005930, 스크리너, 수출, 리스트, ETF, 내부자): N/A, NaN, undefined, null, TBD, 이중 따옴표 0건.
- 빈 값 표기는 Finviz처럼 하이픈(-) 유지.
- 고친 것 (e51ac5e6c):
  - 종목, ETF 페이지 번역 설명의 em dash 567개 페이지.
  - Before: the benchmark index—the KAP 27-12 Financial Bond Total Return Index
  - After: the benchmark index, the KAP 27-12 Financial Bond Total Return Index
  - 숫자 사이는 하이픈으로 바꿈.
- 그대로 둔 것:
  - 회사 공식 영문명의 가운뎃점(Dongyang S·TEC).
  - 애널리스트 요약의 PER N/A(원문 수치 표기).
- 한계: Finviz 종목 페이지(quote.ashx)는 이번에도 가져오지 못함(client_error). 라벨 대조는 이전에 잰 Finviz 홈과 기존 클론 기준.

## 2026-12-29 프로필 문체 정리 캐시 깨짐 복구, 수출 추정 재수집 결과

- 문체 정리 실행 52398656280은 1,200/1,586 묶음에서 멈춤 (RuntimeError: dictionary changed size during iteration).
  - 원인: 스레드가 cache를 바꾸는 중에 중간 저장을 함.
  - 결과: 잘린 profile_style.json이 커밋됨(23b2b4c5d). 그 뒤 빌드는 고친 문단 없이 원문으로 나감.
- 복구: 잘린 파일에서 온전한 5,347쌍을 살려 다시 씀.
- 재발 방지:
  - 저장은 잠금 아래 스냅샷을 떠서 임시 파일에 쓴 뒤 교체.
  - 워크플로는 JSON이 깨졌으면 커밋하지 않음.
- 기업별 수출 추정 force 재수집(52401170634) 결과:
  - 903곳(A 18, B 200, C 685), CRIT 0.
  - 선진, 팜스코, 텔레칩스, 레이저옵텍, 피제이메탈, 제일연마: 빠짐.
  - LG디스플레이: Display panels, 12개월 44.4억 달러.
  - 인텔리안테크: Satellite antennas.
- 남은 의심: 한세예스24홀딩스 Auto parts.
  - 자회사 한세모빌리티의 자동차 부품은 맞음.
  - 다만 사업장이 서울 강남구(본사)로 잡혀 강남구 셀 전체가 붙음.
  - DART 사업장 표 재추출 때 본사 주소만 잡힌 경우를 제외할 예정.

## 2026-12-29 문체 정리 재실행 결과

- 실행 52411431188: 성공. 고친 문단 표 18,308개(humanizer 규칙으로 본 원문 13,761개). 캐시 JSON 정상.
- 남은 출처 표현은 종목 페이지 618곳. 대부분 연혁(Milestones)과 매출 구성 제목(Revenue Mix, ... the source)으로, 문체 정리 대상 필드에 없었음.
  - 예: Launched ... in March 2024, according to the report.
- 수정: 대상 필드에 milestones와 segments를 넣고 한 번 더 실행.

## 2026-12-29 1차 4번: 상위 200 종목 하위 주소, 영어판에 남은 한글 정리

- 시가총액 상위 200 종목에 하위 주소를 만듦.
  - /stock/<코드>/financials/ (199곳): 연간 손익계산서(TTM 포함), 대차대조표, 현금흐름표. 10억 원 단위, 공시 계정만.
  - /stock/<코드>/exports/ (75곳): 기업별 수출 추정.
  - /stock/<코드>/contracts/ (75곳): 공급계약 전부. 시세 페이지에는 15건까지만 나옴.
- 각 페이지: 자기 주소를 canonical로, BreadcrumbList, 시세와 형제 페이지 탭. 자료가 없으면 만들지 않고, 있던 것은 지움.
- 시세 페이지 해당 섹션에서 링크(Annual statements, Export estimate page, All N supply contracts). sitemap-stocks에 349개 추가.
- 영어판에 그대로 나가던 한글:
  - 수출 추정 사업장. Before: 수원시 경기도. After: Suwon, Gyeonggi (원문은 마우스오버).
  - 공급계약 계약명 1,049건, 상대방 544건.
    - Before: 계약명 칸에 공시 비고 원문(- 상기 2항의 계약금액은 USD ...), 상대방 테슬라(Tesla, Inc.).
    - After: Other sales and supply contracts, Tesla, Inc.
    - 번역 전에는 계약 구분(영문)과 괄호 안 영문명을 쓰고, 없으면 -.
- 번역이 밀린 원인: DeepL 월 한도를 다 썼고, Gemini는 첫 모델의 일일 한도에서 실행을 멈춤.
  - 무료 일일 한도는 모델마다 따로라서 다음 모델로 넘어가게 고침 (trlib). 새 계정이나 결제는 없음.

## 2026-12-29 일일 성장 업무
- 해외 실제 이용자(GA4, 12/28 하루): 1명 (Colima 멕시코, direct, /ko/screener.html 7pv, 참여 1분 00초). Xiamen 1명은 참여 세션이지만 참여 0초(/stock/273640/ 3pv)라 참고로만. 전일(12/27) 0명. 제외: London 8(비참여 0초), Council Bluffs 1, Santa Clara 1(비참여, /stock/273640/). google/organic 0.
- 28일(12/1~12/28): 전체 활성 222, 참여 세션 111 중 한국 84, 해외 27. 미국 97명 중 참여 8(평균 3초).
- 한국(12/28): 활성 10, 참여 세션 9, 평균 2분 50초. /ko/screener.html 위주.
- Search Console: 12/28 클릭 0, 노출 18, 순위 32.7(전부 해외, 미국 10). 12/27 클릭 0, 노출 30(전일 잠정 14에서 갱신), 순위 31.2. 28일(12/1~12/28) 클릭 18, 노출 4.2천, CTR 0.4%, 순위 11.7.
- 검색어(12/28): krx: 016360 30.0, nongshim stock 35.0, kinx stock 41.0, jntc stock 49.0, jeju air stock 52.0, hybe corporation stock 53.0, hugel stock 54.0, samsung c&t stock 55.0.
- 색인: 생성 2.55천, 미생성 1.28천(발견됨 미색인 1,264, 대체 16, robots.txt 차단 3, 리디렉션 1). 사이트맵 마지막 읽음 12/25(분할 사이트맵 색인 이후 아직 안 읽음).
- 28일 노출 페이지에 삭제된 /guru.html(노출 53, 순위 29.4)과 /ko/dashboard.html?view=insider(클릭 2)가 남아 있음. 둘 다 홈과 내부자로 이동 처리돼 있음 확인.
- 벤치마크: Finviz NVDA 종목 페이지(/stock?t=NVDA). 머리말 분류 줄 Technology, Semiconductors, USA, Mega, NASD가 모두 스크리너 필터 링크(우리는 South Korea, Large가 링크 없는 글자). 뉴스 표 100행. 탭 Overview, Compare, Short Interest, Financials, Options, Filings, Dilution. title NVDA - NVIDIA Corp Stock Price and Quote, meta description은 일반 문구.
- 한 일: 종목 페이지 지배구조 표의 관계 칸에 한글이 그대로 6,218칸(타인 1,741, 없음 1,107 등) 나가던 것과 오역 935칸을 고침. 원인은 한 글자 키(자, 부, 모, 처)를 부분 일치로 써서 특수관계자, 공동보유자, 출자자가 Child, 모회사가 Mother, 숙부가 Father로 나옴. 한 글자 키는 정확히 같을 때만, 타인과 해당 없음류는 None, 상동은 윗줄 값, 못 옮긴 236칸은 -(원문 한글 노출 0). 2,540개 페이지 재빌드.
- 제안(미실행): 1) GSC에서 sitemap.xml 다시 제출(분할 뒤 미독) 2) 머리말 분류 줄 South Korea, Large를 Finviz처럼 스크리너 필터 링크로 3) 회사명 + stock 검색어 40~55위 종목(hugel, jeju air, nongshim, hybe)에 뉴스 없음 빈 칸 대신 최근 공시 목록을 뉴스 표 자리에 Finviz 뉴스 표 형식으로.

## 2026-12-29 문체 정리 3차 (milestones, segments)

- 실행 52422319939: 성공. 1,006문단 처리, 표 19,266개, JSON 정상.
- 출처 표현이 남은 종목 페이지: 618 → 262.
- 남은 원인: 다시 쓴 글에 출처 표현이 남거나 숫자가 바뀌어 버린 문단 824개가 처리 끝으로 표시돼 다시 시도되지 않았음.
  - 수정: 받아들인 문단만 끝으로 표시. 그 824개는 표시를 풀고 다시 실행.
- 재실행 52431443350: 824개 중 149개 받아들임. 출처 표현이 남은 종목 페이지 262 → 211.
- 남은 문단은 출처 없이 쓰면 숫자가 빠지거나 바뀌는 경우가 대부분. 숫자 보존 검사를 지키려고 원문을 유지함(정확도 우선).

## 2026-12-30 0순위: 부연 설명, 출처, 지연 안내 문구 전면 삭제, 영어판 한글 제거

화진 님 지시: 사이트에서 추가 정보, 부연 설명, 출처 문구를 전부 없앨 것.

- 지운 것 (원천 템플릿과 빌드 스크립트, 영문과 /ko/ 양쪽):
  - 꼬리말: Korea Exchange quotes delayed. Filings from DART. / 한국거래소 시세는 지연 시세입니다. 공시는 DART. (build_shell, 전 페이지)
  - 차트, 관심종목, 포트폴리오 하단 안내 (지연 시세, 브라우저 저장 안내)
  - 내부자(3곳), 실적, 배당 캘린더, 뉴스 하단 설명 문장
  - 요금제: Market data Delayed 행, 시세가 실시간인가요, 데이터 출처는 어디인가요 FAQ
  - 수출:
    - Definitions 패널 전체와 Data: Korea Customs Service via data.go.kr 줄
    - Estimated from... Not company reported 배너, 셀 공유 설명 배너
    - 종목별 탭의 nationwide 설명, 기준월 요약 문장(링크만 남김)
    - 등급 괄호 설명, 등급 근거 줄, 포착률 계산식
    - 사업장 표의 근거와 찾은 글 칸
  - 종목 페이지:
    - Values in KRW billions 줄. 단위는 표 머리 칸(KRW Billions)으로 옮김.
    - 수출 블록의 Estimated from... Not company reported, 셀 공유 설명, 등급 괄호 설명, of revenue, (head office address)
  - 하위 주소 재무 페이지의 Values in... filed with DART 줄
  - 수출 발표 요약 페이지의 Cumulative... Working day..., Company figures are estimates... 문장
  - 재무표 CSV 끝줄 Source: DART
- 법적 예외 없음: data.go.kr 관세청 API 이용허락범위가 제한 없음이라 출처 표시 의무가 없어 Data: 줄도 지움.
- 영어판 화면의 한글:
  - 종목과 ETF 페이지 15,826곳 → 0곳. lang=ko 회사명 표시와 마우스오버 원문은 유지.
  - 고친 예:
    - 출자 목적(경영참여 → Control, 단순투자 → Investment, 진출, 확장 → Business, 그 밖 → Other)
    - 직위(미등기임원 → Non-Registered Executive, 대표집행임원 → CEO, 본부장 → Division Head 등)
    - 프로필 괄호 풀이 (줄자) 삭제
    - 상장사 이름 → 영문명, 제46기 → 46th fiscal year, A사 → Company A
    - 공시 머리 [발행조건확정] → [Final Terms]
    - 그 밖의 고유명사 → 로마자
  - 공급계약: 계약명이 없는 공시에서 비고가 계약명으로 나가던 것을 계약 구분으로 바꿈.
    - 예: 삼성전자 테슬라 계약. Before: The recent revenue in item 2 is based on... After: Other sales and supply contracts
  - 수출 기업별 탭 사업장: 영문 지명(Suwon, Gyeonggi). exports_company.json에 sido_en, sgg_en 추가.
  - 내부자 페이지 12/29 신규 보고자 한글 이름: insider_all.json 갱신(17시대) 뒤 i18n이 아직 돌지 않아서임. i18n을 바로 실행해 반영.
- 제목: 모든 종목을 {Name} ({code}.KS/.KQ) Stock Price and Quote로 통일. Jejuair → Jeju Air (DART 영문명 보정).
- 사이트맵: sitemap-pages가 lists.json(빌드 순서상 한 주기 늦음) 대신 docs/list 디렉터리에서 직접 읽음. /list/ 75개 + 목록 첫 화면 = 76.
- 상위 200에서 빠진 종목의 하위 주소는 빌드 때 지움(064760 등).

## 2026-12-30 P0 3번 잔여

- ipo 누락(002410 범양건영, 083660 CSA 코스믹): 두 곳 다 Yahoo 월봉이 없음(정리매매 구간). 네이버 월봉 전체 기간으로 보충하게 고치고(4b72d6716) naver_stock 실행. 다음 스크리너 빌드부터 반영.
- 한세예스24홀딩스: 서울 주소는 찾은 글에 공장, 제조, 생산, 플랜트가 있을 때만 사업장으로 씀(강남구 본사 제외, 4b72d6716). 기업별 수출 force 재수집 실행.
- 출처 표현: 낱말 단위로 지우는 desource 추가.
  - 예: , according to the report / which the source describes as → described as / the report says that / (share as stated in the report)
  - 숫자 없는 출처 문장(The source does not state...)과 자료 품평 문장(a discrepancy in the source 등)은 문장째 지움.
  - 그 밖에는 숫자가 하나라도 바뀌면 원문 유지.
  - 결과: 211 → 69페이지.

## 2026-12-30 실이용자 묶음 (P0 1, 2와 P1, P2)

- P0-1 종목 머리말 분류 줄 링크 (0abeb992f):
  - South Korea → screener.html?f=geo_0
  - 시가총액 구간 → f=cap_N
  - 거래소 → f=exch_N
  - 구간은 Finviz처럼 달러 기준(Mega 200B, Large 10B, Mid 2B, Small 300M, Micro 50M). 원화 기준이던 Large, Mid 구분을 스크리너 필터와 같게 맞춤.
- P0-2 뉴스 빈 칸 (0abeb992f): 뉴스 표 자리에 최근 DART 공시 30건을 Finviz 뉴스 형식(날짜, 제목, (DART))으로 페이지 HTML에 넣음. 뉴스가 있으면 stock.js가 뉴스로 바꿈. 검색엔진도 읽음.
- P1-4 KRW, USD 전환: 종목 페이지 재무표와 하위 재무 페이지에 KRW | USD 단추.
  - 값 칸은 원 단위 값(data-k)을 담고, USD면 market.json의 USD/KRW로 백만 달러 표시.
  - 선택은 브라우저에 저장. 연간, 분기, YoY 전환으로 표를 다시 그려도 유지. EPS, 비율, 주식 수 행은 바꾸지 않음.
  - 확인: 삼성전자 TTM 매출 594,463.49 KRW Billions → 446,149.89 USD Millions (환율 1,332.43).
  - 스크리너 전체 전환은 다음 단계(진행).
- P1-5 US Access: 미국 ADR 상장 8종목(KB, SHG, WF, PKX, KEP, KT, SKM, LPL)의 Listing 칸에 NYSE 티커.
  - EWY 편입, 비중은 iShares 보유 종목 파일 수집이 필요해 보류.
  - 해외 브로커 거래 가능 여부는 확인 가능한 자료가 없어 넣지 않음(정확도 우선).
- P1-6 Compare: 종목 페이지에 Compare 탭과 표(Peers와 같은 종목 최대 8곳).
  - 칸: 시가총액($), P/E, P/B, ROE, 영업이익률, 매출 Y/Y, 배당수익률.
  - 가격이 들어가는 값은 전일 종가 기준이라 하루 한 번만 바뀜.
- P1-7 홈 칩: Value-up(KODEX Korea Value-up 구성), Buybacks, Export Surge(기업별 수출 B등급 전년 대비 순), New Contracts, Insider Buys, Insider Clusters, Upgrades, New Highs. 한국어판은 한글 표기.
- P2-8 RSS: docs/feed.xml(모든 페이지 head에 rel=alternate), 복사용 한 줄 초안 docs/feed-latest.txt. i18n 주기마다 갱신. 외부 게시 없음.
  - 항목: 최신 수출 발표 요약, 최근 7일 내부자 장내 매수(건수, 합계, 상위 10), 최근 7일 매출 대비 10% 이상 공급계약(상위 10).
- P2-9 Copy Table: Markdown 표 복사 단추(페이지 주소 포함). 재무표, Compare, 수출 발표 요약, 종목 목록 페이지에 넣음.
- 기타:
  - 지배구조 머리 periodic report, DART와 per DART 삭제. 수출 종목 목록 첫 문단의 추정 방법 설명 삭제. 재무표 빈 행 Not yet collected from DART... → No data.
  - 법인 이름 영문화: 국민은행 → Kookmin Bank, KB라이프생명 → KB Life Insurance (그룹명, 외래어, 업종 낱말 사전). 예전 Kook Min-eun-haeng처럼 사람 이름으로 잘못 읽던 것.

## 2026-12-30 0순위 확장: DART, 출처 문구 전수 삭제 (본문, 메타, 툴팁, 한글판)

- 종목 페이지:
  - 소개 하단 Written by koreanstocks from the business section of the latest DART annual report... 줄 삭제 (KIRS 출처 줄 포함)
  - Ownership and Governance ... periodic report, DART → 분기 표기만
  - 뉴스 표 공시 줄의 (DART) 삭제, Latest Filings (DART) → Latest Filings
  - 표 머리 DART, DART Filing → Filing (공시 원문 링크는 그대로)
  - 툴팁 삭제: Date of the change as reported to DART..., Contract amount as a share..., Contract amount in the DART filing...
  - meta description: from DART filings, financial statements from DART, supply contracts disclosed on DART 삭제
  - 빈 재무표 문구 DART has no annual financial statements... → No annual financial statements yet.
  - 프로필 본문: A DART filing → A filing, on/in/via DART 삭제
  - 출처 문장 정리 규칙 보강(report body, the cover gives 등)
- 문장 경계 버그 수정: 317c2a5a7에서 넣은 자료 품평 문장 삭제 규칙이 73.7 같은 소수점을 문장 끝으로 잘못 읽어 문장 일부만 지울 수 있었음. 소수점을 문장 끝으로 보지 않게 고치고 전 종목 다시 빌드. 종목 페이지는 빌드 때마다 원자료에서 다시 만들어지므로 이번 빌드로 모두 바로잡힘.
- 화면 공통:
  - 홈: Screen every KOSPI and KOSDAQ stock in English., Ten years of financial statements (한글판 10년치 재무제표)
  - 내부자 제목과 메타: Latest Insider Buying, ... reported to DART 삭제, 표 머리 DART Filing → Filing (한글 DART 공시 → 공시)
  - 캘린더 표 머리 DART → Filing / 공시, 메타 filed on DART 삭제
  - 요금제: DART financial statements → financial statements, DART 공시 기반 삭제
  - 스크리너 필터 설명: filed on DART, DART filings → filed, filings
  - 문의: We check it against the DART filing → We check it and correct it.
  - 404: see its filings on DART → see its filings (링크 유지)
  - 한글판 메타(KO_META): DART에서 모아, DART에 제출된, 10년 DART 재무제표, DART 내부자 매수 → DART 삭제
- 남긴 것:
  - 이용약관, 개인정보 처리방침의 자료 출처 조항 (법적 문서)
  - ETF 기초지수 설명처럼 지수 산출 방법을 말하는 본문 1곳 (479850)
- 결과: 화면, 메타, 툴팁의 DART 출처 표기는 정적 페이지 기준 0 (위 예외 제외). 출처 표현이 남은 종목 페이지 69 → 68.

## 2026-12-30 3차: 미완결 마무리와 재방문 장치

- 1-1 스크리너 KRW/USD 전환 완성 (799272e8e):
  - /screener.html, /ko/screener.html의 시가총액, 주가, 매출, 영업이익, 순이익, 자본, 자사주 매입, 계약 금액, EPS, 목표가에 KRW | USD 버튼.
  - 종목 페이지 재무표와 같은 저장 값(ks_cur)을 씀. 한 곳에서 바꾸면 다른 화면도 같은 통화로 열림.
  - 기본(KRW)에서는 시가총액을 원화로 표시. 환율은 screener.json의 fx.
  - 확인: 삼성전자 1,072.05T → $805.91B, 주가 181,100 → 136.14.
- 1-2 EWY 비중: 보류.
  - fetch_ewy.py와 ewy.yml을 넣고 GitHub 서버에서 세 차례 시험했으나 iShares가 CSV 대신 HTML(봇 차단)을 줌. 상품 페이지는 403.
  - 우회 수집은 하지 않음. 일정 실행은 끄고 수동 실행만 둠.
  - docs/ewy.json이 생기면 종목 페이지 Profile에 EWY Weight가 자동으로 나오게 연결해 둠.
  - 근거 없는 브로커 가용성은 계속 제외.
- 1-3 출처 표현 68페이지: 실제 서비스 중 종목 66, 상장폐지 등으로 다시 빌드되지 않는 옛 페이지 2.
  - 원인: 문체 정리가 다시 쓴 글에 main revenue source, plasma source 같은 일반 낱말이 있어도 출처 표현으로 보고 버리고 있었음.
  - 판정을 Source:, the source 등으로 좁히고 문체 정리를 다시 실행(3a0182afe).
- 1-4 한세예스24홀딩스: 4b72d6716 뒤 재수집(52581058722)은 검증의 페이지 출처 각주 없음 CRIT 하나로 공개 파일이 커밋되지 않았음.
  - 출처 각주는 화진 님 지시로 지운 것이라 검사에서 뺌(c34cdcde0). 로컬 CRIT 0.
  - 재수집을 다시 실행. 결과는 다음 기록에.
- 2-1 최근 본 종목과 관심종목 바: 모든 페이지 메뉴 아래 한 줄.
  - Recent(최근 본 종목 8개)와 Watchlist(첫 목록 8개). 이 브라우저에 저장되고 로그인은 필요 없음.
  - 기록이 없으면 줄을 내지 않음.
- 2-2 Compare 종목 추가: 비교 표 아래 입력칸. 종목코드, 영문명, 한글명으로 아무 종목이나 추가하면 같은 칸으로 행이 붙음.
  - 확인: 현대차 페이지에 hybe 입력 → 352820 Hybe 행 추가.
- 2-3 내부 링크:
  - 홈 칩에 Exports Report(/exports-report/)와 Stock Lists(/list/) 추가.
  - 수출 추정이 있는 종목 페이지 수출 블록에 Latest Export Release 링크.
  - 종목 페이지의 섹터, 업종 → /list/ 링크(8868a3405)는 유지.
  - sitemap-pages: /list/ 76줄(목록 75 + 첫 화면), /exports-report/ 2줄. 빠진 것 없음.
- 2-4 모바일, 영문 점검 (iPhone 13 크기로 23개 화면):
  - 홈만 viewport가 device-width라 머리말과 표가 가로로 잘림(문서 폭 1,285px). 다른 화면처럼 1440 고정으로 맞춤(Finviz와 같은 방식).
  - 수출 기업별 탭 표가 데스크톱에서도 2,734px로 넘침. Plant Region과 HS6 Item 칸을 260px에서 말줄임(전체는 마우스오버)하고 표를 가로 스크롤 상자에 넣음 → 1,368px.
  - 화면 글자의 AI 문체 낱말 검사: ETF 상품명의 Leveraged 말고는 0.
  - 영문 회사명 보정(DART 표기를 회사가 쓰는 표기로): Kia, HYBE, Samsung Electro-Mechanics, POSCO Future M, Kumho Petrochemical, Vatech, Industrial Bank of Korea, Nara Mold & Die.
- 출처 표현:
  - 문체 정리 재실행(52591332566) 뒤 66 → 47페이지.
  - 규칙 추가: (not broken down in the source) 같은 괄호, business details not in the source text, per the source table.
  - 매출 구성 항목 이름과 JSON-LD 설명(tagline)에도 같은 정리를 적용 → 45.
  - 남은 것은 The source gives / The source says 처럼 문장을 다시 써야 하는 경우. 문체 정리를 한 번 더 실행.

## 2026-12-30 4차

- 1-1 출처 표현: 서비스 중 종목 페이지 45 → 12.
  - 규칙 기반으로 고침: the source describes X as → X is, the source expects X to → X is expected to, the source gives a dividend yield of → The dividend yield is, which the source attributes to → attributed to, ..., but the source does not ... 절 삭제.
  - 자료 품평 문장(gives two different, gives both, writes the, in one section, cover table 등)은 문장째 지움.
  - report date, report period는 출처 표현으로 보지 않게 함(No long-term supply contracts: as of the report date...가 통째로 지워지던 것).
  - 매출 구성 그래프 항목 이름에도 같은 정리 적용.
  - 남은 12곳은 The source names X as Y 같은 문장으로, 규칙으로 바꾸면 문법이 깨짐. 문체 정리를 다시 실행(재시도 대상).
  - 커밋 333b5a2b4.
- 1-2 한세예스24홀딩스: f29e16cc3 자료로 다시 빌드한 /stock/016450/ 수출 블록에 Plant: Paju, Gyeonggi 한 줄만 남음(강남구 없음). 검증 CRIT 0.
  - 종목 페이지 한국어판은 따로 없고 /ko/screener.html?t=016450로 이어짐.
- 2-1 Compare 공유 페이지:
  - /compare/?t=005930,000660,352820 형식. 최대 12종목, 추가, 삭제, Copy Link, Copy Table. 주소가 바뀌면 페이지 제목도 Samsung Electronics vs SK hynix vs HYBE Stock Comparison으로 바뀜.
  - 링크 미리보기(OG, Twitter)용 짝 페이지 228개: 상위 100 종목과 업종 상위 3곳, /compare/005930-vs-000660/.
    - 제목: Samsung Electronics vs SK hynix Stock Comparison
    - 설명: 두 종목의 시가총액, P/E, 배당수익률
    - 표 값은 전일 종가 기준으로 페이지에 들어 있고, 화면에서는 최신 값으로 다시 그림.
  - 한국어판 /ko/compare/.
  - sitemap-pages에 230 URL 추가. 종목 페이지 Compare 블록에 Open in Compare 링크, 홈 칩에 Compare 추가.
- 2-2 상위 100 대형주 title, description 점검:
  - 출처 표현(DART, source) 0. title 최대 97자.
  - Before: Samsung Electronics (삼성전자) stock ticker: 005930.KS (KOSPI:005930). Share price ₩178,700 ($134.34), market cap ₩1,057.84T ($795.23B), P/E 5.53 at the previous close. Financial statements in English, monthly export estimates and insider trades. (182~250자)
  - After: Samsung Electronics (005930.KS) stock: ₩178,700 ($134.34), market cap $795.23B, P/E 5.53, dividend yield 0.92%. Financials, export estimates and insider trades in English. (113~180자, 검색 결과에서 잘리기 전에 숫자가 모두 보이게)
  - 가격이 들어가는 값은 전일 종가 기준이라 하루 한 번만 바뀜.
  - GSC: 사이트맵 주소는 그대로라 다시 제출할 필요 없음. 새 /compare/ 230 URL이 sitemap-pages에 들어 있음.
- 2-3 EWY 비중: SEC EDGAR N-PORT로 해결.
  - fetch_ewy.py 흐름: company_tickers_mf.json에서 EWY(CIK 930667, series S000004258) → submissions의 NPORT-P → primary_doc.xml.
  - 주식(EC)의 ISIN KR7xxxxxx를 종목코드로 바꾸고 pctVal을 비중으로 씀.
  - SEC 규칙대로 User-Agent에 연락처, 초당 10건 이하. 우회 수집 없음.
  - 결과: 2026-08-31 기준 76종목, 주식 비중 합 98.33%. 상위는 삼성전자 22.13%, SK하이닉스 20.96%, SK스퀘어 3.17%, 삼성전기 2.96%, KB금융 2.10%.
  - 종목 페이지 Profile 칸에 EWY Weight (Aug 2026): 22.13%로 표시(76종목).
  - N-PORT는 월말 기준이고 약 60일 뒤 공개되어 몇 달 늦음. 그래서 칸 이름에 기준 달을 넣음.
  - ewy.yml을 매주 월요일 자동 실행으로 되돌림. 로컬 CSV 수동 반영은 필요 없어짐.
- 2-4 콘솔 오류, 깨진 링크, 속도 (/, screener, stock/005930, exports-report, list, compare, exports, insider):
  - 콘솔 오류 0, 내부 4xx 0, 깨진 이미지 0.
  - 정적 내부 링크(주요 화면, 종목 60곳, 하위 주소, 목록 15곳) 404 0.
  - LCP 312~396ms(로컬 측정).
  - CLS가 높던 화면: 자료가 늦게 채워지는 칸의 높이를 미리 잡아 둠.
    - 스크리너 0.294 → 0.023 (필터 패널 180px, 보기 탭, 결과 540px)
    - 내부자 0.120 → 0.000 (본문 1,400px)
    - 홈 0.113 → 0.011 (지수 통계 62px, 칩 24px)
  - 비교 화면(/compare/, 종목 페이지 Compare 추가)이 screener.json 2.2MB 대신 stock/q/cmp.json 273KB(필요한 12개 칸만)를 받게 바꿈. 홈은 등락 상위 등에 전체 칸이 필요해 screener.json을 그대로 씀.

## 2026-12-30 5차

- 1-1 출처 표현: 서비스 중 종목 페이지 12 → 0.
  - 남은 11문장은 숫자를 바꾸지 않고 손으로 다시 씀(SENT_FIX). 자료 품평 문장 4개는 뺌.
    - 예: The source names AMAT, ASML, LAM, TEL and PSK as OEMs → the OEMs are AMAT, ASML, LAM, TEL and PSK
    - 예: The source shows smart card sales as entirely domestic → Smart card sales were entirely domestic
  - 함께 고친 것: 프로필의 원화 단위가 한글이나 로마자로 새던 것(19억원 → 화면에 19Eokwon, 1,202십억원 → Sipeokwon, 97조 4,294억원 등) 39페이지.
    - KRW 표기로 환산: 1억원 = KRW 0.1bn, 1조 = KRW 1tn.
    - 뒤에 KRW 값이 괄호로 이미 있으면 괄호 값만 남김.
    - 예: net income of KRW 19억원 (KRW 1.9bn) → net income of KRW 1.9bn, operating profit was -56Eokwon → KRW -5.6bn.
  - Analyst Notes에도 같은 정리 적용.
- 2-1 Popular Comparisons: 종목 페이지 Compare 표 아래에 그 종목이 든 짝 페이지 최대 5개를 정적 링크로 둠(크롤러가 228 짝 페이지를 찾게).
  - 예: 005930 → Samsung Electronics vs SK hynix, vs HANMI Semiconductor, vs SK Square.
- 2-2 시가총액 101~300위도 상위 100과 같은 설명문 형식으로 바꿈. 상위 300 설명문 101~180자, 출처 표현 0.
  - 예: Hotel Shilla (008770.KS) stock: ₩35,250 ($26.50), market cap $1.04B, P/E 27.16. Financials and insider trades in English.
- 2-3 llms.txt 새로 씀:
  - 넣은 것: /compare/(?t= 공유, 228 짝 페이지), /exports-report/, /list/ 75개, /feed.xml, /ewy.json, EWY Weight, ADR, 상위 200 하위 주소.
  - 뺀 것: DART와 출처, 면책, 지연 문구, 인용 안내.
- 3-1 성장률: 종목 페이지 재무표 아래와 하위 재무 페이지 위에 Growth Rate (CAGR) to FY 2025 표(3 Years, 5 Years).
  - 대상: Revenue, Operating Income, Net Income, EPS.
  - 사업연도가 빠짐없이 이어지고 시작과 끝 값이 모두 양수일 때만 계산. 추정 없음.
  - 확인: 삼성전자 매출 FY2022 302.2T → FY2025 333.6T = 3.35%, FY2020 236.8T → FY2025 = 7.09%.
- 3-2 관심종목: 목록에 종목이 있으면 Compare(목록 앞 12종목으로 /compare/?t=), Export CSV, Copy Table 단추.
  - CSV 칸: ticker, company, price_krw, change_pct, pe, market_cap_usd, dividend_pct, perf_week, perf_ytd, perf_year.
  - 가져오기는 기존 Add Tickers 칸에 코드나 이름을 쉼표로 붙여 넣으면 됨. 표 머리를 누르면 정렬(기존).
- 3-3 미세 결함:
  - 빈 값은 Finviz처럼 하이픈(-)으로 통일. em dash(—)는 사이트 규칙상 쓰지 않음.
  - 화면 15곳 점검: NaN, undefined, null, Infinity, — 표기 0.
  - 고친 것:
    - 내부자 표에서 Cost, Value, Relationship이 비어 있던 행(15, 15, 19칸) → -
    - 비교 페이지 표 머리를 누르면 정렬(숫자는 큰 값부터, 회사명은 가나다 순). 정렬 순서가 Copy Link 주소에도 반영됨.
  - 그대로 둔 것: 재무표 스파크라인 칸, 경제지표의 발표 전 Actual 칸, 수출 요약 Total 행의 Share 칸(Finviz와 같은 빈칸).
- 4 신규 페이지 점검(/compare/, 짝 페이지, /ko/compare/, /exports-report/, /list/ 3곳, /insider.html, /ko/insider.html):
  - 화면 글자와 meta에 source, DART, 지연, 부연설명, AI 문체 낱말 0.
  - 문서 폭 1440 고정(모바일은 데스크톱 화면을 축소해 보여 줌, 다른 화면과 같음). 잘린 표 0, 콘솔 오류 0.
- 빌드 뒤 검증: exports_company_check CRIT 0, exports_check CRIT 0.

## 2026-12-30 6차

- 1 영문판 한글, 원화 단위 전수 검사. 대상: 종목 2,559 + ETF 1,206 + 하위 354 + /list/ 76 + /exports-report/ 2 + /compare/ 229.
  - 본문에 보이는 한글: 0.
  - 원화 단위 누출: 452190 한 곳에서 천원 단위가 로마자로 새고 있었음(34,370,305Cheonwon). 천원 환산을 추가 → KRW 34.37bn. 이제 0.
  - meta description의 한글 7건과 KIRS 리포트 꼬리(per a 2024 KIRS report)를 없앰.
    - 예: 궁중비책 → Gungjungbichaek. 상위 600 밖 종목의 설명문에 한글 회사명을 괄호로 넣던 것도 뺌.
  - 남긴 것: 머리말의 한글 회사명(lang=ko 표시)과 JSON-LD alternateName. 한글 이름 검색용이고 화면 문장이 아님.
- 3-1 시가총액 301~600위도 숫자 우선 설명문.
  - 상위 600 모두 180자 이내. 넘치면 마지막 문장을 뺌.
  - 출처 표현 0. 남은 검색어 일치는 outsourced, evaporation sources, OZ Report 같은 일반 낱말뿐.
  - 예: Nota (486990.KQ) stock: ₩19,490 ($14.65), market cap $312.43M. Financials and insider trades in English.
- 2 ETF 1,206 페이지:
  - 제목: {Name} ({code}.KS) ETF Price, Holdings and Fund Flows로 종목과 같은 티커 표기.
  - 설명문: 숫자 먼저, 180자 이내, 출처 표현과 한글 0.
    - Before: KODEX 200 (KODEX 200, KOSPI: 069500) ETF: price, chart, holdings, fund flows, expense ratio and returns, tracking the KOSPI 200. In English.
    - After: KODEX 200 (069500.KS) ETF: AUM $15.67B, expense ratio 0.15%, 1-year return +35.93%, dividend yield 2.25%. Tracks the KOSPI 200. Holdings and fund flows in English.
  - 보유 종목 표 아래 부연 문장 삭제: Creation unit basket as of..., Weights are not published for this fund...
  - 내부 링크:
    - 국내 주식 테마 ETF 193곳에 Related Stocks(예: KODEX Semiconductor → /list/semiconductor-stocks/).
    - /list/ 주제 페이지에 Related ETFs(순자산 상위 5).
    - 보유 종목 → 종목 페이지, 종목 → Held by ETF 링크는 기존.
- 3-2 구조화 데이터, OG 점검: 상위 100 종목, /compare/ 230, /exports-report/ 2, /list/ 76, 허브 5.
  - canonical, description, og:title, og:description, og:url, og:image 누락 0. JSON-LD 파싱 오류 0.
  - 채운 것:
    - /compare/: WebPage + 비교 종목 Corporation(tickerSymbol KRX).
    - /list/: CollectionPage + ItemList(표 순서 50종목).
    - /exports-report/: og:description, WebPage.
    - 스크리너: WebApplication(무료).
    - 내부자: WebPage.
    - ETF 스크리너: 주식 스크리너 이름이 복제돼 있던 JSON-LD를 Korean ETF Screener로 바로잡음.
- 4-1 스크리너 투자자 프리셋 칩(주식 스크리너, 영문과 한국어. ETF 스크리너에는 없음):
  - High Dividend(배당 5% 초과 222종목), Low P/E(15 미만 963종목), Insider Buying, Buybacks, New Contracts.
  - Export Growers(기업별 수출 B등급 전년 대비 순), US ADRs(8종목), EWY Holdings(ewy.json 종목, 스크리너에 있는 74종목).
  - 홈 칩 8개는 기존.
- 4-2 /exports-report/ 첫 화면 요약 칸: Exports, YoY, 전월 같은 기간 대비(vs Nov 1 to 20), Top Gainers YoY 3, Top Decliners YoY 3.
  - 품목 표에 MoM 칸 추가.
  - 모두 관세청 10일 단위 원자료로 계산. 3억 달러 미만 품목은 상위, 하위 목록에서 뺌. 기업 추정치는 요약에 넣지 않음.
  - 예(12월 1~20일): $78.9B, +83.5%, vs Nov 1 to 20 +1.9%, 상승 Computer peripherals +382.2%, Semiconductors +237.3%, Petroleum products +36.1%, 하락 Home appliances -12.7%, Precision instruments -11.3%, Wireless communication devices -5.3%.

## 2026-12-30 7차

- 0순위 재검증. 자동 갱신(research 9f596aa1d, f3b07bdf7, i18n 956311434) 뒤 다시 빌드하고 전수 검사.
  - 새로 들어온 프로필 문장에서 per DART 2건 발견 → 삭제 규칙에 per DART, per DART data 추가.
    - 예: (as of end 1Q25, per DART) → (as of end 1Q25)
  - 만원 단위 105Manwon 1건 → KRW 1.05mn. 만원 환산 추가. 1bn 미만은 mn으로 표기.
  - 상장폐지 등으로 다시 빌드되지 않는 옛 종목 페이지 4곳의 출처 문장도 같은 규칙으로 정리.
  - 결과: 종목, ETF, 하위 주소, /list/, /exports-report/, /compare/, 허브의 화면 글자에서 source, DART, 지연, 원화 단위 누출 0. 영문판 본문 한글 0.
- 1 시가총액 601~1,000위도 숫자 우선 설명문(102~180자, 한글과 출처 0).
  - 예: Great Rich Technologies (900290.KQ) stock: ₩2,630 ($1.97), market cap $159.61M, P/E 2.63. Financials and insider trades in English.
- 2 한국어판 점검 (/ko/, /ko/screener.html, /ko/compare/, /ko/insider.html, /ko/etf.html, /ko/exports.html, /ko/map.html, /ko/calendar.html, /ko/watchlist.html):
  - 출처, 지연, 부연설명 낱말 0. 콘솔 오류 0. 프리셋 칩 8개(고배당 ~ EWY 편입 종목), USD 전환(시가총액($), 주가($)), 홈 칩 11개 동작 확인.
  - /ko/exports-report/, /ko/etf-screener.html이라는 주소는 없음. 수출 발표 요약은 영문만 있고, ETF 스크리너 한국어판은 /ko/etf.html.
  - 고친 것:
    - 스크리너, ETF 스크리너 표 위 소개 문장 삭제(영문, 한국어 공통).
      - ETF: ... fund flows and returns from Naver Finance and prices from the daily close
      - 주식: ... filtered the way Finviz filters US stocks, with filters built on Korean insider, fund and buyback filings.
    - 한국어 홈의 First Time Here? 상자를 한국어로: 처음 오셨나요? / 스크리너 열기 / 닫기.
    - 한국어 홈 경제지표 이름 24개를 한국어로. 예: Retail Sales MoM → 소매판매 전월비, Interest Rate Decision → 기준금리 결정.
- 3-1 종목 페이지 Valuation vs Industry: P/E, P/B, P/S, ROE, 영업이익률을 같은 업종 중앙값과 막대로 나란히. Compare 블록 위.
  - 중앙값은 업종 종목 5곳 이상일 때만. 비율은 양수만, 가격이 들어가는 값은 전일 종가 기준. 추정 없음.
  - 예: 삼성전자 P/E 5.53, 업종(Semiconductors & Equipment, 176곳) 중앙값 15.36.
- 3-2 내부자 화면(영문, 한국어):
  - 금액 필터 추가: Any Value, Over $100K, Over $1M, Over $10M. 주소 ?mv=로 공유됨. 달러 환산은 market.json의 USD/KRW.
  - Copy Table 단추 추가. 매수, 매도 전환(?tc=)과 CSV 내보내기는 기존.
  - 확인: 전체 300행, Over $1M 252행, 매수 Over $10M 9행.
- 4 접근성, 속도:
  - 이미지 alt 누락 0. 종목 칩 로고 720개에 width, height(14) 속성 추가(CSS 크기와 같음).
  - 스크리너: 필터 12개 동시 적용 25ms, 정렬 2ms, 보기 탭 6개 전환 10ms.
  - 내부 링크 전수(4,475개 파일, 링크 302,316개) 404 1건: 088980 Annual Statements 링크. 재무 표가 없는 종목에도 링크가 나가던 것을 고쳐 0.
- 빌드 뒤 검증: CRIT 0.

## 2026-12-30 공급계약 번역 확인 (예약 점검)

- 12/29 22:40 UTC 정기 실행은 아직 시작 전(GitHub 일정 지연). 가장 최근 실행은 52448397165(12/29 04:24 UTC, 성공).
  - 그 실행에서 Gemini 첫 모델의 일일 한도로 멈추는 일은 없었음. 번역 대상 3,109개, 시간 초과(90초) 6번.
- 영문판에 한글로 남은 계약: 계약명 1,049 → 208, 상대방 544 → 0. 화면에서는 번역 전 계약명 대신 영문 계약 구분이 나감(기존 처리).
- 수정: Gemini 시간 초과 때 같은 묶음을 다시 보내지 않고 반으로 나눠 보냄. 대기 시간 90 → 120초(trlib).

## 2026-12-30 일일 성장 업무

- 해외 실제 이용자(GA4, 12/29 하루): 엄격 기준 0명. 참여 세션이 있는 해외 3명은 Santa Clara 21초(/stock/273640/, 12/28에도 같은 페이지, 재방문, 실리콘밸리 데이터센터 지역이라 보류), Dublin(아일랜드) 7초, Fort Worth 1초. 제외: Ashburn, Council Bluffs(데이터센터), Bengaluru(비참여 1초). 전일(12/28) 1명(Colima). 국가: 미국 4(참여 세션 2, 평균 7초), 인도 1, 아일랜드 1. 채널: Direct 31, AI Assistant 2, Organic Social 2, Unassigned 2, google/organic 0.
- 28일(12/2~12/29): 전체 활성 224, 참여 세션 121 중 한국 92, 해외 29. 미국 98명 중 참여 10(평균 3초).
- 한국(12/29): 활성 12, 참여 세션 10, 평균 2분 14초. 페이지는 /ko/screener.html 4분 09초, /screener.html 1분 01초.
- Search Console: 12/28(최신) 클릭 0, 노출 34, 순위 23.4. 12/27 클릭 0, 노출 30, 순위 31.2. 해외 노출 31(미국 16, 영국 4). 28일(12/1~12/28) 클릭 18, 노출 4.22천, CTR 0.4%, 순위 11.8.
- 검색어(12/28): samsung biologics 노출 3 순위 3.0, "samsung biologics" 2.0, 나머지 회사명 + stock 30~56위. 페이지 /stock/207940/ 2.8, /stock/005380/ 1.0, /stock/373220/ 1.5 등 1~10위인데 클릭 0.
- 색인: 생성 2.55천, 미생성 1.28천(발견됨 미색인 1,264). 보고서 갱신 12/25에서 멈춤. 사이트맵: sitemap.xml 12/30 재제출, 12/30 읽음, 발견 4,156. feed.xml 4.
- 벤치마크: StockAnalysis 삼성바이오로직스(/quote/krx/207940/) title Samsung Biologics (KRX:207940) Stock Price, Chart & News, JSON-LD WebPage, Corporation(tickerSymbol KRX:207940), BreadcrumbList(Home > Exchanges > ...). Finviz AMD 종목 페이지 머리말 분류 줄 아래 최신 뉴스 한 줄, Peers, Held by 줄(우리에게 이미 있음 확인), JSON-LD 없음.
- 한 일: 종목 페이지 본 주소 2,558곳에 BreadcrumbList JSON-LD 추가(Stocks > 업종 /list/ 페이지 > 회사명 (코드)). 하위 주소(financials 등)는 기존에 있었고 본 주소만 빠져 있었음. 화면 변화 없음. JSON 파싱 오류 0.
- 제안(미실행): 1) 1~3위인데 클릭 0인 대형주(207940, 005380, 373220) title을 StockAnalysis처럼 회사명 (KRX:코드) Stock Price, Chart & News 형식 시험(상위 20종목만 2주 비교) 2) GSC URL 검사로 상위 20 종목 페이지 색인 요청(발견됨 미색인 1,264 해소) 3) 지배구조 표 최대주주 이름의 로마자 표기(Kaekteoseubaiautje9Ho Investment Association 등)를 영문 펀드명으로 번역.

## 2026-12-30 8차

- 0순위 ipo null 3건 (048550 SM Culture & Contents, 900140 LVMC Holdings, 489480 Kiwoom No.11 SPAC):
  - 원인: 세 종목 모두 Yahoo 월봉 전체 기간(alltime.json)에 없음. 상장 1년 안 일봉 보충 규칙에도 걸리지 않음.
  - 수정: 스크리너 빌드에서 그래도 비면 네이버 월봉 전체 기간의 첫 달을 찾고, 그 달 일봉에서 첫 거래일을 씀. 시세를 받지 못해 직전 행을 쓰는 종목도 같게. (1013852013, f9fa29f3b1)
  - 스크리너 price 실행(52658252656) 뒤 screener.json(2,561종목) ipo null 0.
  - ks_data_qa.py는 저장소에 없는 피클 쪽 스크립트라 같은 항목(ipo null/0)을 직접 세어 확인.
- 1순위:
  - 1) title 2주 시험 시작(2026-12-30 ~ 2027-01-13). 시가총액 상위 20 종목만 Samsung Biologics (KRX:207940) Stock Price, Chart & News 형식.
    - 207940, 005380, 373220 포함. 대상 목록과 비교 방법은 ops/title-test.json.
    - 나머지 종목은 {Name} ({code}.KS) Stock Price and Quote.
  - 2) 기관, 펀드 이름 영문화:
    - 종목 페이지 표에서 원문이 한글인데 화면이 로마자 덩어리인 이름 7,008개 발견. 예: 캑터스스페셜시츄에이션제1호사모투자합자회사 → Kaekteoseuseupesyeolsichyueisyeonje1Ho PEF, 건설공제조합 → Geonseolgongjejohap.
    - fix_entity_names.py와 names.yml(매주 월요일, 수동 실행 가능)로 Gemini가 영문 기관명으로 번역해 screener_cache/entity_en.json에 쌓음. who_en, org_en이 이 사전을 먼저 씀.
    - 번역 규칙: 투자조합 Investment Association, 제N호 No. N, 캑터스 Cactus 같은 외래어 되돌리기, 한국거래소 Korea Exchange 같은 공식 영문명.
    - 첫 실행 진행 중. 끝나면 15분 주기 빌드로 반영.
  - 3) 공급계약 한글 잔여 208건: 확인해 보니 208건 모두 공시에 계약명 자체가 없음(name_ko 비어 있음, 상대방은 0건). 번역할 원문이 없고, 화면에는 영문 계약 구분(예: Other sales and supply contracts)이 나감. 영어판 한글 노출 0.
    - 공급계약 정기 실행은 12/29 04:24 UTC 뒤로 아직 돌지 않음(GitHub 예약 지연).
- 2순위:
  - 4) ETF 스크리너(영문, 한국어):
    - 정렬, 필터 43개, Export CSV 동작 확인.
    - 추가: 주식과 ETF 스크리너 모두에 Copy Table. ETF 주가와 순자산 KRW/USD 전환.
    - 고친 것: ETF CSV 파일 이름 korean-stocks-screener-.csv → korean-etf-screener-2026-12-30.csv. 한국어 ETF 표 머리 ETF Name, Single Category, Tags, Region → ETF 이름, 카테고리, 태그, 지역.
  - 5) 모바일(iPhone 13) 핵심 화면 /stock/005930/, /compare/ 짝 페이지, /exports-report/, /etf.html, 홈: 가로 넘침 0, CLS 0.000, 높이 14px 미만 터치 대상 0.
    - 모든 화면이 Finviz처럼 1440px 화면을 축소해 보여 주는 방식이라, 실제 손가락 크기 기준 터치 영역은 확대해서 쓰는 전제. 반응형 전환은 화면 구조를 바꾸는 큰 작업이라 이번에는 하지 않음.
  - 6) 꼬리말 링크 추가(전 페이지):
    - 영문: Stock Lists, Compare, Exports Report, RSS
    - 한국어: 종목 비교, 종목 목록, RSS
    - 홈 칩, 종목 페이지 Popular Comparisons와 Latest Export Release 링크는 기존. 내부 링크 404 0.
  - 7) ops/gsc-priority-20.txt: 홈, 스크리너, 수출 발표 요약, 비교(첫 화면, Samsung vs SK hynix), 종목 목록(첫 화면, 반도체), ETF 스크리너, 시가총액 상위 12 종목.

## 2026-12-30 9차

- 1-1 기관, 펀드 영문명: names.yml 첫 실행(52658710991) 성공. 7,008개 중 7,004개 번역, 남은 4개는 손으로.
  - 샘플 점검(20개 이상): 대부분 자연스러움.
    - 캑터스스페셜시츄에이션제1호사모투자합자회사 → Cactus Special Situation No. 1 Private Equity Fund
    - 건설공제조합 → Construction Guarantee
    - 소프트웨어공제조합 → Software Mutual Aid Association
    - (주)매일방송 → Maeil Broadcasting Network
    - 오라이언 명품 코스닥벤처 일반 사모투자신탁 제149호 → Orion Luxury KOSDAQ Venture Private Equity Fund No. 149
  - 표 칸의 로마자 덩어리 이름: 7,008 → 0.
  - 프로필 본문 속 한글 이름(예: Kaekteoseubaiautje6Ho PEF)도 같은 사전을 쓰게 함. 본문 이름 수집을 추가해 names.yml을 다시 실행 중.
- 1-2 복구된 3종목 화면 점검: 048550, 900140, 489480.
  - ipo: 2001-01-18, 2010-11-30, 2024-12-11 (첫 달 일봉의 첫 거래일).
  - 제목, 설명문, 머리말, 차트 영역, 스냅숏 값(51~63칸) 정상. 콘솔 오류 0. screener.json ipo null 0.
- 2-3 Valuation vs Industry에 P/FCF, Dividend %, Debt/Eq 추가 (1a7668df6).
  - 회사 값이 없거나 적자라 뜻이 없으면 - 로 표시하고 업종 중앙값은 그대로 보임.
  - 배당수익률은 0%인 종목도 중앙값에 넣음. 예: 카카오 Dividend 0.24% vs 1.67%.
- 2-4 AI 검색:
  - robots.txt: 모든 크롤러 허용은 그대로. OAI-SearchBot, ChatGPT-User, GPTBot, PerplexityBot, Perplexity-User, ClaudeBot, Claude-User, Claude-SearchBot, Google-Extended, Applebot-Extended, Bingbot을 같은 규칙으로 명시.
  - llms.txt: KRW/USD 전환, 3년과 5년 성장률, 업종 중앙값 비교, 스크리너 프리셋, ETF 한국어판 추가.
  - sitemap lastmod: 종목 말고는 lastmod가 없었음. 이제 모든 주소(페이지 326, 종목과 하위 2,916, ETF 1,206)에 내용 해시가 실제로 바뀐 날을 씀(screener_cache/url_lastmod.json). (d55028554)
- 2-5 내부 링크:
  - 종목 페이지 Compare 아래에 Stock Lists(그 종목이 든 주제 목록 최대 4개) 추가.
  - 시가총액 21~100위 80곳 중 78곳에 Popular Comparisons와 Stock Lists가 모두 있음. 2곳은 업종 비교 상대나 주제 목록이 없음.
  - 영문판 전역 재유입 검사(source, DART 표기, 지연 시세, em dash, 원화 단위): 0.
- 2-6 ETF 허브 목록 3개(/list/, ETF 스크리너 칩, 목록 첫 화면 By ETF):
  - /list/korean-dividend-etfs/: 국내 주식 ETF 배당수익률 순 50, 순자산 $10M 이상.
  - /list/largest-korean-etfs/: 순자산 상위 50.
  - /list/korean-etf-inflows/: 주식 ETF 1개월 자금 유입률 상위 50, 순자산 $50M 이상.
  - 칸: AUM ($), Expense, Dividend, 1Y Return, Flows 1M. Copy Table 포함.
  - 외국인, 개인 순매수 상위는 ETF별 투자자 수급 자료가 없어 만들지 않음.
- 검증: ipo null 0, exports_company_check CRIT 0, exports_check CRIT 0.

### 8차 후속 점검 (예약, 02:46 UTC)
- names.yml 1차(52658710991), 2차(52663460689, 프로필 본문 이름 포함) 모두 성공. screener_cache/entity_en.json 8,853개.
- 표 칸 로마자 덩어리 이름 7,008 → 0. 프로필 본문도 반영: Kaekteoseubaiautje6Ho PEF → Cactus Buyout No. 6 Private Equity Fund (012700).
- 애널리스트 기관 서울평가정보가 로마자(Seoulpyeonggajeongbo)로 100페이지에 나가던 것 → Seoul Credit Rating & Information.
- screener.json ipo null 0. 048550 2001-01-18, 900140 2010-11-30, 489480 2024-12-11 (첫 거래일).

## 2026-12-30 10차
- 1 영문 품질 마지막 정리 (영문 HTML, JSON 전체 스캔. 대상 패턴: je숫자ho, johap, gongje, pyeongga, jeongbo, samo, tuja, giha, sanup, eokwon, cheonwon, manwon, hoesa, gongsa 등):
  - 빌드 때 로마자로 떨어지는 이름을 screener_cache/entity_miss.json에 기록(eef9332a7). names.yml 3차(52666644749) 성공. entity_en.json 8,853 → 10,870.
  - 번역문에 남은 한국어 일반명사는 최종 화면 글자에서 영어로(build_stocks ROM_FIX): Samotuja Hapjahoesa → Private Equity Fund, JeNHo → No. N, Johap → Fund, Yuhangongsa → Co., Ltd., Jutaekgongsa → Korea National Housing Corporation, 사업다각화와 투자목적 → Business, Investment 등. 상장폐지로 다시 빌드되지 않는 옛 페이지 9곳에도 같은 처리.
  - 한국기술신용평가 → Korea Technology Credit Bureau(애널리스트 기관 칸 25곳), 005710 Daewonsanup → Daewon San Up(NAME_FIX), Hanguk Jeongbo Tongsin → Korea Information & Communications, KCC Jeongbo Telecom → KCC Information & Communication.
  - 결과: 361건(94종) → 30건(11종). 남은 30건은 모두 고유명사(Samoh Pharm, Samo Pharmachem, Samontana 상표, Samoa 국가, Seokwon Industries 옛 상호, Hongik Deokwon, ALGIHAZ, Jeongbon Medical, Sigongsa 출판사, E-Shin Sanup 펀드명, 005710 JSON-LD legalName). 일반명사 로마자 0.
  - 같이 고친 출처 표현 5곳: per the filing as of, DART data show, The DART list shows, DART business reports(ETF 2곳). 화면 DART, 출처 표현 0(약관, 개인정보처리방침의 법적 문구와 Doosan Robotics의 Dart-Suite 제품명 제외).
- 2 ETF 허브 3개 추가(4de55c4e05): /list/low-fee-korean-etfs/, /list/top-return-korean-etfs/, /list/korean-bond-etfs/. Copy Table, Related Stocks 링크, ETF 스크리너 칩, 사이트맵 자동 포함 확인. 목록 81개.
- 3 종목 하위 페이지 354곳 SEO: canonical, BreadcrumbList, og:image, og 태그 모두 있음. description을 숫자 우선으로(97859d96a2):
  - financials: Samsung Electronics (005930.KS) financials: FY 2025 revenue KRW 333.61T, operating income KRW 43.60T, net income KRW 45.21T.
  - exports: ... exports: $33.34B in Nov 2026, +316.5% YoY, $248.65B over 12 months. Monthly export estimates, grade B.
  - contracts: ... supply contracts: 1 filing, latest KRW 22.76T on 28 Jul 2025 (7.60% of sales). ...
  - 길이 104~180자, 한글, DART, 출처 0.
- 4 한국어판 동등성 (/ko/screener.html, /ko/etf.html, /ko/compare/) (3353eca3ca):
  - 단추: 프리셋 저장 폼의 Save, Delete selected, Cancel, Copy Table이 영어로 남아 있던 것 → 저장, 선택 삭제, 취소, 표 복사. ETF 보기 탭 Analytics → 분석.
  - 컬럼명: 기본 외 보기(재무, 지분, 수익률, 기술적, 통계)의 영어 머리글 48개 → 한글(유동비율, 1주 수익률, 52주 고가 대비, 총보수, 운용사, 괴리율, 중앙값 등).
  - 필터 선택지: 업종 79개, ETF 자산 유형 6, 카테고리 30, 지역, 과세, 테마 29, 시가총액 구간, 수익률 구간(3 Years +10% → 3년 +10%), 목표가 구간 등 한글. 표의 업종, ETF 카테고리 칸과 연결, 별도 표기도 한글. 남은 영어는 ETF 이름, 기초지수, 펀드 이름 같은 고유명사.
  - KRW/USD 전환(USD에서 Price ($), AUM ($) 포함), Copy Table, CSV 이름(korean-stocks-screener-날짜.csv, korean-etf-screener-날짜.csv) 영문판과 같음. /ko/compare/ 단추(추가, 링크 복사, 표 복사)와 컬럼명 정상. 영문, 한국어 4화면 콘솔 오류 0.
- 5 성과 기준선 (12/30 1~9차 요약):
  - 0순위: 부연 설명, 출처, 지연 시세 안내 문구 전면 삭제. 영어판 화면 한글 0, 원화 단위 영문 표기.
  - 검색: 상위 1,000종목, ETF 1,206, 하위 354 숫자 우선 설명문. BreadcrumbList(본 주소 2,558 포함). sitemap lastmod 내용 기준. llms.txt, robots AI 크롤러 그룹. RSS.
  - 새 페이지: /compare/와 짝 페이지 228, /list/ 81, /exports-report/, Popular Comparisons 내부 링크.
  - 기능: KRW/USD 전환(종목, 스크리너, ETF), Copy Table, 최근 본 종목과 관심종목 바, Compare 추가, 투자자 프리셋 칩, Valuation vs Industry(8개 지표), CAGR 표, EWY 비중(SEC N-PORT), 내부자 금액 필터.
  - 자료: ipo null 0(네이버 월봉, 일봉 보충), 기관, 펀드 영문명 10,870.
  - 12/29 기준 수치: GSC 28일(12/1~12/28) 클릭 18, 노출 4.22천, CTR 0.4%, 평균 순위 11.8. 색인 생성 2.55천, 미생성 1.28천. GA4 28일 활성 224, 해외 참여 세션 29.
- 2027-01-13 제목 시험 종료 때 확인할 것 (ops/title-test.json, 상위 20종목 KRX:코드 Stock Price, Chart & News):
  - [ ] GSC 페이지 필터로 20개 본 주소의 클릭, 노출, CTR, 평균 순위를 12/16~12/29와 12/30~1/13로 나눠 비교.
  - [ ] 같은 기간 나머지 종목 본 주소(대조군, .KS 형식) 합계도 같은 방식으로 비교해 사이트 전체 변화와 구분.
  - [ ] 순위가 1~10위인데 클릭 0이던 207940, 005380, 373220의 CTR 변화를 따로 기록.
  - [ ] 검색 결과 실제 제목이 바뀐 형식으로 나오는지(구글이 제목을 고쳐 쓰는지) 20개 중 표본 5개 확인.
  - [ ] 시험군 CTR이 대조군보다 뚜렷이 높으면 전 종목에 적용, 비슷하거나 낮으면 원래 형식으로 되돌림. 결과와 결정을 이 로그에 기록.
  - [ ] 하위 페이지 숫자 우선 설명문(12/30), 새 ETF 허브 3개의 노출 시작 여부와 색인 상태도 같이 확인.
- 검증: ipo null 0, exports_check CRIT 0, exports_company_check CRIT 0.

## 2026-12-30 11차
- 1 머리말 검색 자동완성 (fv.js v=8, fv.css v=6):
  - 찾는 법: 티커(005930), 영문명(Samsung, SK, KODEX, TIGER), 한글명, 초성(ㅅㅅㅈㅈ → 삼성전자), 단어 첫머리(hynix → SK hynix), 약칭(삼전, 하닉, 삼바, 엘솔, 현차, 카뱅, LGES, KEPCO, HMM 등 손으로 정한 것만).
  - 키보드: ↑/↓, Enter(한글 조합 중 Enter는 무시), Esc(1번 닫기, 2번 지우기), 닫힌 상태에서 ↓로 열기. 마우스를 올리면 선택도 따라감. combobox, listbox ARIA.
  - 최근 검색: 검색창을 비운 채 누르면 최근 고른 종목 6개(localStorage ks_rs)와 지우기 단추.
  - 목록 결과: docs/list/titles.json(build_lists)으로 semiconductor, high dividend 같은 검색어에 /list/ 허브를 따로 보여 줌(종목 6개 + 목록 최대 3개).
  - 결과 없음: 검색어를 보여 주고 코드나 이름으로 다시 찾게 하거나 스크리너로 보냄(영, 한).
- 2 팩터 목록 5개 (/list/, 목록 첫 화면 By Factor, 사이트맵, 종목 페이지 Stock Lists 자동 연결). 전일 종가 기준, 시가총액 1천억원 이상:
  - high-roe-korean-stocks: ROE 15% 이상 100개. 순이익, EPS, 자본이 모두 양수인 종목만(자본잠식이나 EPS 부호가 다른 행 제외).
  - low-pe-korean-stocks: P/E 낮은 순 100개. 자본, ROE, 순이익 양수만.
  - high-dividend-korean-stocks: 배당수익률 순 100개(직전 사업연도 DPS 기준, 특별배당 포함 원자료 그대로).
  - insider-buying-korean-stocks: 최근 90일 내부자 매수 보고 인원 순 100개.
  - share-buyback-korean-stocks: 최근 90일 자사주 취득 결정 금액 순(현재 55개, 시가총액 대비 % 칸).
  - 모두 Copy Table. 목록 81 → 86.
  - 참고: screener.json에서 순이익(ni)과 EPS 부호가 다른 종목이 333개. 기간 차이(최근 4분기와 사업연도)로 보임. 원자료는 그대로 두고 목록에서만 제외함.
- 3 속도, 전송량:
  - 홈: screener.json 전체(2.27MB, gzip 약 820KB) 대신 홈이 쓰는 26개 칸만 담은 docs/home.json(gzip 약 190KB)을 build_screener가 같이 씀. 내부자 표도 insider_all.json 대신 최근 10일분 docs/insider_home.json(fetch_insider_all이 같이 씀). 둘 다 실패하면 원래 파일로 대체. 로컬 측정 홈 전송량 약 2.4MB → 1.4MB. 영문, 한국어 홈 화면 결과는 원래 파일로 그린 것과 글자 단위로 같음.
  - 안 쓰는 파일 삭제: docs/ks.js, docs/ks.css(참조 0).
  - 캐시 무효화: fv.js v=7 → 8, fv.css v=5 → 6. 상장폐지 옛 페이지 9곳은 v=2로 남아 있던 것도 맞춤.
  - screener.json은 스크리너가 모든 칸을 씀(동적 이름 포함). 줄이지 않음.
- 4 빈 상태:
  - 스크리너, ETF 스크리너 결과 0건: 조건에 맞는 종목(ETF)이 없다는 안내와 조건 초기화 단추(영, 한).
  - Compare에 1종목만 있을 때: 같은 업종 시가총액 상위 4종목을 + 단추로 바로 추가. 0종목이면 대형주 추천. cmp.json에 업종(ind) 칸 추가.
  - 관심종목, 포트폴리오 빈 화면과 404는 이미 안내와 다음 행동 단추가 있어 그대로 둠. Annual Statements 링크는 자료가 있을 때만 나감(기존).
- 5 소셜 미리보기:
  - 모든 페이지에 twitter:card summary_large_image, og:image:width 1200, og:image:height 630, og:image:alt(한국어판은 한글). og-image-v2.png 1200×630 확인.
  - Compare 230페이지의 og:type 중복과 twitter:card summary를 고침.
  - 4,489개 HTML 전수: og:title, og:description, og:image, og:type, og:url, twitter:card 각 1개, 출처, DART, em dash 0.
- 검증: ipo null 0, exports_check CRIT 0, exports_company_check CRIT 0. 화면 출처 표현 0. 영문 로마자 30건(고유명사만, 10차와 같음).

## 2026-12-30 12차
- 1 순이익(ni)과 EPS 부호가 다른 333종목 전수 감사 (ops/ni_eps_audit.py):
  - 정의: ni = 직전 사업연도(FY 2025) 당기순이익(지배+비지배), eps = 최근 4개 분기 기본주당이익 합(TTM, 지배주주 귀속).
  - 분류: 기간 차이 268, 비지배지분 차이 15(전체 순이익과 지배주주 순이익 부호가 다름: LG Energy Solution FY 전체 +808억, 지배 -1.07조), 네이버 EPS 대체(기존 3배 규칙) 10, 진짜 오류 39, 자료 없음 1.
  - 진짜 오류 39건: 분기 보고서 주당이익의 누적과 3개월 열이 섞였거나 주식병합 전후 기준이 섞여 4분기 합 EPS 부호가 같은 4분기 순이익과 반대. 표본 예: Citech EPS -457원 대 순이익 +139억, KBI Dongkook -399원 대 +166억, S Connect -243원 대 +116억, CK Solution +764원 대 -264억, Koas +2,101원 대 -58억, Pulmuone Corporate -819원 대 +44억, Hyosung Chemical -159,710원.
  - 표본 36건을 네이버 증권 EPS와 대조: 33건은 네이버 EPS 부호가 같은 기간 순이익과 같음.
  - 파이프라인 수정(build_screener, stmtlib): EPS 부호가 같은 기간 지배주주 순이익과 다르면 네이버 EPS(부호가 맞을 때)로 바꾸고, 아니면 비움(P/E도 비움). 4분기 합 EPS가 없어 사업연도 EPS가 남은 경우도 같은 점검. 적자 쪽 EPS도 네이버와 3배 넘게 차이 나면 네이버 값(Hyosung Chemical -159,710원 → -2,860원). 실행마다 보정 종목 수를 로그에 남김(최종 57종목, 팩커스처럼 사업연도 EPS만 남던 1종목 포함).
  - ops/ks_data_qa.py 새로 만듦. screener.yml에서 스크리너 빌드 뒤 실행. CRIT: 상장일 없음, EPS 0 이하인데 P/E 있음, P/E와 현재가/EPS 불일치. WARN: EPS와 같은 기간 순이익 부호 불일치. 결과: CRIT 0, WARN 56 → 0(스크리너 재실행 52677463639).
  - 남은 기간 차이 약 300건은 오류가 아님. 라벨을 맞춤: 스크리너 EPS FY → EPS (ttm)(값이 원래 최근 4분기), Sales, Op Inc, Net Inc → Sales FY, Op Inc FY, Net Inc FY, 매출, 순이익 증가율 → Sales Y/Y FY, Net Inc Y/Y FY. 종목 페이지 EPS Y/Y TTM과 Sales Y/Y TTM(값은 사업연도) → EPS Y/Y FY, Sales Y/Y FY, Income Y/Y → Income Y/Y FY. 종목 페이지 Income, Sales는 값이 최근 4분기라 Finviz와 같은 이름 그대로. 한국어판 라벨도 같이(EPS(최근 4분기), 순이익(사업연도, 십억원) 등).
- 2-1 팩터 목록 4개 추가(목록 86 → 90, titles.json 검색, 사이트맵, 종목 페이지 Stock Lists 자동):
  - net-cash-korean-stocks: 금융 제외, 최근 분기 재무상태표의 현금성자산 + 단기금융상품 - 차입금, 사채 순(P/C, Debt/Eq와 같은 계정). Net Cash, % of Market Cap 칸.
  - low-debt-korean-stocks: 금융 제외, Debt/Eq 0.1 이하, 시가총액 순.
  - high-operating-margin-korean-stocks: 금융 제외, 매출 500억원 이상, 영업이익률 20~100%(지주사 지분법 이익으로 100%를 넘는 값 제외) 79개.
  - fastest-growing-korean-stocks: 매출 500억원 이상, 두 사업연도 전체를 상장 상태로 보낸 종목의 FY 매출 증가율 순(분할 신설 회사의 부분 연도 기저 제외).
- 2-2 스크리너, ETF, 내부자 화면: 같은 JSON 중복 요청 0. 로컬 기준 첫 화면 0.6~0.9초(내부자 2.6초는 외부 로고 대기 포함), 표 머리 정렬 80~95ms. heldby.json과 search.json은 각각 필터, 이름 표시에 필요하고 search.json은 머리말 검색과 같은 주소라 캐시를 같이 씀. 바꾼 것 없음.
- 2-3 크롤링, 피드: 사이트맵 3개 XML 파싱 정상, 4,461 주소, 중복 0, 404 0, noindex 0, lastmod 형식 오류 0. canonical 불일치 1건(/exports-report/가 최신 보관 주소를 canonical로 가리킴)은 사이트맵에서 /exports-report/를 빼고 보관 주소만 남김. 11차, 12차 목록 9개 사이트맵 반영. feed.xml 파싱 정상, 3건, 중복 0. robots.txt 정상. llms.txt 목록 설명을 90개와 팩터 목록으로 고침.
- 2-4 종목 하위 화면 콘솔 점검: /stock/005930/(Statements, Insiders, Governance, Exports, Contracts 탭 포함), /financials/, /exports/, /contracts/, /stock/000660/, /stock/069500/, /compare/, /ko/, /ko/screener.html, /ko/compare/, /ko/insider.html을 KRW, USD 각각: 콘솔 오류 0, 화면 NaN, undefined, null, Infinity 0. 종목 페이지는 영문판만 있고 내부자, 지분은 하위 주소가 아니라 탭(#insiders, #governance)이라 탭으로 점검.
- 검증: ipo null 0, ks_data_qa CRIT 0 WARN 0, exports_check CRIT 0, exports_company_check CRIT 0, 화면 출처 표현 0.

## 2026-12-30 13차
- 1 /list/ 테마 허브 3개 추가(목록 90 → 93). 후보 중 semiconductor, defense, biotech(bio), battery(EV battery)는 이미 있어 건너뜀:
  - kosdaq-150-stocks: KOSDAQ 150 추종 ETF(229200) 보유 종목. 보유 종목이 정확히 150개일 때만 만듦(지금 150).
  - ai-stocks (Korean AI Stocks): 네이버 테마 지능형로봇/인공지능(AI), AI 챗봇, 온디바이스 AI, 의료AI 중 하나라도 든 종목 138개.
  - small-cap-stocks: 전일 종가 시가총액 3억~20억 달러(스크리너 Small 구간과 같음) 376개.
  - kospi-200은 KODEX 200 보유 종목이 198개라 지수 200종목과 정확히 맞지 않아 만들지 않음.
  - 모두 Copy Table, 사이트맵, titles.json 검색, 종목 페이지 Stock Lists 자동 연결. 지수 목록은 "listed on KOSPI and KOSDAQ" 문구를 빼도록 머리글 고침.
- 2 스크리너, ETF, 내부자 전송량(gzip 실측, 중복 요청 0):
  - 전: /screener.html 940KB(screener.json 809KB), /etf.html 399KB(etf.json 332KB), /insider.html 228KB.
  - 열 단위 파일 추가: docs/screener.c.json, docs/etf.c.json({"meta", "cols"}, collib.py). build_screener, fetch_etf가 행 단위 파일과 같이 씀. 화면은 열 단위를 먼저 읽고 없거나 깨지면 행 단위로. gzip 기준 screener 817 → 631KB, etf 333 → 270KB(약 20% 감소). 행 단위 파일을 읽는 파이썬 스크립트와 다른 화면은 그대로.
  - 영문, 한국어 스크리너는 모든 보기 탭 글자가 행 단위로 그린 것과 같음. ETF는 -0.00이 0.00으로 나오는 차이만 있음.
  - heldby.json(63KB)은 Index 필터(KOSPI 200 등)에 필요, search.json(79KB)은 내부자 화면 영문명과 머리말 검색이 같은 주소라 그대로.
- 3 접근성(axe-core WCAG 2 A/AA, /, /ko/, /screener.html, /ko/screener.html, /stock/005930/, /compare/, /ko/compare/, /exports-report/):
  - 전: 색 대비 2~6건(가입 단추, 홈 Screener 단추, 상승, 하락 알약, 꼬리말, 종목 페이지 흐린 글자), 이름 없는 링크 1(홈 지도 캔버스), 이름 없는 select 1(정렬 방향).
  - 고침: 흐린 글자 #676f85 → #8a91a3(어두운 배경 대비 4.8 이상), 파란 단추 #2f91ef → #1c6fd1(흰 글자 대비 4.95), 알약 #00843a, #d4373e, 탭 구분 글자 색, 지도 링크 aria-label(시장 지도), 정렬 select aria-label(정렬 방향). 키보드 포커스 링(:focus-visible) 추가. fv.css v=7, stock.css v=10.
  - 후: 8화면 모두 위반 0. html lang(en, ko), 이미지 alt 이상 없음.
- 4 전체 QA:
  - 사이트맵 4,468 주소, 중복 0, 404 0, canonical 불일치 0. 13차 목록 3개 반영. feed.xml 3건 정상. llms.txt 27개 주소 404 0, 목록 설명을 93개와 AI, KOSDAQ 150, 소형주로 고침.
  - 전체 HTML 내부 링크 점검에서 ETF 1곳(433970)의 홈페이지 주소가 http//www.kodex.com/(콜론 빠짐)이라 build_etfs에서 바로잡음.
  - 화면 출처 표현 0, em dash 0, ks_data_qa CRIT 0 WARN 0, exports_check CRIT 0, exports_company_check CRIT 0, ipo null 0.

## 2026-12-30 14차
- 1 스크리너, ETF 화면 공유 주소:
  - 기존: 보기(v), 필터(f, 순번), 정렬(o), 신호(s), 종목(t), 필터 탭(ft), 페이지(r)는 이미 주소에 있었음. Copy Link 단추와 통화는 없었음.
  - 실제 문제: 업종, 테마, 지수, 보유 ETF, 펀드, 운용사, 태그처럼 자료에서 만드는 선택지는 순번으로 저장돼, 한국어판(한글 이름 순 정렬)에서 열거나 다음 날 종목 구성이 바뀌면 다른 선택지가 걸렸음.
  - 고침: 그런 필터는 값으로 저장(f.industry=Semiconductors & Equipment, f.theme=Artificial Intelligence, f.idx=KOSPI 200, f.etf_iss=Samsung Asset Management). 예전 순번 주소(f=industry_70)도 그대로 열림. 통화는 cur=usd로 저장하고, 공유받은 주소의 통화가 그 화면에서 우선(저장된 설정은 바꾸지 않음, fv.js).
  - Copy Link 단추(링크 복사) 추가. 클립보드가 막히면 주소를 띄워 보여 줌. 저장한 내 스크린도 새 형식으로 저장됨.
  - 확인: 영문에서 업종 + 테마 + 지수 + USD를 고르고 복사한 주소를 한국어판 새 창에서 열면 같은 종목, USD 머리글로 나옴. ETF 운용사 필터도 영문 → 한국어 같은 결과. 콘솔 오류 0.
- 2 인쇄, PDF 저장(@media print, fv.css v=8): A4 가로, 흰 바탕 어두운 글씨, 상승, 하락 색 유지, 머리말, 메뉴, 최근 본 종목, 꼬리말, 광고, 단추, 입력창 숨김, 표 행과 차트가 쪽 사이에서 잘리지 않게. 005930 종목 페이지가 9쪽 PDF로 깨짐 없이 나옴.
- 3 정기 워크플로(12/28~12/30): 실패는 exports 1건(12/29 data.go.kr 연결 시간 초과, 다음 실행 성공), exports_company 1건(12/29 각주 규칙, 8차에 고친 뒤 성공). 나머지 실패 0.
  - 지연, 누락: GitHub 예약 실행이 하루 몇 번만 돎. 내부자 거래 전체(평일 15번 예정)는 하루 2번, 뉴스(17번)는 약 4번, 일정(평일 11번)은 2번, 공급계약(매일 07:40)은 4~5시간 늦게 실행.
  - 보완: 5분마다 깨는 crom.yml kick 단계에 보충 실행만 추가. 예약 실행은 그대로 두고 직전 실행이 오래됐을 때만 실행(내부자 거래 평일 09시 이후 90분, 뉴스 07시 이후 90분, 일정 평일 09~19시 150분, 공급계약 10시까지 그날 실행이 없으면). 각 워크플로에 concurrency 그룹이 있어 겹쳐도 하나씩 돎. 원래 예정한 횟수를 넘지 않음.
  - 나머지(스크리너, 환율, 리포트, 프로필, 번역 사전, EWY, ETF, 네이버 수급)는 정상이라 그대로.
- 4 /list/ 내부 링크: 93개 목록의 들어오는 링크 수를 셈. 업종, 테마, 팩터 목록은 종목 페이지와 목록 페이지에서 12곳 이상 연결돼 문제 없음. ETF 목록 6개만 다른 목록 페이지 6곳에서만 연결돼 고립에 가까웠음 → ETF 종목 페이지에 그 ETF가 든 목록을 ETF Lists 줄로 연결(214개 ETF 페이지). 다른 목록은 건드리지 않음.
- 5 문제 없음으로 넘긴 것: 사이트맵, 피드, robots, llms(13차와 같음), 종목 하위 화면 콘솔 32개 오류 0, 접근성 8화면 위반 0.
- 검증: ipo null 0, ks_data_qa CRIT 0 WARN 0, exports_check CRIT 0, exports_company_check CRIT 0, 화면 출처 표현 0, em dash 0. fv.js v=9.

## 2026-12-30 15차
- 1 실적, 배당 일정(/calendar.html, /ko/calendar.html):
  - 이미 있음: 실적, 배당, 경제지표 탭, 주간, 일별 이동, CSV 내보내기.
  - 추가: My Watchlist(내 관심종목) 체크. 이 브라우저의 모든 관심종목 목록에 든 종목만 표와 요일별 건수에 남김. 주소(?wl=1)와 브라우저에 기억. 관심종목이 없으면 관심종목 만들기 링크.
  - 추가: Add to Calendar(캘린더에 추가) .ics. 오늘 이후 배당기준일, 배당 지급일, 실적 발표회, 기업설명회(시각이 있으면 한국 시각으로). 관심종목 모드면 관심종목 전체, 아니면 보고 있는 주. 구글, 애플, 아웃룩에서 열림. 종목 페이지 주소 포함.
  - 관심종목 모드에서 오늘 일정이 없으면 이번 주에 일정이 있는 첫날을 엶.
  - 고친 오류 2건: 한국어판 일정의 탭, 주, 요일 링크가 영문판으로 넘어가던 것(base href 때문). 같은 배당기준일의 배당 결정이 정정 공시로 두 줄씩 나오던 8건(지급일 정정 등)은 마지막 공시만 남김(fetch_calendar, 지금 파일도 135 → 127).
  - 일정 화면이 종목 이름과 시가총액 때문에 screener.json 전체(약 2.4MB)를 받던 것을 home.json(시가총액 달러, 1주 수익률 칸 추가, gzip 약 216KB)으로. 표는 글자 단위로 같음. 실패하면 screener.json.
- 2 수출 발표 요약(/exports-report/): 품목별 YoY, MoM, 비중 표와 상위, 하위 품목, 종목 표는 이미 있음. 종목 링크만 수출 화면으로 바로 가게 고침(수출 하위 페이지가 있으면 /stock/코드/exports/, 없으면 종목 페이지 수출 칸 #exports). 월별 추이 차트는 /exports.html에 이미 있어 추가하지 않음.
- 3 종목 페이지 다음 행동:
  - Watchlist 단추가 관심종목 화면으로 넘어가 종목 페이지를 떠나던 것 → 그 자리에서 추가, 빼기(In Watchlist, 노란 별). 무료 한도가 적용될 때 목록이 차 있으면 예전처럼 관심종목 화면으로. 관심종목 화면, 최근 본 종목 줄과 같은 저장소(ks_wl).
  - Compare(같은 업종 시가총액 상위와 표, Open in Compare 한 번에)는 이미 있음. 페이지 링크 복사는 주소창으로 충분해 추가하지 않음.
- 4 자율 선정: 위 일정 화면의 관심종목, .ics와 전송량 감소(3번 항목 포함 재방문용 묶음으로 처리).
- 검증: 일정 영문, 한국어 관심종목, .ics(3건, 종일 일정 형식 확인), 종목 하위 화면 콘솔 32개 오류 0, ipo null 0, ks_data_qa CRIT 0 WARN 0, exports_check CRIT 0, exports_company_check CRIT 0, 화면 출처 표현 0, em dash 0. fv.js v=10.

## 2026-12-30 16차
- 1 내부자 거래(/insider.html, /ko/insider.html):
  - 이미 있음: Insiders, Managers, Buybacks 탭, 세 보기, 매수, 매도, 금액 필터, Export, Copy Table, Open in Screener. 최근 1주 보기 두 개는 이미 금액 순 정렬.
  - 추가: My Watchlist(내 관심종목) 체크. 관심종목(이 브라우저의 모든 목록)에 든 종목의 거래만. 주소(?wl=1)와 브라우저에 기억, 보기, 거래 구분, 금액 필터를 바꿔도 유지. 관심종목이 없으면 체크를 보이지 않음. 결과가 없으면 관심종목 거래가 없다는 안내.
  - 고친 오류: 한국어판에서 보기, 탭, 보고자 링크를 누르면 영문판으로 넘어가던 것.
  - 최근 N일 필터는 넣지 않음: 자료가 최근 몇 주분이라 보기 3개(최근, 1주)로 충분.
- 2 관심종목, 포트폴리오:
  - 추가: 백업, 복원(두 화면 아래). 관심종목과 포트폴리오를 JSON 파일 하나로 받고, 다른 브라우저나 기기에서 그 파일로 되살림. koreanstocks 백업 형식이 아니면 거절, 바꾸기 전에 목록 수를 보여 주고 확인. 영문, 한국어.
  - 관심종목 요약(평균 P/E 등)은 넣지 않음: 표의 P/E, 배당, 수익률 칸과 Compare로 충분.
- 3 자율 선정: 한국어판 링크가 영문판으로 빠지는 문제 전체 정리. 페이지들이 base href="/"라 "screener.html?s=gain" 같은 상대 주소가 영문판을 가리켰음. 한국어 홈의 신호 표 링크, 그룹의 섹터 링크, 지도와 뉴스 탭, 내부자의 Open in Screener, 로고 등. fv.js에서 한국어판이 있는 화면으로 가는 링크만 /ko/로 바꿈(누르거나 새 탭으로 열 때), English 전환 링크는 그대로. 한국어판 18화면을 훑어 영문판으로 빠지는 링크 0(전환 링크 제외), 홈, 뉴스, 지도, 그룹, 내부자, 일정에서 눌러 한국어판에 머무는 것 확인.
- 검증: 종목 하위 화면 콘솔 32개 오류 0, ipo null 0, ks_data_qa CRIT 0 WARN 0, exports_check CRIT 0, exports_company_check CRIT 0, 화면 출처 표현 0, em dash 0. fv.js v=11, ks-lists.js v=3.

## 2026-12-30 17차
- 1 뉴스(/news.html, /ko/news.html):
  - 이미 있음: 세 탭, 리포트 Time, Source 보기, 머리말 검색, RSS.
  - 추가: 검색창 하나로 헤드라인(제목 영문, 한글, 매체)과 리포트(제목, 회사, 종목코드, 증권사)를 함께 거름. 주소(?q=)에 남아 그대로 공유됨. 거르면 건수 표시(뉴스 n건, 리포트 n건).
  - 추가: My Watchlist(내 관심종목). 리포트는 종목코드로, 헤드라인은 제목에 든 회사 이름(한글명, 4자 이상 영문명)으로 찾음. 주소(?wl=1)와 브라우저에 기억. 예: SK hynix, Samsung Electronics, NAVER가 든 관심종목이면 헤드라인 23건, 리포트 4건.
  - 탭을 옮겨도 검색어, 관심종목 조건 유지. 한국어판 탭 링크는 16차 처리로 한국어판에 머묾.
  - 별도 공유 단추는 넣지 않음: 조건이 주소에 남아 주소를 그대로 보내면 됨.
- 2 지도, 그룹, 수출 통계(영문, 한국어):
  - 콘솔 오류 0, 화면 NaN, undefined 0, 같은 JSON 중복 요청 0, 한국어판 링크 이탈 0(16차 처리).
  - 지도, 그룹이 screener.json 전체(gzip 약 820KB)를 받던 것을 열 단위 screener.c.json(약 640KB)으로(fv.js의 공용 함수, 없으면 screener.json). 지도 그림과 그룹 표가 원래 파일로 그린 것과 같음(8개 화면 비교).
  - 수출 통계는 화면마다 필요한 파일만 받음(gzip 합계 약 400KB). 문제 없음.
  - 모바일 넘침: 사이트 전체가 Finviz처럼 1440px 고정 화면이라 해당 없음.
- 3 자율 선정: 관심종목, 포트폴리오, 차트 화면의 시세(ks-lists.js)도 screener.c.json, etf.c.json으로(gzip 약 1,180KB → 935KB). 화면 내용은 같음. 그 밖의 큰 개선점은 이번 점검에서 더 보이지 않음.
- 검증: 종목 하위 화면 콘솔 32개 오류 0, 한국어판 18화면 링크 이탈 0, ipo null 0, ks_data_qa CRIT 0 WARN 0, exports_check CRIT 0, exports_company_check CRIT 0, 화면 출처 표현 0, em dash 0. fv.js v=12, ks-lists.js v=4.

## 2026-12-30 18차
- 1 대형주 시가총액 오차(삼성전자 +1.25%, SK하이닉스 +3.00%):
  - 원인: 시가총액 = 주가 x DART 발행주식 총수(최근 분기, 사업보고서 기준일). 보고서 기준일 뒤의 자사주 소각, 무상증자, 유상증자, 전환 상장이 반영되지 않음. 삼성전자 DART 59.20억 주 대 거래소 58.46억 주, SK하이닉스 7.28억 주 대 7.07억 주. 우선주는 종목코드가 달라 섞이지 않음(삼성전자 거래소 주식 수는 보통주만).
  - 확인: 네이버 증권 통합 정보의 시가총액 / 같은 응답의 최근 종가(dealTrendInfos) = 거래소 상장주식수(ops/probe.py로 필드 확인). 삼성전자 58.46억 주, SK하이닉스 7.07억 주로 이투데이 시가총액과 일치.
  - 수정(fetch_naver_stock, build_screener): 네이버 종가를 mvc로 저장. 네이버 종가가 이 행의 현재가나 전일 종가와 1% 안에서 같을 때(같은 날 시가총액 확인), 시가총액 500억 원 이상, DART와 0.3% 넘게 다르면 거래소 주식 수로 시가총액, P/B, P/S, 자사주 비율을 계산. 보정 648종목(로그 '상장주식수 보정'). 주식 수가 15% 넘게 바뀐 종목(무상증자 등)은 보고서 EPS가 옛 주식 수 기준이라 네이버 EPS(같은 부호)로.
  - 결과: 삼성전자 1,029.53조 원, SK하이닉스 794.44조 원(이투데이와 같음). Ycchem처럼 무상증자 뒤 시가총액이 절반으로 나오던 소형주도 바로잡힘(Ycchem 1,010만 주 → 2,022만 주). ks_data_qa CRIT 0 WARN 0.
  - 중간에 변수 이름 충돌로 스크리너 한 번 실패(52769759933, 자료는 직전 것 유지), 바로 고쳐 다시 실행해 성공.
- 2 검색 노출 대응:
  - ETF 크롤링 경로: ETF 1,206개 페이지가 목록 6개(각 50개)와 같은 분류 ETF 8개에서만 연결돼 있었음. /list/all-korean-etfs/(분류 30개, 1,206개 전부, AUM, 보수, 1년 수익률) 새로 만들고 사이트맵, 목록 첫 화면, llms.txt에 넣음. ETF 스크리너(/etf.html, /ko/etf.html)에 정적 ETF 목록 링크 줄(표가 스크립트로만 그려져 정적 링크가 0이었음). 모든 ETF 페이지의 ETF Lists 줄에 All Korean ETFs 링크(1,206개).
  - /vip.html: 사이트맵에 없음, noindex, 스크리너로 즉시 이동. 내부 링크는 상장폐지 옛 페이지 7곳의 옛 메뉴에만 남아 있어 스크리너로 바꿈.
  - 종목 페이지 중복감: 정적 본문의 템플릿 공통 줄 비중 약 20%, 회사 소개 중앙값 635단어(소개 없는 종목 8곳), 고유 내용은 충분. 대신 번역 소개문에 남아 있던 원문 메모성 문구를 정리(종목 페이지 기준 275곳 중 254곳, 남은 21곳은 숫자가 든 정보성 문장): "(unit not stated)", "(period not specified)", ", listed alphabetically", ", without naming the peers", ", though no figure is given", 숫자 없이 "공개되지 않음"만 말하는 문장 등. 그래서 비게 된 항목은 지움. 숫자가 든 정보성 문장은 유지.
  - 스크리너 → 종목 상세, CSV, 공유 동선: 실사용 기록에서 마찰이 보이지 않아 그대로.
- 검증: 종목 하위 화면 콘솔 32개 오류 0, ipo null 0, ks_data_qa CRIT 0 WARN 0, exports_check CRIT 0, exports_company_check CRIT 0, 화면 출처 표현 0, em dash 0. 목록 94개.

## 2026-12-30 19차
- 1 IndexNow(Bing 등) 일괄 제출: i18n 워크플로를 indexnow_all로 실행(52777670603). 사이트맵 전체 4,476건(ETF 1,206, /list/ 98개 전부, 종목과 하위 페이지, 비교 페이지, 정적 화면) 한 번에 제출, 응답 HTTP 200. 평소처럼 이후 바뀐 페이지는 i18n 실행마다 자동 제출.
- 2 내 스크린 변화(/screener.html, /ko/screener.html, /etf.html 같은 코드):
  - 저장한 내 스크린과 조건(필터, 신호, 종목)이 같은 화면을 열면, 직전 자료일 결과와 비교해 위에 한 줄: "Chips since Dec 29: 3 new, 1 removed" / "Chips 12월 29일 대비: 신규 3, 제외 1"과 종목 링크(최대 12개씩). 표의 새 종목 티커 옆에 NEW(한국어 신규) 표시.
  - 정렬, 보기, 통화, 페이지는 비교 조건에서 뺌(같은 스크린으로 봄). 이 브라우저에만 저장(ks_scr_snap, 스크린 30개까지). 처음 연 날은 기록만 하고 표시 없음.
  - NEW 표시는 CSS로 그려 Copy Table, CSV에 섞이지 않음. 공유 주소, Copy Link와 무관.
- 3 수출 발표 공유 이미지(1200x630 PNG, sharepng.py):
  - 왼쪽 품목별 전년 대비 막대(수출액 상위 8개), 오른쪽 가장 큰 품목의 수출 추정 상위 5개 종목, 아래 koreanstocks.net. 영문(share.png), 한국어(share-ko.png).
  - 산출물: docs/exports-report/2026-12-20/share.png, share-ko.png, 최신 복사본 docs/exports-report/share.png, share-ko.png. 발표 페이지의 og:image도 이 이미지.
  - 새 발표(1/1 12월 전체 포함)가 나오면 i18n 실행 때 자동 생성. 한국어 글꼴이 없을 때만 그 실행에서 fonts-noto-cjk 설치, Pillow 설치 추가(i18n.yml). 같은 그림이면 파일을 바꾸지 않음.
  - feed-latest.txt에 이미지 주소 두 줄(Image: ...) 추가. 자동 게시 없음.
  - 같이 고친 것: 발표 한 줄 요약과 설명의 "Customs data" 문구, 수출 종목 목록 설명의 "from customs data" 삭제. 종목 소개의 자료 근거 문장("These figures are based on ...", "Bases include ...", ", as estimated by the company from customs data", "... is not shown because ...") 정리.
- 4 질문형 허브 "Korean suppliers to ...":
  - 규칙 파일 ops/supplier_hubs.json. 공급계약 공시의 계약상대방 이름을 법인 표기, 괄호, 공백을 뺀 뒤 names와 정확히 같을 때만(괄호 속 영문명도 같은 규칙). 자회사, 해외법인, 다른 이름은 넣지 않음. 2023년 이후 공시, 상장 중인 종목, 고객사 자신은 제외. 3곳 미만이면 만들지 않음.
  - 1차 공개: Samsung Electronics 46곳, SK hynix 33곳, Hanwha Aerospace 21곳, KHNP 26곳(합계 126곳). 최근 계약 순, 칸: 계약 수(종목 공급계약 화면 링크), 최근 계약일, 최근 금액, 합계, 최근 계약명.
  - Tesla(1건), Apple, Nvidia(0건)는 공시 상대방에 직접 이름이 나온 회사가 3곳 미만이라 만들지 않음.
  - 사이트맵, 목록 첫 화면(By Customer), titles.json 검색, 종목 페이지 Stock Lists, llms.txt 연결. 목록 94 → 98.
- 검증: 종목 하위 화면 콘솔 32개 오류 0, 스크린 변화 영문, 한국어 오류 0, ipo null 0, ks_data_qa CRIT 0 WARN 0, exports_check CRIT 0, exports_company_check CRIT 0, 화면 출처 표현(DART, customs data) 0, em dash 0.
- 커밋: 0f92d79eb1(19차 본 작업), IndexNow 실행은 i18n 52777670603.

## 2026-12-31 사용자 지시(개선 가능한 것 모두, 정확성 유지)

- 제안 1 실행: 시가총액 상위 20 종목 title을 StockAnalysis 형식으로 시험. 예: Samsung Biologics (KRX:207940) Stock Price, Chart & News | koreanstocks. 21위 이하는 기존(회사명 (코드.KS) Stock Price and Quote). 1/14 무렵 상위 20과 21~100위 CTR 비교.
- 제안 3 확인: 최대주주 이름 로마자 표기는 이미 바로잡혀 있음(YM Tech 최대주주 Cactus Buyout No. 9 Investment Association). 종목 페이지 전체에서 je N Ho, Tujajohap, Hapjahoesa류 로마자 0.
- 제안 2 실행: GSC URL 검사에서 색인 생성 요청 6건. 제목을 바꾼 /stock/006400/, /stock/207940/, /stock/005380/, /stock/373220/(모두 색인됨, 새 제목 반영용), 색인 안 된 허브 /insider.html, /map.html(검사 결과 Google에 알려지지 않은 URL, 사이트맵 sitemap-pages.xml에는 있음). 발견됨 미색인 목록 앞쪽에 calendar.html, charts.html, ko/insider.html도 있음(다음 요청 후보).
- 배포 확인: /stock/005380/ title Hyundai Motor (KRX:005380) Stock Price, Chart & News, JSON-LD Corporation과 BreadcrumbList, 시세 정상.

## 2026-12-31 20차
- 1 스크리너 GA4 계측(/screener.html, /etf.html, /ko/ 같은 코드):
  - screener_export, share(copy_link)에 맥락을 붙임: mode(stock, etf), lang(en, ko), tab(보기), signal, sort(-pe처럼), filters(필터 키:선택지 키, 예 industry:Semiconductors & Equipment, 100자 이내), filter_count, tickers(직접 넣은 종목 수만, 목록은 보내지 않음), currency, rows.
  - 새 이벤트 screener_filter: 조건(필터, 신호, 종목, 보기, 정렬)이 바뀌고 3초 동안 그대로일 때 한 번, 같은 조건은 다시 보내지 않음. 조건이 하나도 없으면 보내지 않음.
  - 확인: 반도체 업종 + 정렬 -pe에서 CSV, 링크 복사 때 위 값이 그대로 들어감(rows 176). 영문, 한국어 같음.
  - GA4 관리 화면에서 맞춤 측정기준 등록이 필요(아래 수동 단계).
- 2 질문형 허브 확장(ops/supplier_hubs.json, 같은 엄격 규칙: 공시 계약상대방 이름 정확히 일치, 자회사, 해외법인 제외, 2023년 이후, 3곳 이상):
  - 새로 16개: Hyundai Motor 11, LG Energy Solution 3, Samsung SDI 9, Samsung Display 18, Doosan Enerbility 12(옛 이름 두산중공업(두산에너빌리티) 표기 포함), POSCO 10, HD Hyundai Heavy Industries 6, Hanwha Ocean 14, Samsung Heavy Industries 9, Hyundai Rotem 16, Hanwha Systems 17, LIG Defense & Aerospace(LIG Nex1) 18(새 상호 엘아이지디펜스앤에어로스페이스 표기 포함, 같은 종목코드 079550), Korea Aerospace Industries 9, Korean Defense Contractors With DAPA Contracts 24, KEPCO 26, LG Electronics 9.
  - 규칙에 넣었지만 3곳 미만이라 만들지 않음: Kia 2, Samsung Biologics 2.
  - 허브별로 실제로 걸린 계약상대방 원문 표기를 모두 확인(예: POSCO는 '주식회사 포스코', '(주)포스코'만, 포스코이앤씨, 포스코홀딩스는 안 걸림).
  - 재무, 수출 기반 목록(3년 연속 배당 증가 등)은 원자료로 연속 증가를 확인할 수 없어 만들지 않음.
  - 목록 98 → 114. 사이트맵, 목록 첫 화면(By Customer), titles.json 검색, 종목 페이지 Stock Lists, llms.txt(허브 20개 링크) 연결.
  - IndexNow: 이번 배포에서 바뀐 1,780개 주소(새 허브 포함) 제출, HTTP 200(i18n 52869885006).
- 3 네이버 서치어드바이저 준비 상태:
  - 이미 있음: 영문, 한국어 첫 화면의 naver-site-verification 메타(사이트 소유 확인용), robots.txt는 모든 수집기 허용(User-agent: *, Yeti 포함, 화면 주소의 조건 쿼리만 막음), 영문, 한국어 화면의 hreflang en, ko 쌍.
  - 보완: 사이트맵에 빠져 있던 한국어 화면 4개 추가(/ko/etf.html, /ko/news.html, /ko/calendar.html, /ko/charts.html, 한국어 주소 7 → 11). hreflang x-default(영문) 추가(11개 화면과 ETF 스크리너, 한국어판에도 같이).
  - 수동 단계(화진 님 또는 피클, 계정 필요): 네이버 서치어드바이저에서 사이트 등록 여부 확인, 요청 > 사이트맵 제출에 https://koreanstocks.net/sitemap-pages.xml(필요하면 sitemap.xml도), 요청 > RSS 제출에 https://koreanstocks.net/feed.xml, 요청 > 웹 페이지 수집에 /ko/, /ko/screener.html, /ko/etf.html, /ko/exports.html, /ko/insider.html.
  - GA4 수동 단계: 관리 > 맞춤 정의 > 맞춤 측정기준(이벤트 범위)으로 mode, lang, tab, signal, sort, filters, currency, 맞춤 측정항목으로 rows, filter_count, tickers 등록. 등록 전 값은 보고서에 나오지 않음(등록 뒤부터 집계).
- 검증: 사이트맵 4,496 주소, 중복 0, 404 0. 종목 하위 화면 콘솔 32개 오류 0, 스크린 변화 영문, 한국어 오류 0, ipo null 0, ks_data_qa CRIT 0 WARN 0, exports_check CRIT 0, exports_company_check CRIT 0, 화면 출처 표현 0, em dash 0.
- 커밋: a46dd1dece, e48b1a7e54(LIG 상호 변경 반영).

## 2027-01-01 월간 수출 실적(최근 13월) 표 가운데 배치 (화진 님 지시)
- 문제: 수출 화면의 13개월 표(.m13, 제목 .m13h, 각주 .m13n)가 max-width 860px에 margin auto가 없어 페이지 왼쪽에 붙고, 위 차트(873px 틀, 가운데)와 어긋남.
- 고친 것(CSS만, 데이터, 계산, 문구 그대로): 제목, 카드, 각주를 차트 틀과 같은 873px로 가운데(margin auto), 제목과 각주는 카드 왼쪽 선에 맞춤. 표는 table-layout fixed(월 열 11%, 숫자 6열 같은 폭), 셀 좌우 여백 12 → 16px, 월간 그룹과 12개월 누적 그룹 사이, 월 열과 월간 그룹 사이에 구분선. 잠정 행 강조와 각주 유지. 리포트(.rw .m13)도 같은 여백, 열 폭, 구분선.
- 확인: 1920, 1440, 1366, 1280px와 모바일(1440 고정 폭 축소) 모두 표, 제목, 각주 중심 = 차트 틀 중심, 가로 넘침 0. 탭 수출입, 10일 잠정, 업종별, 품목별(HS), 국가별 같은 CSS. 리포트는 본문 1000px 안에서 다른 표들과 좌우 일치(수출입, 국가별 표는 문제없어 그대로). 라이브 /ko/exports.html?v=tr: 차트 틀, 제목, 카드, 각주 중심 모두 600(페이지 1200 기준).
- 커밋 09b161dc89, Pages 53088384934 성공.

## 2027-01-01 국가별 수출입, 월간 수출 실적(최근 13월) 표
- 국가별 수집: 관세청 국가별 수출입실적(15101612, nationtrade) 원자료 expDlr, impDlr, balPayments를 나라(statCd)별 월간으로 docs/exports_nation.json에 저장(2023-01부터 47개월, 250개 코드, 11,045행). 매 실행 최근 12개월을 다시 받아 12월처럼 늦게 공표되는 달은 나오는 대로 자동으로 들어옴(지금 최신 2026-11, 202612는 0행이라 없음). 이 API가 실패해도 나머지 수출 갱신은 그대로 진행(이전 자료 유지).
- 영문명: exports_countries.json(ISO 코드 → 영문, AN Netherlands Antilles, RK Overseas Koreans, Z1 International Monetary Fund, ZZ Other 포함). 영문 화면에 한글 국가명 0.
- 묶음: 회원국이 분명한 ASEAN(10: 브루나이, 캄보디아, 인도네시아, 라오스, 말레이시아, 미얀마, 필리핀, 싱가포르, 태국, 베트남, 2025년 가입한 동티모르 제외), EU(27)만. 산업부 9대 지역 중 중동, 중남미, CIS는 구성국 정의를 확인할 수 없어 묶지 않음. 중국은 홍콩, 마카오 제외(따로 표시).
- 검증(exports_check CRIT): 달마다 나라 합 수출, 수입 = 수출입총괄(1천 달러 이내), 나라별 무역수지 = 수출 - 수입, 중복, 영문명 한글, 지역 정의. 47개월 모두 통과. 2026-11 미국 26,235,820,690달러(262.4억), 중국 30,607,767,650달러(306.1억), 합 121,673,762,603달러 = 총괄과 같음.
- 산업부 발표와 비교: 12월, 연간 지역별은 12월 국가별이 아직 공표 전이라 대조 불가(공표 뒤 자동 반영, 연간 표는 12개월이 모두 들어오면 자동 표시). 참고로 11월 관세청 기준 ASEAN(10) 223.2억 +114.0%, EU(27) 66.8억 +25.1%.
- 화면: /exports.html, /ko/exports.html 새 탭 By Country(국가별): 달 선택, 수출, 수입, 무역수지, 전년 대비, 수출 비중, 상위 52개(묶음 포함), 선택한 나라 월간 차트. /exports-report/2026-12-full/ Exports by Destination, November 2026(최신 달 명시, 발표 달보다 늦게 나온다는 한 줄), 상위 15개.
- 월간 수출 실적 (최근 13월) 표(화진 님 레퍼런스 형식): 월(YY.MM, 확정 전 달 *), 월간 수출액, YoY, MoM, 12개월 누적 수출액, 누적 YoY, 누적 MoM(소수 1자리, + 초록, - 빨강), 둥근 테두리 카드, 그룹 머리글, 잠정 행 강조, 각주 * Provisional as of end-December(한국어 ※ *12월 말 기준 잠정치). 색은 사이트 어두운 화면에 맞춰 연회색, 크림색을 어두운 회색, 어두운 베이지로 옮김. 계산은 모두 코드(누적 YoY = 누적/12개월 전 누적 - 1, 누적 MoM = 누적/전월 누적 - 1).
  - 위치: 수출입(전체), 10일 잠정(품목 선택), 업종별 월간, 품목별 월간(HS, 화장품 hs_cosmetics 등), 국가별(나라, 묶음 선택) 탭마다 선택 항목으로 바뀜. 리포트: 전체 표와 품목 10개 펼침 표.
  - 확인: 전체 26.12* 141,298 / +103.3 / +16.1 / 누적 1,193,111 / +68.2 / +6.4, 25.12 누적 709,330(2025년 연간과 같음). 화장품(HS 33 전체) 26.11 1,371 / +52.0 / +1.2 / 누적 14,331 / +32.9 / +3.4. 레퍼런스 이미지 값(26.11 395 등)은 범위가 다른 자료라 형식만 따름. HS, 업종별 12월은 관세청 월간 확정(1월 중순) 뒤 자동으로 생김.
- 수출 화면 설명문의 'customs data', '관세청 수출통계' 출처 표현 제거, 수입, 무역수지, 국가별 언급 추가.
- 검증: exports 53085080314, 53085530773 성공(CRIT 0, WARN 16), i18n 53085779842 성공(IndexNow 4건 HTTP 200), Pages 8873b599a2, c6b6bfbe56 성공, 라이브 리포트 13개월 표와 국가별 표 확인.
- 커밋: aea5e121a8(국가별 수집, 검증), 41d57169f1(자동 수집 데이터), 8873b599a2(13개월 표, 국가별 화면, 리포트), c6b6bfbe56(설명문).

## 2027-01-01 수입, 무역수지 추가 (화진 님 승인)
- 수집: fetch_exports.py fetch_trade()가 관세청 수출입총괄(15102108, Newtrade) 원자료 expDlr, impDlr, balPayments를 월별로 docs/exports_trade.json(ym, exp, imp, bal, 달러)에 저장. 처음 한 번 2010-01부터 전체(204개월), 이후 매 실행 최근 12개월(정정 반영), 진행 중인 달 제외. exports.yml git add에 추가. 수기 입력 없음.
- 검증(exports_check): 무역수지 = 수출 - 수입(1달러 이내), 수출 = C 총계(같은 달), 값 없음, 0 이하, 중복, asof를 CRIT로. A 월간과 2% 넘게 다르면 WARN.
- 대조(반영 전 통과): 12월 수입 79,720,063,287달러(797.2억, +39.0%), 수지 61,578,131,588달러(615.8억). 연간 수입 7,882.8억(발표 7,883억, +24.7%), 수지 4,048.3억(발표 4,048억), 수지 증가 3,274.0억(보도 3,274억), 수출 1조 1,931.1억. 모두 일치.
- 화면: /exports-report/2026-12-full/에 Exports, Imports and Trade Balance 표(12월, 전년 같은 달)와 연간 표(2026, 2025), /exports.html, /ko/exports.html에 새 탭 Exports and Imports(수출입, 무역수지): 최근 36개월, 연도별 합계(연중이면 같은 기간끼리 비교), 수출, 수입, 무역수지 차트(음수 축 지원, 기존 차트는 그대로). 월간 발표(full)에만 붙고 10일, 20일 발표에는 없음(수출입총괄에 구간 값이 없음). 앞으로 월간 갱신 때 자동.
- 국가별: 같은 키로 nationtrade 호출이 이번 실행에서 정상(resultCode 00)으로 바뀜(활용신청 승인 반영으로 보임). 매 실행 로그에 사용 가능 여부만 남기고 저장, 표시는 하지 않음(지시대로 지역별 수치는 다음에).
- 검증: exports 53084009166 성공(CRIT 0, WARN 16), i18n 53084262888 성공(IndexNow 4건 HTTP 200), Pages b2b4750bc0 성공, 라이브 리포트 수입, 수지 표 확인.
- 커밋: b33f783c7b(코드, 화면), b2b4750bc0(자동 수집 데이터와 리포트).

## 2027-01-01 12월, 연간 잠정 수출통계 반영 (화진 님 지시)
- 수출통계 갱신 실패(run 52988818821, 1일 00:15 KST, CRIT C에 asof 이후 달 202612) 원인: 1일 0시 직후 실행에서 총괄(C) API는 12월 총계를 먼저 내줬고 성질별(B1)은 아직 11월까지라, 검증의 진행 중인 달 차단에 걸림. 검증식은 정상이고 수집이 문제라 fetch_exports.py에서 B1에 아직 없는 달의 C는 저장하지 않게 고침(다음 수집에서 같이 받음). 커밋 0678d2fb3e.
- 같은 워크플로의 연결 시간 초과 실패(12/29, 12/30, 오늘 재실행 1회, 최근 7회 중 3회)에 대비해 요청을 5회, 간격 15~60초, 연결 대기 20초로 바꿈. 커밋 9df09d57a3.
- 재실행(run 53078149086) 성공: 관세청 12월 월간 잠정치(A full) 반영, /exports-report/2026-12-full/ 생성, share.png, share-ko.png, og:image, feed-latest 자동 생성(21차 자동화가 실제 발표에서 그대로 동작). 커밋 721d7badb6.
- 12월 리포트에 연간 표 추가(같은 A 자료 1~12월 월간치 합, 12개월이 모두 있는 품목만): 2026년 $1,193.1B(2025년 $709.3B, +68.2%), 설명문과 피드에도 연간 한 줄. 커밋 d82d52f810.
- 공식 발표와 대조: 12월 수출 1,413.0억 달러 +103.3%, 연간 1조 1,931.1억 달러 +68.2%로 산업통상부 발표(1,413.0억 +103.3%, 1조 1,931억 +68.2%)와 일치. 품목은 관세청 성질별 분류라 산업부 MTI 분류와 정의가 달라 값이 조금 다름(12월 반도체 746.2억 vs 744.5억, 컴퓨터 주변기기 108.0억 +395.3% vs 컴퓨터 106.7억 +421.9%, 연간 반도체 5,361.8억 vs 5,341.9억). 관세청 원자료 값을 유지하고 산업부 값으로 덮지 않음.
- 반영하지 않은 것: 9대 지역별, 산업부 20대 품목 표, 수입, 무역수지. 사이트 수출 자료(관세청 data.go.kr)에 지역, 수입 항목이 없고, 산업부 보도자료 원문(motir.go.kr)은 이 환경에서 열리지 않아 원문 표 대조 불가. 수기 입력은 0오류 원칙상 하지 않음.
- 보완 대조(피클 전달 산업부 원문 수치): 총액은 월간, 연간 모두 같고(12월 1,413.0억, 연간 1조 1,931억), 수출입총괄 API 12월 수출 141,298,194,875달러도 같음. 품목 차이는 분류 정의 차이뿐(관세청 성질별 vs 산업부 MTI: 연간 반도체 5,361.8억 vs 5,342억, 컴퓨터 주변기기 647.5억 vs 컴퓨터 629억, 승용차 671.2억 -2.1% vs 자동차(상용차 포함) 711억 -1%, 석유제품 705.5억 vs 701억). 사이트 값 오류 없음.
- 수입, 무역수지 자동 수집 판단: 가능. 이미 쓰는 수출입총괄 API(15102108, Newtrade)에 impDlr, balPayments가 있고 12월 값이 산업부 발표와 같음(수입 79,720,063,287달러 = 797.2억, 수지 61,578,131,588달러 = 615.8억). 지금은 expDlr만 저장. 필요하면 fetch_exports에서 같이 저장해 리포트에 수입, 수지 칸 추가 가능(이번에는 판단만, 반영 안 함).
- 지역별 판단: 현재 키로는 불가. 관세청 국가별 수출입실적 API(nationtrade)는 게이트웨이 30 등록되지 않은 서비스키. data.go.kr에서 그 API 활용신청(화진 님 계정, 무료)을 하면 같은 키로 자동 수집 가능. 그 전에는 수기 입력하지 않음.
- 확인용으로 ops/probe.py를 위 점검으로 바꿈(키 미출력, probe run 53080096278).
- 검증: exports_check CRIT 0 WARN 16(2회), 재실행 run 53079392435 성공(변경 없음). IndexNow: 리포트 2개 주소 포함 15건 HTTP 200(i18n 53078670290). 라이브 /exports-report/2026-12-full/ 연간 표 확인.

## 2026-12-31 21차
- 1 12월 전월 수출 발표(2027-01-01) 자동화 사전 점검(임시 복사본에서만, 라이브 데이터는 건드리지 않음):
  - 예상 형식 샘플(202612 full, 20일치 x 1.45)로 build_exports_report → /exports-report/2026-12-full/ 생성, share.png, share-ko.png(제목 "Korea exports, December 2026", "한국 수출, 2026년 12월", 품목 막대, 반도체 상위 5종목, 출처 문구 없음) 정상, og:image 연결, /exports-report/ 첫 화면도 새 발표로 바뀜.
  - build_feed: feed-latest.txt 첫 줄 수출 요약과 Image 두 줄 정상. IndexNow(--dry): /exports-report/2026-12-full/, /exports-report/ 2건이 제출 대상으로 잡힘, noindex 아님. 사이트맵은 i18n의 build_stocks가 새 폴더를 자동 추가.
  - 고친 것: exports.yml에 pillow와 한국어 글꼴 설치(새 발표 이미지가 없을 때만)를 넣어, 발표 첫 커밋부터 공유 이미지와 og:image가 같이 나가게 함(전에는 다음 i18n 실행까지 최대 약 15분 이미지 없음).
  - 자동: 수출 수집(exports.yml 매일 10:10, 16:10 KST) → 보고서, 이미지, 검증(exports_check CRIT이면 커밋 안 함) → i18n(15분마다) 사이트맵, 피드, IndexNow.
  - 수동: 공유 게시만(화진 님). 참고: data.go.kr API에 월간 확정치가 올라오는 시점은 산업부 1일 발표보다 늦을 수 있어, 1일 당일이 아니라 API 반영 뒤 첫 수집 회차에 페이지가 생김. 빨리 확인하려면 exports.yml 수동 실행.
- 2 영문 화면 점검(홈, 스크리너, ETF, 종목, /list/, /exports-report/, 뉴스, 내부자, 캘린더 등, 1200·1280·1440px):
  - 고친 것: 공급사 허브와 export-stocks 표가 1280px에서 화면 밖으로 밀리던 것(최대 1,960px) → 계약명, 주요 수출품, 회사명 칸 줄바꿈 + 표 가로 스크롤 상자. 목록 119개 모두 1280px에 맞음.
  - 홈 시장 지표 5칸이 1200~1400px 화면에서 좌우로 45px 잘리던 것 → 그 폭에서만 칸 간격 축소.
  - ETF 종목 스냅숏 첫 표의 긴 값(분류, 운용사 등) 때문에 1280px에서 가로 스크롤이 생기던 ETF 109개 → 긴 값은 말줄임 + 마우스 올리면 전체(1개만 남음: 475630, 가격 100만원대 머니마켓 ETF의 Day Range, 10px).
  - 영문 뉴스의 출처 표시에 한글 두 글자(강원, 더팩 등)가 나가던 것 → 영문 이름, 약자 추가, 모르는 출처는 NW.
  - 이상 없음: 남은 한글(언어 전환 '한국어' 제외) 0, 빈 섹션 0, 내부 링크 깨짐 0(약 2.5만 링크). 모바일은 고정 폭(1440) 설계라 손대지 않음.
- 3 질문형 허브 5개 추가(같은 엄격 규칙, 계약상대방 원문 표기 전부 확인): Samsung C&T 15, Hyundai E&C 16(컨소시엄, '외 n개사' 표기는 제외), KT 12(케이티앤지, 케이티클라우드 등 제외), LG Uplus 17(엘지유플러스, LG유플러스 두 표기), Korean Studios With Netflix Contracts 7(Netflix Worldwide Entertainment, LLC만). 목록 114 → 119, 사이트맵, /list/, llms.txt(허브 25개) 연결.
  - 보류: 조달청, LH, 국가철도공단, 한국도로공사 등 공공기관(질문형 검색 수요 낮음), BOE(중국 법인이 여러 이름으로 나뉘어 한 회사로 묶을 수 없음).
  - IndexNow: 3,176개 주소 제출(ETF 페이지 1,206개, 새 허브 포함), HTTP 200(i18n 52978512402).
- 4 ks_data_qa: 2,558종목 CRIT 0, WARN 0(002410 포함 새 CRIT 없음).
- 검증: ipo null 0, exports_check CRIT 0, exports_company_check CRIT 0, 출처 표현 0, em dash 0. 라이브 /list/korean-suppliers-to-lg-uplus/ 17곳 확인.
- 커밋: 9d772af757, 배포 pages build 52978448384 성공.

## 2026-12-31 일일 성장 업무

- 해외 실제 이용자(GA4, 12/30 하루): 엄격 기준 1명(Montreal, 캐나다, 참여 세션 1, 1분 44초). 같은 날 AI Assistant 채널 1세션 1분 44초, /stock/067900/(Y-entec) 1분 44초 이벤트 4건으로 수치가 일치. 제외: (not set) 국가 1명(25초), Council Bluffs(데이터센터), 미국 Glenview, 인도 Hyderabad(비참여 0~1초). 전일(12/29) 0명. 채널: Direct 19, AI Assistant 1, Organic Social 1, google/organic 0.
- 28일(12/3~12/30): 활성 228, 참여 세션 128 중 한국 97, 해외 31. 미국 99명 중 참여 10(평균 3초).
- 한국(12/30): 활성 9, 참여 세션 8, 평균 4분 45초. /ko/screener.html 6명 6분 34초.
- Search Console: 12/29(최신) 클릭 0, 노출 17, 순위 19.2. 12/28 클릭 0, 노출 34, 순위 23.4. 국가(12/29): 미국 12(26.3위), 폴란드 2, 멕시코 1, 말레이시아 1, 인도 1. 검색어: samsung stock 1위(노출 1), samsung biologics 2위, krx: 373220 3위. 페이지: /stock/005930/ 1.0위 노출 2, /stock/373220/ 2.3위 노출 3. 28일(12/2~12/29) 클릭 18, 노출 4.18천, CTR 0.4%, 순위 11.8.
- 색인(보고서 12/28 기준): 생성 2.54천, 미생성 1.29천(발견됨 미색인 1,264, 대체 표준 21, robots 3, 리디렉션 2).
- 벤치마크: Finviz MU 스냅숏의 배당 칸(Dividend Est. 0.75 (0.11%), Dividend TTM, Ex-Date, Gr. 3/5Y, Payout)은 모두 주당 값이고 배당 차트 보기(?ty=dv)로 연결. StockAnalysis 삼성전자 배당 하위 페이지 /quote/krx/005930/dividend/ title Samsung Electronics (KRX:005930) Dividend History, Dates & Yield, 표 열 Ex-Dividend Date, Cash Amount, Record Date, Pay Date 20행.
- 한 일: 해외 이용자가 들어온 /stock/067900/ 스냅숏 Dividend FY에 1,809,965,900(공시 주당배당금 칸에 배당총액이 적힌 값)이 그대로 나가던 것을 고침. 주당배당금이 주가의 25%를 넘으면 표시하지 않음(스크리너 Dividend % 규칙과 같음). 해당 6종목: 067900, 015360, 001130, 035810, 134380, 381970. 커밋 976d614d, 6f47781b(동시 실행된 i18n 빌드가 덮어써 다시 반영).
- 제안: 1) 종목별 배당 하위 주소 /stock/<code>/dividend/(StockAnalysis 형식, calendar.json 배당 결정 공시 기반) 2) 메인 페이지 05930 등 1~3위 노출 페이지 meta description을 숫자 우선으로(상위 20 포함) 3) AI Assistant 유입 대비 llms.txt에 종목 페이지 하위 주소 안내 추가.

## 2027-01-01 일일 성장 업무

- 해외 실제 이용자(GA4, 12/31 하루): 참여 사용자 4명(미국 Port Orchard 20초, Sandy Springs 45초, Springfield 19초, 인도 Hyderabad 7초), 도시별 평균 단순평균 약 23초. 제외: Glenview 3, Council Bluffs 1, Karachi 1, (not set) 1(모두 비참여). 전일(12/30) 1명(Montreal 1분 44초). 소스: direct 19세션, chatgpt.com/ai-assistant 4(참여 2, 8초), ig/social 3, m.facebook.com 1, google/organic 0.
- 페이지(12/31 전체): / 10명 4초, /screener.html 5명 5분 13초, /stock/040160/ 2명 10초.
- 28일(12/4~12/31): 활성 234, 참여 세션 136 중 한국 101, 해외 35. 미국 98명 중 참여 13(평균 4초).
- 한국(12/31): 활성 9, 참여 세션 6, 평균 4분 47초.
- Search Console: 12/30(최신 완결) 클릭 0, 노출 8, 순위 8.8. 12/29 노출 17, 19.2. 12/31 잠정 노출 4, 6.8. 국가(12/30): 미국 5(10.4위), 아르헨티나, 폴란드, 호주 각 1. 검색어: how much is samsung worth 1위, hymtf stock price 1위(/stock/005380/ 노출 3, 1.0위), samsung stock 4위, hyundai motor group ticker 2위(12/31). 28일(12/3~12/30) 클릭 18, 노출 4.18천, CTR 0.4%, 순위 11.7. 색인(12/28 기준) 생성 2.54천, 미생성 1.29천(변화 없음).
- 벤치마크: Finviz 홈(신호 표, Headlines, Earnings Release, Insider 표) 우리 홈과 구성 동일 확인. StockAnalysis 현대차 /quote/krx/005380/ title Hyundai Motor Company (KRX:005380) Stock Price, Chart & News, 영문 News 헤드라인 20건, HYMTF 등 미국 OTC 심볼 언급 없음.
- 한 일: 머리말 시장 상태가 1/1 휴장일에 Market Open으로 나가던 것 수정(docs/fv.js). 확인된 휴장일만 반영: 2026-12-31(연말 휴장), 2027-01-01, 02-08, 02-09, 03-01, 05-03, 05-05, 07-19, 09-14~16. 1/4 첫 거래일 10:00 개장 반영. 커밋 23cd3cde, 라이브 /ko/ 장 마감 표시 확인, 콘솔 오류 없음. 부처님오신날, 광복절, 개천절, 한글날, 성탄절 대체공휴일과 2027 연말 휴장은 확인 못해 미반영.
- 제안: 1) /stock/005380/ 등 미국 OTC 심볼 검색(hymtf) 대응, OTC Markets에서 확인된 심볼만 Listing 줄에 표기 2) 종목 페이지 영문 뉴스 헤드라인 보강(StockAnalysis News 섹션) 3) 홈 / 체류 4초 개선: 첫 화면 신호 표 종목 링크에 Finviz식 호버 미니 차트 여부 측정 후 복제 검토.
