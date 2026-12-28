"""fix_profile_style.py - 영문 회사 프로필에서 출처를 가리키는 문장을 미국 금융 사이트 문체로 다시 씀

'the source says', 'according to the report', 'the report expects' 처럼 원문 자료를 가리키는 표현은 AI가 쓴 글처럼 보인다.
그런 문장만 골라 Claude(Haiku)로 다시 쓰고 결과를 screener_cache/profile_style.json {원문 문장: 고친 문장}에 저장한다.
빈 문자열이면 그 문장을 뺀다(자료 자체에 관한 문장). build_stocks.py가 페이지를 만들 때 이 표로 바꿔 쓴다.
숫자, 고유명사, 사실은 바꾸지 않는다. 환경 변수 ANTHROPIC_API_KEY.
"""
import glob
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests

sys.path.insert(0, ".")
KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL = os.environ.get("STYLE_MODEL", "claude-haiku-5-5")
OUT = "screener_cache/profile_style.json"
META = re.compile(r"\b(the source|the report|this report|according to|Source\b|report's|source's|reports? (?:say|says|said|states|notes|expects|estimates|projects|describes)|describes? (?:it|itself|them|this|the company) as|the filing|the company states|states that|is described as|the business report|annual report|IR report|KIRS|the document|the analyst report|research report)", re.I)
SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(])")
FIELDS = ("tagline", "overview", "products", "customers", "competition", "governance", "points", "risks")

SYSTEM = """You edit company profile sentences for a US-style stock research website (think Finviz or StockAnalysis company profiles).
Each input sentence refers to its own source (for example "the source says", "according to the report", "the report expects", "the company describes it as", "Source:").
Rewrite each sentence so it states the information directly, the way a professional American financial site would, with no reference to any source, report, filing, document, author or analyst note.
Rules:
- Keep every fact, number, unit, date, name and product exactly. Do not add facts or opinions.
- A forecast or judgment that came from the report becomes a plain expectation ("2026 sales are expected to ...", "Demand is expected to ...") or, for a company claim, "the company says" only if the claim is promotional and cannot be stated as fact (for example "the only domestic supplier").
- A sentence that is only about the source itself (what document it is, that it was AI generated, that it does not mention something, chart versus text discrepancies) becomes an empty string.
- Plain, concise American English. No em dashes, no en dashes, no middle dots, no double quotes, no semicolons unless needed.
- Return ONLY a JSON array of strings, the same length and order as the input."""


def load(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, list):
        for x in o:
            yield from strings(x)
    elif isinstance(o, dict):
        if "en" in o:
            yield from strings(o["en"])
        else:
            for v in o.values():
                if isinstance(v, (dict, list)):
                    yield from strings(v)


def collect():
    import build_stocks as B
    out = set()
    for f in glob.glob("screener_cache/profiles/*.json"):
        d = load(f, {})
        typ = (d.get("source") or {}).get("type")
        for k in FIELDS:
            for s in strings(d.get(k)):
                s = B.tidy_en(s, typ) or ""
                for sen in SPLIT.split(s.strip()):
                    if META.search(sen):
                        out.add(sen)
    return sorted(out)


def rewrite(batch):
    body = {"model": MODEL, "max_tokens": 8000, "system": SYSTEM,
            "messages": [{"role": "user", "content": json.dumps(batch, ensure_ascii=False)}]}
    for i in range(4):
        try:
            r = requests.post("https://api.anthropic.com/v1/messages", json=body, timeout=180,
                              headers={"x-api-key": KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
            if r.status_code in (429, 529) or r.status_code >= 500:
                time.sleep(10 * (i + 1))
                continue
            r.raise_for_status()
            txt = "".join(c.get("text", "") for c in r.json().get("content", []))
            arr = json.loads(txt[txt.index("["):txt.rindex("]") + 1])
            if isinstance(arr, list) and len(arr) == len(batch):
                return [str(x).strip() for x in arr]
        except Exception as e:
            print("[style] 실패", type(e).__name__, flush=True)
            time.sleep(5)
    return None


BAD = re.compile("[\u2014\u2013\u00b7\u201c\u201d\"]")


def main():
    if not KEY:
        sys.exit("ANTHROPIC_API_KEY 없음")
    cache = load(OUT, {})
    todo = [s for s in collect() if s not in cache]
    limit = int(os.environ.get("STYLE_MAX", "40000"))
    todo = todo[:limit]
    print(f"[style] 고칠 문장 {len(todo)}개 (기존 {len(cache)}개)", flush=True)
    batches = [todo[i:i + 40] for i in range(0, len(todo), 40)]
    done = [0]

    def job(b):
        res = rewrite(b)
        if not res:
            return
        for a, x in zip(b, res):
            x = BAD.sub(lambda m: "," if m.group(0) in "\u2014\u2013" else ("" if m.group(0) != "\u00b7" else ","), x).strip()
            if META.search(x) and x:
                continue                     # 아직 출처를 가리키면 쓰지 않음 (다음 실행에서 다시)
            cache[a] = x
        done[0] += 1
        if done[0] % 50 == 0:
            json.dump(cache, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
            print(f"[style] {done[0]}/{len(batches)} 묶음", flush=True)

    with ThreadPoolExecutor(6) as ex:
        list(ex.map(job, batches))
    json.dump(cache, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    print(f"[style] 완료: 표 {len(cache)}개", flush=True)


if __name__ == "__main__":
    main()
