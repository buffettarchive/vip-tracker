"""시군구별 품목별 수출입실적 (data.go.kr 15134343) 프로브. 사실만 출력, 키는 출력하지 않는다."""
import os
import sys
import time
import xml.etree.ElementTree as ET
import requests

KEY = os.environ.get("DATA_GO_KR_KEY", "") or sys.exit("키 없음")
U = "https://apis.data.go.kr/1220000/sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"


def call(s, e, hs, sido):
    time.sleep(0.25)
    try:
        r = requests.get(U, params={"serviceKey": KEY, "strtYymm": s, "endYymm": e, "HsSgn": hs, "sidoCd": sido}, timeout=90)
    except Exception as x:
        print("- 요청 실패", type(x).__name__); return []
    t = r.text.replace(KEY, "***")
    try:
        root = ET.fromstring(r.text)
    except ET.ParseError:
        print("- 파싱 실패", r.status_code, t[:200]); return []
    items = [{c.tag: (c.text or "").strip() for c in it} for it in root.iter("item")]
    print(f"- {hs} sido {sido} {s}~{e}: http {r.status_code}, {root.findtext('.//resultCode') or root.findtext('.//returnReasonCode')} {root.findtext('.//resultMsg') or root.findtext('.//returnAuthMsg')}, {len(items)}행, {len(t)}바이트")
    return items


it = call("202611", "202611", "854232", "41")
for x in it[:4] + it[-2:]:
    print("  ", x)
if not it:
    sys.exit("자료 없음: 활용신청 여부 확인")
for sido in ("11", "26", "27", "28", "29", "30", "31", "36", "41", "42", "43", "44", "45", "46", "47", "48", "49", "50", "51", "52", "12"):
    for x in call("202611", "202611", "854232", sido):
        if x.get("sggNm") and (x.get("expUsdAmt") or "0").replace(",", "") not in ("0", ""):
            print("    ", x["priodTitle"], x["sggNm"], x["expUsdAmt"])
for s, e in (("201001", "201012"), ("201601", "201612"), ("202501", "202512"), ("202501", "202601")):
    y = call(s, e, "854232", "43")
    print("  ", sorted({x.get("priodTitle") for x in y})[:3], len({x.get("priodTitle") for x in y}))
y = call("202611", "202611", "8542", "41"); print("  4자리", y[:2])
