"""ops/probe.py - 소유상황보고서 본문 표 구조"""
import os, re, io, zipfile, requests, sys
sys.path.insert(0, ".")
from bizlib import grid
KEY = os.environ.get("DART_API_KEY", "")
for rno in ("20261218000463", "20261218000104"):
    r = requests.get("https://opendart.fss.or.kr/api/document.xml", params={"crtfc_key": KEY, "rcept_no": rno}, timeout=60)
    z = zipfile.ZipFile(io.BytesIO(r.content))
    x = z.read(max(z.namelist(), key=lambda n: z.getinfo(n).file_size)).decode("utf-8", "replace")
    print("\n######", rno, len(x))
    for i, tb in enumerate(re.findall(r"<TABLE.*?</TABLE>", x, flags=re.S | re.I)):
        g = grid(tb)
        print(f"  [T{i}] rows {len(g)}")
        for row in g[:6]:
            print("     | " + " | ".join(row)[:240])
    print("  raw snippet:", re.sub(r"\s+", " ", x[x.find("세부"):x.find("세부") + 1500]))
