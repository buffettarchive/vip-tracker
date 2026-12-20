"""ops/probe.py - DART XBRL 부문 정보 형식 점검"""
import os, re, io, zipfile, requests
from collections import Counter
KEY = os.environ.get("DART_API_KEY", "")
for corp in ("00126380", "01596656", "01152470", "00336297"):
    j = requests.get("https://opendart.fss.or.kr/api/list.json", params={"crtfc_key": KEY, "corp_code": corp, "bgn_de": "20260101", "pblntf_detail_ty": "A001", "page_count": 5}, timeout=20).json()
    lst = j.get("list") or []
    if not lst:
        print(corp, "no annual report", j.get("message")); continue
    rno = lst[0]["rcept_no"]
    z = requests.get("https://opendart.fss.or.kr/api/fnlttXbrl.xml", params={"crtfc_key": KEY, "rcept_no": rno, "reprt_code": "11011"}, timeout=120).content
    print(f"\n===== {corp} {lst[0]['corp_name']} {rno} zip {len(z)} {z[:60]!r}")
    try:
        zf = zipfile.ZipFile(io.BytesIO(z))
    except Exception as e:
        print("not zip", e); continue
    print("files", [(n.filename, n.file_size) for n in zf.infolist()][:12])
    inst = [n for n in zf.infolist() if n.filename.endswith(".xbrl") or n.filename.endswith(".xml") and "lab" not in n.filename and "pre" not in n.filename and "cal" not in n.filename and "def" not in n.filename]
    if not inst: continue
    x = zf.read(max(inst, key=lambda n: n.file_size)).decode("utf-8", "replace")
    axes = Counter(re.findall(r'dimension="([^"]+)"', x))
    print("axes", axes.most_common(15))
    # contexts with a segment axis
    ctx = {}
    for m in re.finditer(r'<xbrli:context id="([^"]+)">(.*?)</xbrli:context>', x, re.S):
        dims = re.findall(r'dimension="([^"]+)"[^>]*>([^<]+)<', m.group(2))
        per = re.findall(r"<xbrli:(?:endDate|instant)>([^<]+)<", m.group(2))
        ctx[m.group(1)] = (dims, per[-1] if per else "")
    seg = {k: v for k, v in ctx.items() if any("Segment" in d[0] or "부문" in d[0] for d in v[0])}
    print("segment contexts", len(seg))
    for concept in ("ifrs-full:Revenue", "ifrs-full:RevenueFromContractsWithCustomers", "dart:OperatingIncomeLoss", "ifrs-full:ProfitLossFromOperatingActivities"):
        hits = re.findall(r"<" + concept + r' [^>]*contextRef="([^"]+)"[^>]*>([^<]+)<', x)
        sh = [(seg[c][0], seg[c][1], v) for c, v in hits if c in seg]
        print(concept, "all", len(hits), "segment", len(sh))
        for d, per, v in sh[:14]:
            print("   ", per, d, v)
