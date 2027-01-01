"""점검: 관세청 data.go.kr 수출입총괄(15102108)에 수입, 무역수지 항목이 있는지, 국가별 수출입실적 API를 같은 키로 쓸 수 있는지 (키는 출력하지 않음)"""
import os
import requests
import xml.etree.ElementTree as ET
KEY = os.environ.get("DATA_GO_KR_KEY", "")
BASE = "https://apis.data.go.kr/1220000"


def show(path, **p):
    try:
        r = requests.get(f"{BASE}/{path}", params={"serviceKey": KEY, **p}, timeout=(20, 90))
        root = ET.fromstring(r.text)
    except Exception as e:
        print(path, "실패", type(e).__name__, getattr(locals().get("r"), "status_code", ""))
        return
    if root.tag == "OpenAPI_ServiceResponse":
        print(path, "게이트웨이", root.findtext(".//returnReasonCode"), root.findtext(".//returnAuthMsg"))
        return
    print(path, "resultCode", root.findtext(".//resultCode"), root.findtext(".//resultMsg"))
    items = list(root.iter("item"))
    print("  행", len(items))
    for it in items[:4]:
        print("  ", {c.tag: (c.text or "").strip() for c in it})


show("Newtrade/getNewtradeList", strtYymm="202611", endYymm="202612")
show("nationtrade/getNationtradeList", strtYymm="202611", endYymm="202611", cntyCd="CN")
