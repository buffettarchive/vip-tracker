"""
fetch_stmt.py - 종목별 전체 재무제표 (손익계산서, 재무상태표, 현금흐름표) 표준 계정

DART fnlttSinglAcntAll(단일회사 전체 재무제표)에서 IFRS 계정 ID로 표준 계정을 골라 저장함.
  사업보고서 한 건에 당기, 전기, 전전기가 함께 있으므로 FY2025, FY2022 두 건으로 6년치 연간 자료가 됨.
  분기는 최근 정기보고서들(1분기, 반기, 3분기)의 3개월 값과 누적 값을 함께 저장함.
저장: screener_cache/stmt_{연도}_{보고서코드}.json  {회사 고유번호: {"fs": "CFS", "a": {계정: [당기, 전기, 전전기, 당기누적, 전기동기, 전기누적]}}}
이미 받은 회사는 다시 부르지 않음. 한 번에 STMT_BUDGET 건까지만 호출함.
"""
from concurrent.futures import ThreadPoolExecutor
import os, json, time, datetime as dt
import requests

KST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(KST).date()
CACHE = "screener_cache"
KEY = os.environ.get("DART_API_KEY", "")
BUDGET = int(os.environ.get("STMT_BUDGET", "8000"))
S = requests.Session()
calls = 0

# (저장 이름, 후보 계정 ID들, 후보 계정 이름들) : 계정 ID가 없을 때만 이름으로 찾음
ACC = [
    # 손익계산서
    ("rev", ["ifrs-full_Revenue", "ifrs_Revenue"], ["매출액", "수익(매출액)", "영업수익", "매출"]),
    ("cogs", ["ifrs-full_CostOfSales", "ifrs_CostOfSales"], ["매출원가", "영업비용"]),
    ("gp", ["ifrs-full_GrossProfit", "ifrs_GrossProfit"], ["매출총이익", "매출총이익(손실)"]),
    ("sga", ["dart_TotalSellingGeneralAdministrativeExpenses", "ifrs-full_SellingGeneralAndAdministrativeExpense"], ["판매비와관리비", "판매비와 관리비"]),
    ("rnd", ["ifrs-full_ResearchAndDevelopmentExpense"], ["경상연구개발비", "연구개발비"]),
    ("op", ["dart_OperatingIncomeLoss", "ifrs-full_ProfitLossFromOperatingActivities"], ["영업이익", "영업이익(손실)"]),
    ("oth_inc", ["dart_OtherGains", "ifrs-full_OtherIncome"], ["기타수익", "기타이익"]),
    ("oth_exp", ["dart_OtherLosses", "ifrs-full_OtherExpenseByFunction"], ["기타비용", "기타손실"]),
    ("fin_inc", ["ifrs-full_FinanceIncome", "dart_FinanceIncome"], ["금융수익"]),
    ("fin_cost", ["ifrs-full_FinanceCosts", "dart_FinanceCosts"], ["금융비용", "금융원가"]),
    ("int_exp", ["ifrs-full_InterestExpense"], ["이자비용"]),
    ("assoc", ["ifrs-full_ShareOfProfitLossOfAssociatesAndJointVenturesAccountedForUsingEquityMethod"], ["지분법이익", "지분법손익"]),
    ("pbt", ["ifrs-full_ProfitLossBeforeTax", "ifrs_ProfitLossBeforeTax"], ["법인세비용차감전순이익", "법인세비용차감전순이익(손실)"]),
    ("tax", ["ifrs-full_IncomeTaxExpenseContinuingOperations", "ifrs_IncomeTaxExpenseContinuingOperations"], ["법인세비용", "법인세비용(수익)"]),
    ("ni", ["ifrs-full_ProfitLoss", "ifrs_ProfitLoss"], ["당기순이익", "당기순이익(손실)", "분기순이익", "반기순이익"]),
    ("ni_own", ["ifrs-full_ProfitLossAttributableToOwnersOfParent"], ["지배기업의 소유주에게 귀속되는 당기순이익", "지배기업소유주지분"]),
    ("eps", ["ifrs-full_BasicEarningsLossPerShare", "ifrs-full_BasicEarningsLossPerShareFromContinuingOperations"], ["기본주당이익", "기본주당순이익", "기본주당이익(손실)"]),
    ("deps", ["ifrs-full_DilutedEarningsLossPerShare"], ["희석주당이익", "희석주당순이익"]),
    # 재무상태표
    ("cash", ["ifrs-full_CashAndCashEquivalents"], ["현금및현금성자산"]),
    ("sti", ["dart_ShortTermDepositsNotClassifiedAsCashEquivalents", "ifrs-full_OtherCurrentFinancialAssets", "ifrs-full_CurrentFinancialAssetsAtFairValueThroughProfitOrLoss"], ["단기금융상품"]),
    ("recv", ["ifrs-full_TradeAndOtherCurrentReceivables", "dart_ShortTermTradeReceivable", "ifrs-full_CurrentTradeReceivables"], ["매출채권", "매출채권 및 기타채권", "매출채권및기타채권"]),
    ("inv", ["ifrs-full_Inventories"], ["재고자산"]),
    ("ca", ["ifrs-full_CurrentAssets"], ["유동자산"]),
    ("ppe", ["ifrs-full_PropertyPlantAndEquipment"], ["유형자산"]),
    ("intang", ["ifrs-full_IntangibleAssetsOtherThanGoodwill", "ifrs-full_IntangibleAssetsAndGoodwill"], ["무형자산"]),
    ("nca", ["ifrs-full_NoncurrentAssets"], ["비유동자산"]),
    ("assets", ["ifrs-full_Assets"], ["자산총계"]),
    ("pay", ["ifrs-full_TradeAndOtherCurrentPayables", "dart_ShortTermTradePayables", "ifrs-full_TradeAndOtherCurrentPayablesToTradeSuppliers"], ["매입채무", "매입채무 및 기타채무", "매입채무및기타채무"]),
    ("std", ["ifrs-full_ShorttermBorrowings", "dart_ShortTermBorrowings"], ["단기차입금"]),
    ("cltd", ["ifrs-full_CurrentPortionOfLongtermBorrowings", "dart_CurrentPortionOfLongTermBorrowings"], ["유동성장기부채", "유동성장기차입금"]),
    ("cl", ["ifrs-full_CurrentLiabilities"], ["유동부채"]),
    ("bonds", ["dart_BondsIssued", "ifrs-full_NoncurrentPortionOfNoncurrentBondsIssued"], ["사채"]),
    ("ltd", ["ifrs-full_LongtermBorrowings", "dart_LongTermBorrowingsGross"], ["장기차입금"]),
    ("ncl", ["ifrs-full_NoncurrentLiabilities"], ["비유동부채"]),
    ("liab", ["ifrs-full_Liabilities"], ["부채총계"]),
    ("capstock", ["ifrs-full_IssuedCapital"], ["자본금"]),
    ("re", ["ifrs-full_RetainedEarnings"], ["이익잉여금", "이익잉여금(결손금)"]),
    ("tsy", ["ifrs-full_TreasuryShares", "dart_TreasuryStock"], ["자기주식"]),
    ("eq_own", ["ifrs-full_EquityAttributableToOwnersOfParent"], ["지배기업의 소유주에게 귀속되는 자본", "지배기업 소유주지분"]),
    ("nci", ["ifrs-full_NoncontrollingInterests"], ["비지배지분"]),
    ("eq", ["ifrs-full_Equity"], ["자본총계"]),
    # 현금흐름표
    ("cfo", ["ifrs-full_CashFlowsFromUsedInOperatingActivities"], ["영업활동현금흐름", "영업활동으로 인한 현금흐름", "영업활동 현금흐름"]),
    ("dep", ["ifrs-full_AdjustmentsForDepreciationExpense", "dart_DepreciationExpenses"], ["감가상각비"]),
    ("amort", ["ifrs-full_AdjustmentsForAmortisationExpense", "dart_AmortisationExpenses"], ["무형자산상각비"]),
    ("capex", ["ifrs-full_PurchaseOfPropertyPlantAndEquipment", "dart_PurchaseOfPropertyPlantAndEquipment"], ["유형자산의 취득", "유형자산의취득"]),
    ("capex_i", ["ifrs-full_PurchaseOfIntangibleAssets", "dart_PurchaseOfIntangibleAssets"], ["무형자산의 취득", "무형자산의취득"]),
    ("cfi", ["ifrs-full_CashFlowsFromUsedInInvestingActivities"], ["투자활동현금흐름", "투자활동으로 인한 현금흐름", "투자활동 현금흐름"]),
    ("div_paid", ["ifrs-full_DividendsPaidClassifiedAsFinancingActivities", "dart_DividendsPaid"], ["배당금의 지급", "배당금지급"]),
    ("buyback", ["dart_AcquisitionOfTreasuryShares", "ifrs-full_PaymentsToAcquireOrRedeemEntitysShares"], ["자기주식의 취득", "자기주식의취득"]),
    ("cff", ["ifrs-full_CashFlowsFromUsedInFinancingActivities"], ["재무활동현금흐름", "재무활동으로 인한 현금흐름", "재무활동 현금흐름"]),
]
SJ = {"BS": "bs", "IS": "is", "CIS": "is", "CF": "cf"}


def num(v):
    s = str(v or "").replace(",", "").strip()
    if s in ("", "-"):
        return None
    neg = s.startswith("(") and s.endswith(")")
    try:
        x = float(s.strip("()"))
    except ValueError:
        return None
    return -x if neg else x


def load(name, default):
    try:
        with open(f"{CACHE}/{name}", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save(name, data):
    with open(f"{CACHE}/{name}", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


def call(**p):
    global calls
    if calls >= BUDGET:
        return None
    p["crtfc_key"] = KEY
    for i in range(3):
        try:
            calls += 1
            time.sleep(0.12)
            j = S.get("https://opendart.fss.or.kr/api/fnlttSinglAcntAll.json", params=p, timeout=60).json()
            if j.get("status") == "020":
                print("DART 한도 초과"); return None
            return j.get("list") or []
        except Exception:
            time.sleep(3)
    return None


def parse(rows):
    out = {}
    # 손익은 IS 우선, 없으면 CIS (포괄손익계산서 한 장으로 내는 회사)
    by_sj = {}
    for r in rows:
        by_sj.setdefault(r.get("sj_div"), []).append(r)
    is_rows = by_sj.get("IS") or by_sj.get("CIS") or []
    groups = {"is": is_rows, "bs": by_sj.get("BS") or [], "cf": by_sj.get("CF") or []}
    sec = {k: "is" for k, *_ in ACC[:18]}
    sec.update({k: "bs" for k, *_ in ACC[18:41]})
    sec.update({k: "cf" for k, *_ in ACC[41:]})
    for key, ids, names in ACC:
        rs = groups[sec[key]]
        hit = next((r for i in ids for r in rs if (r.get("account_id") or "") == i), None)
        if hit is None:
            nm = {n.replace(" ", "") for n in names}
            hit = next((r for r in rs if (r.get("account_nm") or "").replace(" ", "") in nm), None)
        if hit is None:
            continue
        out[key] = [num(hit.get("thstrm_amount")), num(hit.get("frmtrm_amount")), num(hit.get("bfefrmtrm_amount")),
                    num(hit.get("thstrm_add_amount")), num(hit.get("frmtrm_q_amount")), num(hit.get("frmtrm_add_amount"))]
    return out


def shares_parse(rows):
    """주식의 총수(stockTotqySttus): 보통주 행의 발행주식 총수와 자기주식 수. 보통주 행이 비면 합계 행"""
    pick = None
    for want in ("보통", "합계"):
        for r in rows:
            if want in (r.get("se") or "").replace(" ", "") and num(r.get("istc_totqy")):
                pick = r; break
        if pick:
            break
    if not pick:
        return {}
    return {"issued": num(pick.get("istc_totqy")), "treasury": num(pick.get("tesstk_co")) or 0}


def shares_history(corps):
    """6개 사업연도와 최근 분기의 발행주식수 (EPS, 주식수 차트용)"""
    global calls
    y = TODAY.year
    for yy, rc in [(y, "11014"), (y, "11012"), (y, "11013")] + [(y - k, "11011") for k in range(1, 7)]:
        fname = f"shs_{yy}_{rc}.json"
        cache = load(fname, {})
        todo = [c for c in corps if c not in cache]
        if not todo:
            continue
        print(f"주식수 {yy} {rc}: {len(todo)}곳 남음")
        for i, c in enumerate(todo):
            if calls >= BUDGET or time.time() > DEADLINE:
                save(fname, cache); return
            p = {"crtfc_key": KEY, "corp_code": c, "bsns_year": str(yy), "reprt_code": rc}
            try:
                calls += 1
                time.sleep(0.12)
                j = S.get("https://opendart.fss.or.kr/api/stockTotqySttus.json", params=p, timeout=40).json()
            except Exception:
                continue
            if j.get("status") == "020":
                save(fname, cache); return
            cache[c] = shares_parse(j.get("list") or [])
            if i % 300 == 299:
                save(fname, cache)
        save(fname, cache)


def periods():
    y = TODAY.year
    # 최신 분기, 반기, 1분기와 직전 사업보고서, 3년 전 사업보고서 (6년치 연간)
    return [(y, "11014"), (y, "11012"), (y, "11013"), (y - 1, "11011"), (y - 1, "11014"), (y - 1, "11012"), (y - 1, "11013"), (y - 4, "11011")]


DEADLINE = time.time() + float(os.environ.get("STMT_MINUTES", "150")) * 60


def main():
    if not KEY:
        print("DART 키 없음"); return
    corps = load("corps.json", {})
    fin = load(f"fin3_{TODAY.year - 1}_11011.json", {}) or load(f"fin_{TODAY.year - 1}_11011.json", {})
    for y, rc in periods():
        fname = f"stmt_{y}_{rc}.json"
        cache = load(fname, {})
        todo = [c for c in corps if c not in cache]
        if not todo:
            continue
        print(f"{y} {rc}: {len(todo)}곳 남음, 호출 {calls}/{BUDGET}", flush=True)
        stop = False

        def one(c):
            fs = "CFS" if (fin.get(c) or {}).get("CFS") else "OFS"
            rows = call(corp_code=c, bsns_year=str(y), reprt_code=rc, fs_div=fs)
            if rows is None:
                return c, None
            if not rows and fs == "CFS":
                fs = "OFS"
                rows = call(corp_code=c, bsns_year=str(y), reprt_code=rc, fs_div=fs)
                if rows is None:
                    return c, None
            return c, ({"fs": fs, "cur": (rows[0].get("currency") or "KRW") if rows else None, "a": parse(rows)} if rows else {"fs": None, "a": {}})
        # DART 응답이 느려(건당 1~2초) 4개씩 동시에, 정해진 시간(STMT_MINUTES)이 지나면 저장하고 멈춤
        for k in range(0, len(todo), 40):
            if time.time() > DEADLINE:
                print("시간 제한, 저장 후 멈춤", flush=True); stop = True; break
            with ThreadPoolExecutor(4) as ex:
                res = list(ex.map(one, todo[k:k + 40]))
            for c, v in res:
                if v is None:
                    stop = True
                else:
                    cache[c] = v
            if stop:
                break
            if k % 400 == 0:
                save(fname, cache)
        save(fname, cache)
        if stop:
            break
    shares_history(corps)
    print(f"재무제표와 주식수: 호출 {calls}건")


if __name__ == "__main__":
    main()
