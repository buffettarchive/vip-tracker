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
