"""ops/probe.py - 사업보고서 '주요 제품 및 서비스', '매출 및 수주상황' 표 원문 점검"""
import os, re, io, zipfile, requests
KEY = os.environ.get("DART_API_KEY", "")
CORPS = ["01596656", "00336297", "01152470", "00141556", "00688358", "00551920", "01042711", "00482426", "00173078"]
WANT = ("2.주요제품및서비스", "4.매출및수주상황", "2.주요제품등에관한사항", "4.매출에관한사항")


def cell(t):
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"&nbsp;|&#160;", " ", t)
    return re.sub(r"\s+", " ", t).strip()


for corp in CORPS:
    j = requests.get("https://opendart.fss.or.kr/api/list.json", params={"crtfc_key": KEY, "corp_code": corp, "bgn_de": "20260101", "pblntf_detail_ty": "A001", "page_count": 5}, timeout=20).json()
    lst = j.get("list") or []
    if not lst:
        print(corp, "no annual", j.get("message")); continue
    rno = lst[0]["rcept_no"]
    z = requests.get("https://opendart.fss.or.kr/api/document.xml", params={"crtfc_key": KEY, "rcept_no": rno}, timeout=120).content
    zf = zipfile.ZipFile(io.BytesIO(z))
    x = zf.read(sorted(zf.infolist(), key=lambda i: -i.file_size)[0]).decode("utf-8", "replace")
    print(f"\n######## {corp} {lst[0]['corp_name']} {rno}")
    parts = re.split(r"(<TITLE[^>]*>.*?</TITLE>)", x)
    take = False
    for p in parts:
        if p.startswith("<TITLE"):
            title = cell(p)
            take = title.replace(" ", "").startswith(WANT)
            if take:
                print(f"\n=== {title}")
            continue
        if not take:
            continue
        # 표 사이 문단 일부와 표 행
        for blk in re.split(r"(<TABLE.*?</TABLE>)", p, flags=re.S | re.I):
            if blk[:6].upper() == "<TABLE":
                rows = re.findall(r"<TR[^>]*>(.*?)</TR>", blk, flags=re.S | re.I)
                print("  [TABLE]")
                for r in rows[:28]:
                    cells = []
                    for m in re.finditer(r"<(T[DHE])([^>]*)>(.*?)</T[DHE]>", r, flags=re.S | re.I):
                        a = m.group(2)
                        span = "".join(f"{k}{v}" for k, v in re.findall(r'(COLSPAN|ROWSPAN)="(\d+)"', a, flags=re.I) if v != "1")
                        cells.append(cell(m.group(3)) + (f"<{span}>" if span else ""))
                    print("   | " + " | ".join(cells)[:260])
            else:
                t = cell(blk)
                if t:
                    print("  " + t[:200])
