"""exports_api.py - 관세청 data.go.kr OpenAPI 공통 호출 (재시도, 게이트웨이 오류 처리). 키 값은 출력하지 않는다."""
import os
import time
import xml.etree.ElementTree as ET

import requests

KEY = os.environ.get("DATA_GO_KR_KEY", "")
BASE = "https://apis.data.go.kr/1220000"
SGG_HS = "sigunguperprlstperacrs/getSigunguPerPrlstPerAcrs"     # 15134343 시군구별 품목별 (천 달러, HsSgn 6자리, 최대 12개월)
SGG_ALL = "sigunguperimexacrs/getSigunguPerImexAcrs"            # 15134344 시군구별 (천 달러)
NAT_HS = "Itemtrade/getItemtradeList"                            # 15101609 품목별 (달러)
S = requests.Session()
CALLS = {"n": 0}


class ApiError(Exception):
    pass


def call(path, **params):
    """item 목록. 결과 코드 00이 아니면 ApiError, 통신 실패는 지수 대기 후 5번까지 재시도"""
    last = None
    for attempt in range(5):
        CALLS["n"] += 1
        time.sleep(0.2)
        try:
            r = S.get(f"{BASE}/{path}", params={"serviceKey": KEY, **params}, timeout=(10, 90))
            root = ET.fromstring(r.text)
        except Exception as e:
            last = type(e).__name__
            time.sleep(2 * 2 ** attempt)
            continue
        if root.tag == "OpenAPI_ServiceResponse":
            rc = root.findtext(".//returnReasonCode") or "?"
            if rc in ("20", "22", "30", "31", "32", "33"):          # 접근 거부, 일일 한도 초과, 키 미등록, 기한 만료 등: 다시 불러도 같음
                raise ApiError(f"{path}: 게이트웨이 {rc} {root.findtext('.//returnAuthMsg')}")
            last = f"게이트웨이 {rc}"
            time.sleep(2 * 2 ** attempt)
            continue
        code = root.findtext(".//resultCode")
        if code != "00":
            raise ApiError(f"{path} {params}: {code} {root.findtext('.//resultMsg')}")
        return [{c.tag: (c.text or "").strip() for c in it} for it in root.iter("item")]
    raise ApiError(f"{path} {params}: 5회 실패 ({last})")


def kusd(s):
    """'13,589' 같은 천 달러 문자열을 정수로. 빈 값은 None"""
    s = (s or "").replace(",", "").strip()
    if s in ("", "-"):
        return None
    return int(round(float(s)))


def ym_int(s):
    """'2026.11' -> 202611, 합계 행 등은 None"""
    s = (s or "").replace(".", "").strip()
    return int(s) if len(s) == 6 and s.isdigit() else None
