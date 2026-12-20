"""ops/probe.py - 소유상황보고서 세부변동내역 원문 행"""
import os, re, io, zipfile, requests, sys
sys.path.insert(0, ".")
from bizlib import grid
KEY = os.environ.get("DART_API_KEY", "")
for rno in ("20261218000463",):
    r = requests.get("https://opendart.fss.or.kr/api/document.xml", params={"crtfc_key": KEY, "rcept_no": rno}, timeout=60)
    z = zipfile.ZipFile(io.BytesIO(r.content))
    x = z.read(max(z.namelist(), key=lambda n: z.getinfo(n).file_size)).decode("utf-8", "replace")
    for tb in re.findall(r"<TABLE.*?</TABLE>", x, flags=re.S | re.I):
        if "보고사유" in tb:
            trs = re.findall(r"<TR.*?</TR>", tb, flags=re.S | re.I)
            for t in trs[:4]:
                print("RAW", re.sub(r"\s+", " ", t)[:900])
            for row in grid(tb)[:6]:
                print("GRID | " + " | ".join(row)[:300])
