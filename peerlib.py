"""peerlib.py - 종목별 피어그룹

우선순위
  1) screener_cache/peers_manual.json 수동 지정 {"005930": ["000660"]}: 사람이 정한 회사를 맨 앞에 둠
  2) 같은 업종(네이버 업종, WICS 기반) 안에서 사업보고서 사업 설명(screener_cache/biz_text.json)의 유사도
     문자 2,3그램 TF-IDF 코사인. 유사도 기준 이상인 회사를 앞에 두고, 10개가 안 되면 같은 업종 안에서 시가총액이 가까운 순으로 채움 (Finviz Peers는 항상 10개 안팎)
  3) 사업 설명이 아직 없으면 같은 업종 안에서 시가총액이 가장 가까운 회사
우선주, 스팩, 같은 회사의 다른 상장 주식은 제외
"""
import math
import re
from collections import Counter

MAX = 10
MIN_SIM = 0.12


def is_common(r):
    t, ko = r.get("t", ""), r.get("ko", "") or ""
    return t[-1:] == "0" and not re.search(r"(우|우B|우C|\(전환\))$", ko) and "스팩" not in ko and "기업인수목적" not in ko


def grams(text):
    t = re.sub(r"[^가-힣A-Za-z0-9]", "", text or "")
    c = Counter(t[i:i + 2] for i in range(len(t) - 1))
    c.update(t[i:i + 3] for i in range(len(t) - 2))
    return c


def build(rows, manual=None, texts=None):
    manual, texts = manual or {}, texts or {}
    by_ind = {}
    for r in rows:
        if r.get("ind") and is_common(r) and r.get("mcap"):
            by_ind.setdefault(r["ind"], []).append(r)
    # TF-IDF는 업종마다 따로 (같은 업종 안의 흔한 말은 가중치가 낮아짐)
    vec = {}
    for ind, rs in by_ind.items():
        docs = {r["t"]: grams(texts.get(r["t"])) for r in rs if texts.get(r["t"])}
        if len(docs) < 2:
            continue
        df = Counter()
        for g in docs.values():
            df.update(g.keys())
        n = len(docs)
        for t, g in docs.items():
            v = {k: (1 + math.log(c)) * math.log((1 + n) / (1 + df[k])) for k, c in g.items()}
            norm = math.sqrt(sum(x * x for x in v.values())) or 1
            vec[t] = {k: x / norm for k, x in v.items() if x > 0}
    out = {}
    for ind, rs in by_ind.items():
        for r in rs:
            t = r["t"]
            others = [o for o in rs if o["t"] != t]
            lm = math.log(r["mcap"])
            near = sorted(others, key=lambda o: abs(math.log(o["mcap"]) - lm))
            pick = [x for x in manual.get(t, []) if x != t]
            a = vec.get(t)
            if a:
                sc = sorted(((sum(x * vec[o["t"]].get(k, 0) for k, x in a.items()), o["t"]) for o in others if o["t"] in vec), reverse=True)
                # 사업 설명이 비슷한 회사(기준 이상) 먼저, 모자라면 같은 업종 안에서 시가총액이 가까운 순 (Finviz처럼 10개까지 채움)
                pick += [x for s_, x in sc if s_ >= MIN_SIM]
            pick += [o["t"] for o in near]
            seen, res = set(), []
            for x in pick:
                if x not in seen and x != t:
                    seen.add(x)
                    res.append(x)
            out[t] = res[:MAX]
    return out
