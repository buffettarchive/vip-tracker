"""bizlib.py - 사업보고서 '주요 제품 및 서비스', '매출 및 수주상황'의 매출 표를 읽어 부문별 매출로 바꿈

AI를 쓰지 않는 규칙 기반 파서. 표마다 다음을 확인한 것만 채택함.
  1) 표 안의 세부 행(소계, 합계 제외)을 더한 값이 표의 합계 행과 맞음 (합계 행이 없으면 세부 합 자체를 합계로 봄)
  2) 빌드 단계에서 표 합계가 DART 재무제표 매출액과 맞음 (stmtlib 매출과 비교, 여기서는 하지 않음)
"""
import re

UNIT = [("십억원", 1e9), ("억원", 1e8), ("백만원", 1e6), ("천원", 1e3), ("만원", 1e4), ("원", 1)]
TOTAL = re.compile(r"^(합계|총계|합|계|매출액?합계|총매출액?|매출총계|매출액계|연결매출액?|연결합계)$")
SUBTOTAL = re.compile(r"(소계|소 계|합계|합 계|총계|^계$|\b계$)")
ELIM = re.compile(r"(내부거래|연결조정|조정|제거|상계|consolidation|elimination)", re.I)
DESC = re.compile(r"(상표|브랜드|내용|설명|용도|비고|조건|특징|주요고객|매출처|거래처|기능|단위)")
PCT_HDR = re.compile(r"(비율|비중|%|점유율|구성비)")
QTY_HDR = re.compile(r"(수량|대수|톤|kg|ton|개수|단가|가격|대\)|EA)", re.I)
PERIOD = re.compile(r"(제\s*\d+\s*기|20\d\d|당기|전기|전전기|FY)")
REGION_WORDS = re.compile(r"^(수출|내수|국내|해외|국외|로컬|local|수입|직수출|간접수출|미주|북미|남미|미국|중국|일본|유럽|아시아|동남아|중동|아프리카|기타지역|기타국가|대만|홍콩|베트남|인도|인도네시아|영국|독일|프랑스|러시아|호주|캐나다|멕시코|브라질|태국|싱가포르|말레이시아|필리핀|튀르키예|터키|오세아니아|중남미|기타해외|한국|구주|미주ㆍ유럽등?|미주·유럽등?)", re.I)


def clean(t):
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"&nbsp;|&#160;|&amp;nbsp;", " ", t)
    t = t.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    return re.sub(r"\s+", " ", t).strip()


def tight(t):
    return re.sub(r"\s+", "", t or "")


def num(t):
    """금액 셀을 숫자로. '-'와 빈칸은 0, (123)과 △123은 음수, '6,133 (10.87%)'는 앞 숫자. 숫자가 아니면 None"""
    s = (t or "").strip()
    if s in ("-", "–", "—", "－", "", "0"):
        return 0.0 if s else None
    s = re.sub(r"\(\s*[\d.]+\s*%\s*\)", "", s).strip()   # 괄호 안 비율 제거
    neg = s.startswith("(") and s.rstrip().endswith(")") or s.startswith("△") or s.startswith("▲") or s.startswith("-")
    m = re.fullmatch(r"[(△▲\-]?\s*([\d,]+(?:\.\d+)?)\s*\)?\s*(?:백만원|천원|억원|원)?", s)
    if not m:
        return None
    v = float(m.group(1).replace(",", ""))
    return -v if neg else v


def grid(table_html):
    """ROWSPAN, COLSPAN을 펼친 2차원 셀 목록"""
    rows = re.findall(r"<TR[^>]*>(.*?)</TR>", table_html, flags=re.S | re.I)
    out, carry = [], {}   # carry: 열 -> (남은 행 수, 값)
    for r in rows:
        cells = []
        for m in re.finditer(r"<(T[DHEU])([^>]*)>(.*?)</T[DHEU]>", r, flags=re.S | re.I):
            a = m.group(2)
            cs = re.search(r'COLSPAN="?(\d+)', a, re.I)
            rs = re.search(r'ROWSPAN="?(\d+)', a, re.I)
            cells.append((clean(m.group(3)), int(cs.group(1)) if cs else 1, int(rs.group(1)) if rs else 1))
        line, c = [], 0
        while cells or c in carry:
            if c in carry:
                n, v = carry[c]
                line.append(v)
                if n <= 1:
                    del carry[c]
                else:
                    carry[c] = (n - 1, v)
                c += 1
                continue
            v, cs, rs = cells.pop(0)
            for _ in range(cs):
                line.append(v)
                if rs > 1:
                    carry[c] = (rs - 1, v)
                c += 1
        out.append(line)
    return out


def unit_of(text):
    t = tight(text)
    m = re.search(r"단위[:：]?\(?([가-힣]+)", t)
    if m:
        u = m.group(1)
        for k, f in UNIT:
            if u.startswith(k):
                return f
    return None


def parse_table(g, unit):
    """매출 표 하나를 읽음. 반환: {"periods":[머리글], "total":[값], "leaves":[(라벨경로, 열이름들, [값]), ...], "cols": 라벨열 머리글} 또는 None"""
    if len(g) < 3:
        return None
    width = max(len(r) for r in g)
    g = [r + [""] * (width - len(r)) for r in g]
    # 머리글: 숫자 셀이 나오기 전까지의 행
    first = None
    for i, r in enumerate(g):
        if sum(1 for x in r if num(x) is not None and x not in ("-",) and re.search(r"\d", x)) >= 1 and not all(PERIOD.search(x) or not x for x in r):
            first = i
            break
    if not first:
        return None
    head = [" ".join(dict.fromkeys(g[i][c] for i in range(first) if g[i][c])) for c in range(width)]
    body = g[first:]
    # 열 구분: 금액 열(머리글에 기간이 있고 비율/수량이 아님), 라벨 열(본문이 대부분 숫자가 아님)
    amt, lab = [], []
    for c in range(width):
        col = [r[c] for r in body]
        numeric = sum(1 for x in col if num(x) is not None)
        if PERIOD.search(head[c]) and not PCT_HDR.search(head[c]) and not QTY_HDR.search(head[c]) and numeric >= max(2, len(col) * 0.6):
            amt.append(c)
        elif numeric < len(col) * 0.5 and not DESC.search(head[c]):
            lab.append(c)
    # 같은 기간 머리글이 둘 이상이면(매출액, 비율 등) 첫 번째 금액 열만
    seen, amt2 = set(), []
    for c in amt:
        p = PERIOD.search(head[c]).group(0)
        key = tight(head[c].split(" ")[0]) if p else head[c]
        key = re.sub(r"(매출액|금액|매출)", "", tight(head[c]))
        if key in seen:
            continue
        seen.add(key)
        amt2.append(c)
    amt = amt2
    if not amt or not lab:
        return None
    # 라벨 열에서 펼쳐진 같은 값 중복 열 제거(COLSPAN)
    total, leaves, subs = None, [], []
    for r in body:
        labels = [r[c] for c in lab]
        vals = [num(r[c]) for c in amt]
        if all(v is None for v in vals):
            continue
        vals = [v or 0.0 for v in vals]
        tl = [tight(x) for x in labels]
        uniq = list(dict.fromkeys(x for x in tl if x))
        if not uniq:
            continue
        if all(TOTAL.match(x) for x in uniq) or (TOTAL.match(uniq[0]) and len(set(tl)) == 1):
            if total is None or tl[0] == tight(labels[0]):
                total = vals
            continue
        if any(SUBTOTAL.search(x) for x in tl):
            subs.append((tl, vals))
            continue
        # 라벨 경로: 연속 중복 제거(COLSPAN 펼침)
        path = []
        for x, c in zip(labels, lab):
            if x and (not path or path[-1][0] != x):
                path.append((x, head[c]))
        leaves.append((path, vals))
    if len(leaves) < 2:
        return None
    sums = [sum(v[i] for _, v in leaves) for i in range(len(amt))]
    if total is None:
        total = sums
    ok = [abs(s - t) <= max(abs(t) * 0.003, 2) for s, t in zip(sums, total)]
    if not ok[0] or total[0] <= 0:
        return None
    k = len(ok) if all(ok) else ok.index(False)
    f = unit or 1
    return {"periods": [head[c] for c in amt[:k]],
            "total": [round(t * f) for t in total[:k]],
            "leaves": [([x for x, _ in p], [h for _, h in p], [round(v * f) for v in vals[:k]]) for p, vals in leaves],
            "labcols": [head[c] for c in lab]}


def tables(section_xml):
    """절 본문에서 표와 그 단위를 순서대로"""
    out, unit = [], None
    for blk in re.split(r"(<TABLE.*?</TABLE>)", section_xml, flags=re.S | re.I):
        if blk[:6].upper() != "<TABLE":
            u = unit_of(clean(blk))
            if u:
                unit = u
            continue
        g = grid(blk)
        flat = " ".join(" ".join(r) for r in g)
        u = unit_of(flat)
        if u and len(g) <= 2:   # 단위만 적힌 작은 표
            unit = u
            continue
        if u:
            unit = u
        t = parse_table(g, unit)
        if t:
            out.append(t)
    return out


def dims(t):
    """표의 각 잎 행을 차원별(부문, 지역) 라벨로 나눔. 지역 차원은 수출/내수, 국가명 같은 값"""
    seg, reg = [], []
    for labels, heads, vals in t["leaves"]:
        s = [x for x in labels if not REGION_WORDS.match(tight(x)) and not re.match(r"^(제품|상품|용역|기타매출|서비스|재화의판매|용역의제공|매출유형)$", tight(x))]
        r = [x for x in labels if REGION_WORDS.match(tight(x))]
        seg.append(s)
        reg.append(r)
    return seg, reg


def views(t):
    """표 하나에서 보기(부문 또는 지역)를 만듦. 반환 [(kind, [[이름, [값...], 하위]...]), ...]"""
    seg, reg = dims(t)
    out = []
    n = len(t["total"])
    # 부문 보기: 첫 라벨 수준으로 묶고 두 번째 수준은 하위 항목
    if all(seg) and len({s[0] for s in seg}) >= 2:
        groups = {}
        for s, (_, _, v) in zip(seg, t["leaves"]):
            g = groups.setdefault(s[0], {"v": [0] * n, "sub": {}})
            g["v"] = [a + b for a, b in zip(g["v"], v)]
            if len(s) > 1:
                sv = g["sub"].setdefault(s[1], [0] * n)
                g["sub"][s[1]] = [a + b for a, b in zip(sv, v)]
        items = [[k, g["v"], [[a, b] for a, b in g["sub"].items()] if len(g["sub"]) > 1 else []] for k, g in groups.items()]
        out.append(("seg", items))
    if all(reg) and len({r[-1] for r in reg}) >= 2:
        groups = {}
        for r, (_, _, v) in zip(reg, t["leaves"]):
            k = r[-1]
            groups[k] = [a + b for a, b in zip(groups.get(k, [0] * n), v)]
        out.append(("reg", [[k, v, []] for k, v in groups.items()]))
    return out
