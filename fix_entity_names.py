"""fix_entity_names.py - 영어판 표에서 로마자로만 바뀐 한국 기관, 펀드 이름을 자연스러운 영문으로

예: 캑터스바이아웃제9호투자조합 -> Kaekteoseubaiautje9Ho ... 대신 Cactus Buyout No. 9 Investment Association
    건설공제조합 -> Geonseolgongjejohap 대신 Construction Guarantee Cooperative
대상: 종목 페이지 표 칸 중 원문(title)에 한글이 있고 화면 글자가 로마자 덩어리인 것 (사람 이름 2~4자, 계약 칸 제외)
결과: screener_cache/entity_en.json {원문: 영문}. build_stocks.who_en, org_en이 먼저 씀
"""
import glob
import html
import json
import re

import trlib

OUT = "screener_cache/entity_en.json"
PROMPT = """Translate these Korean organization names (funds, investment associations, cooperatives, companies, foundations, public institutions) into the natural English names an American financial site would print.
Rules:
- Return ONLY a JSON array of strings, same length and order as the input.
- Translate generic words: 투자조합 Investment Association, 사모투자합자회사 Private Equity Fund, 신기술사업투자조합 New Technology Investment Association, 공제조합 Mutual Aid Association or Guarantee Cooperative (use the established English name if known), 재단 Foundation, 제N호 No. N, (주) or 주식회사 dropped.
- Brand words that are English loanwords go back to English (캑터스 Cactus, 바이아웃 Buyout, 스페셜시츄에이션 Special Situation, 파트너스 Partners, 인베스트먼트 Investment, 캐피탈 Capital, 그로쓰 Growth, 밸류업 Value-up).
- Use the official English name when well known (한국거래소 Korea Exchange, 한국예탁결제원 Korea Securities Depository, 국민연금공단 National Pension Service, 매일방송 Maeil Broadcasting Network, 조선방송 TV Chosun).
- Otherwise romanize proper names with normal capitalization and spaces. No Korean characters, no explanations."""


def main():
    cache = {}
    try:
        cache = json.load(open(OUT, encoding="utf-8"))
    except Exception:
        pass
    want = set()
    for f in glob.glob("docs/stock/*/index.html"):
        s = open(f, encoding="utf-8").read()
        for ko, en in re.findall(r'<td class="ell2" title="([^"|]*[가-힣][^"|]*)">([^<]*)</td>', s):
            ko, en = html.unescape(ko).strip(), html.unescape(en)
            if re.fullmatch(r"[가-힣]{2,4}", ko):
                continue
            if re.search(r"[a-z]{9,}", en) and ko not in cache:
                want.add(ko)
    # 영문 프로필 글 속 한글 이름 (화면에서는 로마자로 바뀜): 상장사가 아닌 4자 이상 한글 덩어리
    run = re.compile(r"[A-Za-z0-9&.+-]*[가-힣][가-힣A-Za-z0-9&.+-]*")
    listed = set()
    try:
        scr = json.load(open("docs/screener.json", encoding="utf-8"))
        listed = {re.sub(r"\s+", "", r[2]) for r in scr["rows"] if r[2]}
    except Exception:
        pass
    def strings(o):
        if isinstance(o, str):
            yield o
        elif isinstance(o, list):
            for x in o:
                yield from strings(x)
        elif isinstance(o, dict):
            for k, v in o.items():
                if k != "ko":
                    yield from strings(v)
    for f in glob.glob("screener_cache/profiles/*.json") + glob.glob("screener_cache/notes/*.json"):
        try:
            d = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        for x in strings(d):
            for m in run.findall(x):
                k = m.strip(".,")
                if re.search(r"\d", k) and re.search(r"원|억|조|만", k):
                    continue                          # 금액 단위는 빌드에서 KRW로 바꿈
                if len(re.sub(r"[^가-힣]", "", k)) >= 3 and k not in listed and k not in cache and not re.fullmatch(r"[가-힣]{2,4}", k):
                    want.add(k)
    # 빌드에서 사전에 없어 로마자로 나간 이름 (build_stocks.ENTITY_MISS)
    try:
        for k in json.load(open("screener_cache/entity_miss.json", encoding="utf-8")):
            if k not in cache and not re.fullmatch(r"[가-힣]{2,4}", k.strip()):
                want.add(k)
    except Exception:
        pass
    want = sorted(want)
    print(f"번역할 이름 {len(want)}개 (기존 {len(cache)}개)")
    for i in range(0, len(want), 200):
        part = want[i:i + 200]
        got = trlib.translate(part, chunk_size=25, prompt=PROMPT, gemini_only=True)
        for k, v in zip(part, got):
            if v and not re.search(r"[가-힣]", v) and len(v) < 120:
                cache[k] = v.strip()
        json.dump(cache, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
        if not any(got):
            print("번역 경로가 막혀 중단")
            break
    print(f"완료: {len(cache)}개")


if __name__ == "__main__":
    main()
