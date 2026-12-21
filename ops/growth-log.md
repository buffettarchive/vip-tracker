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
