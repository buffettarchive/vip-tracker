"""listslug.py - /list/ 목록 페이지 주소 규칙 (build_lists.py와 build_stocks.py가 같이 씀)

주제 목록(LISTS의 큐레이션 목록)이 있는 업종은 그 주소, 없으면 종목 5개 이상인 업종마다 자동 목록, 섹터마다 섹터 목록.
종목 페이지 머리말 분류 줄(Finviz의 Technology, Semiconductors 링크)이 이 주소로 연결된다.
"""
import re

MIN_STOCKS = 5
SKIP_IND = {"Shell Companies (SPAC)"}
# 큐레이션 목록이 덮는 업종 -> 주소 (build_lists.LISTS와 맞춤)
CURATED_IND = {
    "Semiconductors & Equipment": "semiconductor-stocks", "Electrical Products & Batteries": "battery-stocks", "Aerospace & Defense": "defense-stocks",
    "Shipbuilding": "shipbuilding-stocks", "Biotechnology": "biotech-stocks", "Life Sciences Tools & Services": "biotech-stocks",
    "Pharmaceuticals": "pharmaceutical-stocks", "Medical Equipment & Supplies": "medical-device-stocks", "Personal Products": "beauty-cosmetics-stocks",
    "Broadcasting & Entertainment": "entertainment-kpop-stocks", "Games": "game-stocks", "Auto Manufacturers": "auto-stocks", "Auto Parts": "auto-stocks",
    "Steel": "steel-stocks", "Chemicals": "chemical-stocks", "Display Equipment & Components": "display-stocks", "Display Panels": "display-stocks", "Banks": "bank-stocks",
}


def slugify(x):
    x = x.lower().replace("&", " and ")
    x = re.sub(r"\([^)]*\)", "", x)
    return re.sub(r"[^a-z0-9]+", "-", x).strip("-")


SLUG_FIX = {"Airlines": "airline-stocks", "Beverages": "beverage-stocks", "Conglomerates": "conglomerate-stocks", "Furnishings": "furniture-stocks"}


def ind_slug(ind):
    return CURATED_IND.get(ind) or SLUG_FIX.get(ind) or f"{slugify(ind)}-stocks"


def sec_slug(sec):
    return f"{slugify(sec)}-sector-stocks"


def targets(rows):
    """업종, 섹터 -> 목록 주소. 목록 페이지가 실제로 만들어지는 것만"""
    from collections import Counter
    ic = Counter(r.get("ind") for r in rows if r.get("ind") and r.get("prev"))
    sc = Counter(r.get("sec") for r in rows if r.get("sec") and r.get("prev"))
    ind = {i: ind_slug(i) for i, n in ic.items() if i not in SKIP_IND and (i in CURATED_IND or n >= MIN_STOCKS)}
    sec = {}
    for s, n in sc.items():
        if n < MIN_STOCKS:
            continue
        inds = {r.get("ind") for r in rows if r.get("sec") == s and r.get("prev")}
        # 섹터가 업종 하나뿐이면(Real Estate) 같은 목록을 두 번 만들지 않고 업종 목록으로
        sec[s] = ind[next(iter(inds))] if len(inds) == 1 and next(iter(inds)) in ind else sec_slug(s)
    return ind, sec
