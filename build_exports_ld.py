"""build_exports_ld.py - exports.html 원문에 Dataset 구조화 데이터(JSON-LD)와 기준월 요약 문단을 넣음

검색엔진과 LLM이 스크립트 없이도 자료의 출처, 기간, 단위, 기준월을 읽을 수 있게 한다.
값은 docs/exports_prov.json, docs/exports_monthly.json의 meta에서만 가져온다 (추정 없음).
바뀐 내용이 없으면 파일을 다시 쓰지 않는다. 실행 뒤 build_shell.py가 한국어판을 만든다.
"""
import html
import json
import re

P = "docs/exports.html"
SITE = "https://koreanstocks.net"


def ym(v):
    return f"{v // 100}-{v % 100:02d}"


def main():
    prov = json.load(open("docs/exports_prov.json", encoding="utf-8"))["meta"]
    mon = json.load(open("docs/exports_monthly.json", encoding="utf-8"))["meta"]
    lt = prov["latest"]
    span = {"10": "days 1 to 10", "20": "days 1 to 20", "full": "full month"}[lt["span"]]
    inds = [x["en"] for x in mon["industries"]]
    ld = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "Korea exports: 10-day provisional exports and monthly exports by industry",
        "description": (f"Korean exports from Korea Customs Service data: cumulative 10-day provisional exports for the total and the 10 major items "
                        f"from {ym(prov['start'])} (thousand US dollars), and monthly exports of {len(inds)} industries defined by export nature codes "
                        f"from {ym(mon['start'])} (US dollars). Monthly values are final through {ym(mon['final_through'])}."),
        "url": SITE + "/exports.html",
        "sameAs": SITE + "/ko/exports.html",
        "keywords": ["Korea exports", "Korea Customs Service", "10-day exports", "semiconductor exports", "export statistics"] + inds[:10],
        "isAccessibleForFree": True,
        "creator": {"@type": "GovernmentOrganization", "name": "Korea Customs Service", "url": "https://www.customs.go.kr/"},
        "publisher": {"@type": "Organization", "name": "koreanstocks", "url": SITE + "/"},
        "isBasedOn": ["https://www.data.go.kr/data/15157908/openapi.do", "https://www.data.go.kr/data/15102109/openapi.do", "https://www.data.go.kr/data/15102108/openapi.do"],
        "spatialCoverage": {"@type": "Place", "name": "South Korea"},
        "temporalCoverage": f"{ym(mon['start'])}/{ym(lt['ym'])}",
        "dateModified": mon["updated"][:10],
        "variableMeasured": [
            {"@type": "PropertyValue", "name": "10-day provisional exports, cumulative", "unitText": "thousand US dollars"},
            {"@type": "PropertyValue", "name": "Monthly exports by industry", "unitText": "US dollars"},
        ],
        "distribution": [
            {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": SITE + "/exports_prov.json", "name": "10-day provisional exports"},
            {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": SITE + "/exports_monthly.json", "name": "Monthly exports by industry"},
        ],
    }
    block = '<script type="application/ld+json" id="ld-dataset">' + json.dumps(ld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>"
    summary = (f"<p>Data through {ym(lt['ym'])} {span} (10-day provisional, thousand US dollars) and {ym(mon['asof'])} (monthly by industry, "
               f"final through {ym(mon['final_through'])}, US dollars). Industries: {html.escape(', '.join(inds))}. "
               "Source: Korea Customs Service trade statistics through data.go.kr. Figures are shown as published, without estimates or adjustments.</p>")
    span_ko = {"10": "1~10일", "20": "1~20일", "full": "월간"}[lt["span"]]
    inds_ko = [x["ko"] for x in mon["industries"]]
    summary_ko = (f"<p>자료 기준: 10일 잠정 {ym(lt['ym'])} {span_ko} (천 달러), 업종별 월간 {ym(mon['asof'])} ({ym(mon['final_through'])}까지 확정, 달러). "
                  f"업종: {html.escape(', '.join(inds_ko))}. 출처: 관세청 수출입무역통계, 공공데이터포털 data.go.kr. 공표된 값을 추정이나 보정 없이 그대로 보여줍니다.</p>")
    s = open(P, encoding="utf-8").read()
    n = s
    if 'id="ld-dataset"' in n:
        n = re.sub(r'<script type="application/ld\+json" id="ld-dataset">.*?</script>', lambda m: block, n, count=1, flags=re.S)
    else:
        n = n.replace("</head>", block + "\n</head>", 1)
    # 기준월 요약: 화면에서는 스크립트가 지표 정의와 출처로 바꿔 그림 (#note)
    n = re.sub(r'<div class="note" id="note">.*?</div>\n(<!--ko-note:.*?-->\n)?', lambda m: f'<div class="note" id="note">{summary}</div>\n<!--ko-note:{summary_ko}-->\n', n, count=1, flags=re.S)
    if n != s:
        open(P, "w", encoding="utf-8").write(n)
        print("[exports_ld] 갱신")


if __name__ == "__main__":
    main()
