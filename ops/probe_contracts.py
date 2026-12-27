"""단일판매ㆍ공급계약 공시 본문 표 구조와 조달청 나라장터 낙찰정보 API 응답 점검 (1회성 프로브)"""
import io, json, os, re, sys, zipfile, requests
sys.path.insert(0, ".")
from bizlib import grid

KEY = os.environ.get("DART_API_KEY", "")
GK = os.environ.get("DATA_GO_KR_KEY", "")
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0"
RNOS = sys.argv[1].split(",")


def doc(rno):
    r = S.get("https://opendart.fss.or.kr/api/document.xml", params={"crtfc_key": KEY, "rcept_no": rno}, timeout=40)
    if r.content[:2] != b"PK":
        return "NOTZIP " + r.text[:200]
    z = zipfile.ZipFile(io.BytesIO(r.content))
    raw = z.read(max(z.namelist(), key=lambda n: z.getinfo(n).file_size))
    for enc in ("utf-8", "euc-kr", "cp949"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", "ignore")


for rno in RNOS:
    x = doc(rno)
    print("=" * 30, rno, len(x))
    if x.startswith("NOTZIP"):
        print(x); continue
    t = re.search(r"<DOCUMENT-NAME[^>]*>(.*?)</DOCUMENT-NAME>", x, re.S)
    print("NAME", t.group(1) if t else "-")
    for i, tb in enumerate(re.findall(r"<TABLE.*?</TABLE>", x, flags=re.S | re.I)[:6]):
        g = grid(tb)
        print("-- table", i, len(g))
        for r in g[:45]:
            print(" | ".join(c[:70] for c in r))

print("=" * 30, "G2B")
for ep in ["1230000/as/ScsbidInfoService/getScsbidListSttusServc", "1230000/as/ScsbidInfoService/getScsbidListSttusThng", "1230000/as/ScsbidInfoService/getScsbidListSttusCnstwk",
           "1230000/ao/CntrctInfoService/getCntrctInfoListServc", "1230000/ao/CntrctInfoService/getCntrctInfoListThng"]:
    try:
        r = S.get("https://apis.data.go.kr/" + ep, params={"serviceKey": GK, "numOfRows": 2, "pageNo": 1, "inqryDiv": 1, "inqryBgnDt": "202612010000", "inqryEndDt": "202612052359", "type": "json"}, timeout=30)
        print(ep, r.status_code, r.text[:700].replace("\n", " "))
    except Exception as e:
        print(ep, "ERR", e)
