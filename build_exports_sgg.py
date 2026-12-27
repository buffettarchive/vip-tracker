"""build_exports_sgg.py - 시도, 시군구 코드표 (관세청 15134344 시군구별 수출입실적의 실제 응답 이름으로)

2026-07-01 개편: 광주(29), 전남(46)이 전남광주통합특별시(12)로, 인천(28)은 일부 구 이름이 바뀜.
개편 전 달(2026-06)과 개편 뒤 달(최신 확정월)을 함께 받아 두 코드표와 대조표를 만든다.
출력: exports_company_sgg.json
"""
import json
import re
import sys

import exports_api as A

SIDO = {
    "11": ["서울특별시", "서울시", "서울"], "26": ["부산광역시", "부산시", "부산"], "27": ["대구광역시", "대구시", "대구"], "28": ["인천광역시", "인천시", "인천"],
    "29": ["광주광역시"], "30": ["대전광역시", "대전시", "대전"], "31": ["울산광역시", "울산시", "울산"], "36": ["세종특별자치시", "세종시", "세종"],
    "41": ["경기도", "경기"], "43": ["충청북도", "충북"], "44": ["충청남도", "충남"], "46": ["전라남도", "전남"], "47": ["경상북도", "경북"], "48": ["경상남도", "경남"],
    "50": ["제주특별자치도", "제주도", "제주"], "51": ["강원특별자치도", "강원도", "강원"], "52": ["전북특별자치도", "전라북도", "전북"], "12": ["전남광주통합특별시"],
}
OLD = {"29": "202606", "46": "202606"}       # 개편 전 코드는 2026-06까지
NEW_ONLY = {"12"}                              # 2026-07부터


def base(full, sido):
    """'경기도 수원시' -> '수원시' (응답 이름의 시도 접두 제거)"""
    s = full.strip()
    for a in sorted(SIDO[sido], key=len, reverse=True):
        if s.startswith(a):
            return s[len(a):].strip()
    return re.sub(r"^\S+(도|시)\s+", "", s) if " " in s else s


def main():
    if not A.KEY:
        sys.exit("DATA_GO_KR_KEY 없음")
    latest = int(sys.argv[1]) if len(sys.argv) > 1 else 202611
    out = {"schema": 1, "source": "data.go.kr 15134344 sidoSggNm", "reform": "2026-07-01: 29 and 46 to 12; Incheon gu renamed",
           "sido": {k: {"names": v} for k, v in SIDO.items()}, "sgg": {}}
    for cd in SIDO:
        months = ([OLD[cd]] if cd in OLD else []) + ([] if cd in OLD else [str(latest)]) + (["202606"] if cd == "28" else [])
        for m in months:
            rows = A.call(A.SGG_ALL, strtYymm=m, endYymm=m, sidoCd=cd)
            names = sorted({base(r.get("sidoSggNm") or r.get("sggNm") or "", cd) for r in rows if (r.get("sidoSggNm") or r.get("sggNm")) and A.ym_int(r.get("priodTitle"))})
            key = cd if (cd != "28" or m == str(latest)) else "28_old"
            out["sgg"][key] = {"month": int(m), "names": [n for n in names if n]}
            print(cd, m, len(names), names[:6])
    json.dump(out, open("exports_company_sgg.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("호출", A.CALLS["n"])


if __name__ == "__main__":
    main()
