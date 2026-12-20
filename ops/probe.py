"""ops/probe.py - 잠정실적, 배당결정 공시 표 구조"""
import os, io, re, zipfile, requests, sys
sys.path.insert(0, ".")
from bizlib import grid
KEY = os.environ["DART_API_KEY"]
def doc(rno):
    r = requests.get("https://opendart.fss.or.kr/api/document.xml", params={"crtfc_key": KEY, "rcept_no": rno}, timeout=40)
    z = zipfile.ZipFile(io.BytesIO(r.content)); raw = z.read(max(z.namelist(), key=lambda n: z.getinfo(n).file_size))
    for enc in ("utf-8", "euc-kr"):
        try: return raw.decode(enc)
        except UnicodeDecodeError: pass
for rno in ("20261112900558", "20261103900296", "20261029800803", "20261204900755"):
    x = doc(rno)
    print("=====", rno, len(x))
    for tb in re.findall(r"<TABLE.*?</TABLE>", x, flags=re.S | re.I)[:3]:
        for row in grid(tb)[:22]:
            print("  |", " | ".join(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c)).strip()[:28] for c in row))
        print("  ---")
