"""collib.py - 스크리너 화면용 열 단위 JSON ({"meta", "cols"}): 같은 값을 행 단위보다 gzip 전송량 약 20% 작게

docs/screener.json, docs/etf.json(행 단위)은 그대로 두고 화면만 이 파일을 읽음 (없거나 깨지면 행 단위 파일로)
"""
import json


def _v(x):
    return int(x) if isinstance(x, float) and x.is_integer() and abs(x) < 2 ** 53 else x


def write_cols(path, meta, rows):
    n = len(meta["fields"])
    cols = [[_v(r[i]) for r in rows] for i in range(n)]
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "cols": cols}, f, ensure_ascii=False, separators=(",", ":"))
