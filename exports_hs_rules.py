"""exports_hs_rules.py - 공시 제품명에서 HS6 후보를 찾는 규칙 (수출통계 2단계)

각 규칙: (id, 정규식, [HS6], 한글 이름, 영문 이름)
- 정규식은 사업보고서 '주요 제품' 절과 '사업의 개요' 앞부분 글에 적용한다.
- HS6는 관세청 HS부호 2026 파일(data.go.kr 15049722)에 있는 코드만 쓴다 (ops/exports_company_check.py가 확인).
- 관세청 시군구별 품목별 API는 HS 6단위만 받으므로 6자리로 적는다.
- 규칙에 걸린 HS6는 후보일 뿐이고, 공장 시군구의 실제 수출액이 회사 매출과 맞는지(fetch_exports_company.py) 확인한 것만 채택한다.
"""

RULES = [
    # 반도체
    ("memory", r"DRAM|디램|D램|낸드|NAND|HBM|메모리\s*반도체|메모리\s*제품", ["854232"], "메모리 반도체", "Memory chips"),
    ("logic", r"시스템\s*반도체|비메모리|파운드리|SoC|이미지\s*센서|CMOS\s*이미지|DDI|디스플레이\s*구동|MCU|PMIC|팹리스", ["854231", "854239"], "시스템 반도체", "Logic and other ICs"),
    ("discrete", r"전력\s*반도체|MOSFET|IGBT|다이오드|트랜지스터|SiC\s*전력", ["854110", "854121", "854129"], "개별 반도체", "Discrete semiconductors"),
    ("wafer", r"실리콘\s*웨이퍼|웨이퍼\s*제조|에피\s*웨이퍼", ["381800"], "실리콘 웨이퍼", "Silicon wafers"),
    ("leadframe", r"리드\s*프레임|Lead\s*Frame", ["854290"], "리드프레임 등 반도체 부품", "Lead frames and IC parts"),
    ("goldwire", r"본딩\s*와이어|금\s*와이어|Bonding\s*Wire", ["710813"], "본딩 와이어", "Bonding wire"),
    ("semieq", r"반도체\s*(제조\s*)?장비|식각\s*장비|증착\s*장비|CVD|ALD|세정\s*장비|열처리\s*장비|스크러버|트랙\s*장비|웨이퍼\s*이송", ["848620", "848690"], "반도체 제조용 장비", "Semiconductor manufacturing equipment"),
    ("dispeq", r"디스플레이\s*(제조\s*)?장비|OLED\s*장비|LCD\s*장비|레이저\s*리프트\s*오프|봉지\s*장비", ["848630"], "디스플레이 제조용 장비", "Display manufacturing equipment"),
    ("tester", r"검사\s*장비|테스터|번인|Burn[- ]?in|계측\s*장비|원자\s*현미경|AFM", ["903082", "903180", "903149"], "검사, 계측 장비", "Test and measuring instruments"),
    ("socket", r"테스트\s*소켓|소켓|포고\s*핀|프로브\s*카드|Probe\s*Card", ["853690", "903090"], "테스트 소켓, 프로브 카드", "Test sockets and probe cards"),
    ("laser", r"레이저\s*(마커|가공|장비|시스템)", ["845611"], "레이저 가공기", "Laser machine tools"),
    # 디스플레이, 전자부품
    ("panel", r"OLED\s*패널|LCD\s*패널|(디스플레이|Display)\s*패널|평판\s*디스플레이|TFT-LCD", ["852411", "852412", "852419", "852491", "852492"], "디스플레이 패널", "Display panels"),
    ("optfilm", r"광학\s*필름|확산\s*필름|프리즘\s*필름|편광", ["392062", "900120"], "광학 필름", "Optical films"),
    ("pcb", r"인쇄\s*회로\s*기판|PCB|FPCB|연성\s*회로|패키지\s*기판|기판\s*제조", ["853400"], "인쇄회로기판", "Printed circuit boards"),
    ("mlcc", r"MLCC|적층\s*세라믹|콘덴서|커패시터|캐패시터", ["853224", "853229", "853222"], "콘덴서", "Capacitors"),
    ("cammod", r"카메라\s*모듈", ["852589"], "카메라 모듈", "Camera modules"),
    ("smartcard", r"스마트\s*카드|IC\s*카드|COB|금융\s*카드", ["852352"], "스마트 카드", "Smart cards"),
    ("telecom", r"기지국|중계기|광\s*트랜시버|광\s*모듈|통신\s*장비|DAS|무선\s*통신\s*장비|네트워크\s*장비", ["851761", "851762", "851779"], "통신 장비", "Telecom equipment"),
    ("satant", r"위성\s*통신\s*안테나|위성\s*안테나|VSAT", ["852910"], "위성 안테나", "Satellite antennas"),
    ("fiber", r"광섬유|광\s*케이블|광통신", ["900110", "854470"], "광섬유, 광케이블", "Optical fiber and cables"),
    ("cable", r"전력\s*케이블|전선|초고압|고압\s*케이블|통신\s*케이블|권선", ["854460", "854449", "854442", "854411"], "전선, 케이블", "Insulated wire and cable"),
    # 이차전지와 소재
    ("liion", r"이차\s*전지|2차\s*전지|리튬\s*이온|배터리\s*셀|EV\s*배터리|ESS", ["850760"], "리튬이온 축전지", "Lithium-ion batteries"),
    ("primary", r"1차\s*전지|일차\s*전지|리튬\s*1차|리튬\s*일차|리튬\s*전지", ["850650", "850680"], "1차 전지", "Primary cells"),
    ("cathode", r"양극재|양극\s*활물질|NCM|NCA|하이니켈", ["284190"], "양극재", "Cathode materials"),
    ("separator", r"분리막|Separator", ["392010", "392099"], "분리막", "Battery separators"),
    ("copperfoil", r"동박|전지박|Copper\s*Foil", ["741011"], "동박", "Copper foil"),
    ("lithium", r"탄산\s*리튬|수산화\s*리튬", ["283691", "282520"], "리튬 화합물", "Lithium compounds"),
    ("nisulf", r"황산\s*니켈|황산\s*코발트|황산\s*망간", ["283324", "283329"], "황산니켈 등", "Nickel and cobalt sulfates"),
    # 전기기기
    ("transformer", r"변압기|Transformer", ["850421", "850422", "850423", "850433", "850434"], "변압기", "Transformers"),
    ("switchgear", r"차단기|개폐기|배전반|수배전|GIS|전력\s*기기", ["853521", "853529", "853720", "853710"], "차단기, 배전반", "Switchgear and panels"),
    ("motor", r"전동기|모터|Motor", ["850140", "850152", "850153", "850131"], "전동기", "Electric motors"),
    # 기계
    ("excavator", r"굴착기|굴삭기|건설\s*기계|휠로더|Excavator", ["842952", "842951", "843149"], "건설기계", "Construction machinery"),
    ("tractor", r"트랙터|농기계|콤바인|이앙기", ["870192", "870193", "870194", "870191", "843351"], "트랙터, 농기계", "Tractors and farm machinery"),
    ("machtool", r"공작\s*기계|머시닝\s*센터|CNC\s*선반|선반|Machining", ["845710", "845811", "845891", "846040"], "공작기계", "Machine tools"),
    ("valve", r"밸브|Valve", ["848180", "848140", "848120"], "밸브", "Valves"),
    ("fitting", r"피팅|관\s*이음쇠|Fitting|튜브\s*피팅|계장용", ["730729", "730799", "741220"], "관 이음쇠", "Tube fittings"),
    ("hydraulic", r"유압\s*(실린더|기기|부품|펌프)|Hydraulic", ["841221", "841229", "841290"], "유압 기기", "Hydraulic equipment"),
    ("pump", r"펌프|압축기|컴프레서", ["841370", "841480"], "펌프, 압축기", "Pumps and compressors"),
    ("robot", r"산업용\s*로봇|로봇\s*팔|협동\s*로봇", ["847950"], "산업용 로봇", "Industrial robots"),
    ("pos", r"POS|포스\s*단말|키오스크|영수증\s*프린터", ["847050", "844332"], "POS 단말", "POS terminals and printers"),
    ("heater", r"석유\s*난로|난로|히터|가스\s*레인지|캠핑\s*난로", ["732182", "732181", "732190", "851629"], "난로, 히터", "Stoves and heaters"),
    ("aircon", r"에어컨|냉방기|공조", ["841510", "841581", "841582"], "에어컨", "Air conditioners"),
    # 수송기기
    ("car", r"승용차|자동차\s*(제조|생산|판매)|SUV|완성차", ["870322", "870323", "870324", "870332", "870333", "870340", "870360", "870380"], "승용차", "Passenger cars"),
    ("autoparts", r"자동차\s*부품|차량용\s*부품|조향|제동|서스펜션|변속기|구동\s*부품|섀시|모듈\s*부품|브레이크", ["870829", "870830", "870840", "870850", "870880", "870899"], "자동차 부품", "Auto parts"),
    ("engparts", r"엔진\s*부품|피스톤|실린더\s*헤드|터보", ["840991", "840999"], "엔진 부품", "Engine parts"),
    ("tire", r"타이어(?!\s*코드)", ["401110", "401120"], "타이어", "Tires"),
    ("tirecord", r"타이어\s*코드", ["590210", "590220"], "타이어코드", "Tire cord"),
    ("ship", r"선박\s*(건조|제조|수주)|조선소|조선업|조선\s*사업|LNG\s*운반선|컨테이너선|유조선|탱커|해양\s*플랜트", ["890110", "890120", "890130", "890190"], "선박", "Ships"),
    ("aircraft", r"항공기|헬기|헬리콥터|기체\s*구조물|항공\s*부품", ["880730", "880240", "880230", "880212"], "항공기와 부품", "Aircraft and parts"),
    ("defense", r"전차|장갑차|자주포", ["871000", "930190"], "전차, 자주포", "Tanks and artillery"),
    # 철강, 비철
    ("steelsheet", r"열연|냉연|후판|강판|도금\s*강판|컬러\s*강판", ["720827", "720836", "720837", "720838", "720839", "720851", "720852", "720917", "720918", "721049", "721070", "721090"], "철강 판재", "Steel sheet and plate"),
    ("steelpipe", r"강관|스파이럴|API\s*강관|배관용", ["730419", "730429", "730511", "730519", "730630", "730640", "730690"], "강관", "Steel pipes"),
    ("stainless", r"스테인리스|STS|스텐레스", ["721912", "721913", "721914", "721932", "721933", "721934", "721990", "722020"], "스테인리스 판재", "Stainless steel flat products"),
    ("wirerod", r"선재|특수강\s*봉강|봉강|와이어\s*로드", ["721391", "722830", "722790"], "선재, 봉강", "Wire rod and bars"),
    ("alfoil", r"알루미늄\s*박|알루미늄\s*호일", ["760711", "760719"], "알루미늄박", "Aluminum foil"),
    ("alu", r"알루미늄\s*(압연|판재|압출|코일)", ["760612", "760611", "760429"], "알루미늄 판재, 압출재", "Aluminum plates and profiles"),
    ("zinc", r"아연\s*괴|아연|Zinc", ["790111", "790112"], "아연", "Zinc"),
    ("silver", r"은\s*괴|Silver", ["710691"], "은", "Silver"),
    # 화학
    ("polyolefin", r"폴리에틸렌|폴리프로필렌|HDPE|LDPE|LLDPE|PP\s*수지|PE\s*수지", ["390110", "390120", "390140", "390210", "390230"], "폴리에틸렌, 폴리프로필렌", "Polyethylene and polypropylene"),
    ("abs", r"ABS|스티렌\s*수지|PS\s*수지|SAN", ["390330", "390319", "390311"], "ABS, 스티렌 수지", "ABS and styrene resins"),
    ("pvc", r"PVC|염화\s*비닐", ["390410"], "PVC", "PVC"),
    ("pet", r"PET\s*수지|폴리에스(테|터)\s*수지|PBT", ["390761", "390769", "390770"], "PET 수지", "PET resin"),
    ("epoxy", r"에폭시", ["390730"], "에폭시 수지", "Epoxy resin"),
    ("rubber", r"합성\s*고무|SBR|BR\s*고무|NBR|라텍스", ["400211", "400219", "400220", "400259", "400260"], "합성고무", "Synthetic rubber"),
    ("aromatics", r"파라\s*자일렌|PX|벤젠|톨루엔|자일렌", ["290243", "290220", "290230", "290244"], "방향족", "Aromatics"),
    ("sm", r"스티렌\s*모노머|SM\b", ["290250"], "스티렌", "Styrene"),
    ("pta", r"PTA|테레프탈산", ["291736"], "테레프탈산", "Terephthalic acid"),
    ("plasticizer", r"가소제|DOTP|DOP|DINP", ["291739", "291732", "291734"], "가소제", "Plasticizers"),
    ("surfactant", r"계면\s*활성제|유화제|SLES|에톡실레이트", ["340242", "340241", "340290", "340231"], "계면활성제", "Surfactants"),
    ("carbonblack", r"카본\s*블랙", ["280300"], "카본블랙", "Carbon black"),
    ("adhesive", r"접착제|점착제|핫멜트", ["350691", "350699"], "접착제", "Adhesives"),
    ("film", r"포장용?\s*필름|BOPP|CPP|PE\s*필름|이차전지\s*파우치|파우치\s*필름", ["392020", "392010", "392062"], "플라스틱 필름", "Plastic films"),
    ("pcsheet", r"PC\s*시트|폴리카보네이트\s*시트|아크릴\s*시트|PMMA\s*시트", ["392061", "392051"], "플라스틱 시트", "Plastic sheets"),
    ("cosmetics", r"화장품|기초\s*화장|색조|스킨\s*케어|선\s*크림|마스크\s*팩", ["330499", "330410", "330420", "330300"], "화장품", "Cosmetics"),
    ("toiletry", r"치약|샴푸|세제|구강\s*용품|바디\s*워시", ["330610", "330510", "340250", "340130"], "생활용품", "Toiletries and detergents"),
    # 의약품, 의료기기
    ("biologics", r"바이오\s*의약품|항체|바이오시밀러|단백질\s*의약품|CMO|CDMO", ["300213", "300214", "300215", "300490"], "바이오 의약품", "Biologics"),
    ("vaccine", r"백신|혈액\s*제제|면역\s*글로불린|알부민", ["300241", "300212"], "백신, 혈액제제", "Vaccines and blood products"),
    ("toxin", r"보툴리눔|톡신|보톡스", ["300249"], "보툴리눔 톡신", "Botulinum toxin"),
    ("api", r"원료\s*의약품|API\s*(제조|생산)|원료약", ["294190", "293399", "293790"], "원료의약품", "Active pharmaceutical ingredients"),
    ("pharma", r"완제\s*의약품|전문\s*의약품|주사제|정제", ["300490", "300420"], "완제 의약품", "Finished drugs"),
    ("implant", r"임플란트|치과용\s*(재료|기자재)", ["902129", "902131"], "치과용 임플란트", "Dental implants"),
    ("xray", r"엑스선|X-ray|디텍터|CT\s*장비|파노라마", ["902213", "902214", "902290", "902219"], "엑스선 기기와 부품", "X-ray equipment and parts"),
    ("patientmon", r"환자\s*감시|생체\s*신호|모니터링\s*장치|산소포화도", ["901819", "901812"], "환자감시장치", "Patient monitors"),
    ("aed", r"제세동기|AED|심장\s*충격기", ["901890"], "제세동기 등 의료기기", "Defibrillators and other medical devices"),
    ("aesthetic", r"레이저\s*의료|고주파|HIFU|미용\s*의료기기|에너지\s*기반", ["901890", "901920"], "미용 의료기기", "Aesthetic medical devices"),
    ("glucose", r"혈당|진단\s*시약|체외\s*진단|스트립", ["382219", "902789"], "혈당 측정기, 진단 시약", "Glucose meters and diagnostic reagents"),
    ("ultrasound", r"초음파\s*(진단|영상|기기)", ["901812"], "초음파 진단기", "Ultrasound scanners"),
    ("contactlens", r"콘택트\s*렌즈|콘텍트\s*렌즈", ["900130"], "콘택트렌즈", "Contact lenses"),
    ("filler", r"필러|히알루론산|PDRN|PN\s*주사", ["330499", "300490", "300670"], "필러, 주사제", "Fillers and injectables"),
    # 소비재, 기타
    ("ramyeon", r"라면|면류|봉지면|용기면", ["190230"], "라면", "Instant noodles"),
    ("laver", r"조미\s*김|김\s*스낵|김\s*제품", ["121221"], "김", "Laver"),
    ("tobacco", r"담배|궐련", ["240220"], "담배", "Cigarettes"),
    ("liquor", r"소주|주류|맥주", ["220890", "220300"], "주류", "Liquor and beer"),
    ("bag", r"가방|배낭|백팩|핸드백", ["420292", "420212", "420222", "420221"], "가방", "Bags"),
    ("diary", r"다이어리|수첩|플래너", ["482010"], "다이어리, 수첩", "Diaries and notebooks"),
    ("paper", r"인쇄\s*용지|백상지|아트지|복사지|산업용지|특수지", ["480256", "480257", "481013", "481019", "481029"], "인쇄용지", "Printing paper"),
    ("pulp", r"펄프", ["470321", "470329", "470311"], "펄프", "Pulp"),
    ("board", r"판지|골판지|백판지|크라프트", ["481092", "480511", "480419", "480431", "481031"], "판지, 크라프트지", "Paperboard and kraft"),
    ("ceramicbead", r"세라믹\s*비드|지르코니아\s*비드", ["690919", "690912"], "세라믹 비드", "Ceramic beads"),
]


def _split(rx):
    """최상위 | 로 나눔 (괄호 안의 | 는 그대로)"""
    out, depth, cur = [], 0, ""
    for ch in rx:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "|" and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return out


def bounded(rx):
    """영문 약어가 다른 영어 낱말 안에서 걸리지 않게 (ESS가 process에, POS가 purpose에) 앞뒤에 영문자 경계"""
    alts = []
    for a in _split(rx):
        if a[:1].isascii() and a[:1].isalpha():
            a = "(?<![A-Za-z])" + a
        if a[-1:].isascii() and a[-1:].isalpha():
            a = a + "(?![A-Za-z])"
        alts.append(a)
    return "|".join(alts)
