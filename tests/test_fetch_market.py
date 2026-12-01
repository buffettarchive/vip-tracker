"""
fetch_market.py 오프라인 테스트

실행: python -m unittest discover -s tests -v

2026-12-01 수정 검증
  1. 전일종가(prev_close)가 이틀 전 종가(chartPreviousClose)가 아니라 직전 거래일 종가인지
  2. 야간선물(KM=F)처럼 시세가 없는 종목이 있어도 나머지 지표가 정상 저장되는지

네트워크는 쓰지 않는다. tests/fixtures/의 실제 응답과 손으로 만든 응답을 s.get에 물린다.
"""

import datetime as dt
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("GH_TOKEN", "test-token")

import fetch_market as fm  # noqa: E402

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
KST = dt.timezone(dt.timedelta(hours=9))


def load_fixture(name):
    with open(os.path.join(FIXTURES, name), encoding="utf-8") as f:
        return json.load(f)


def fake_response(payload):
    """requests 응답 대신 .json()만 흉내내는 객체."""
    resp = mock.Mock()
    resp.json.return_value = payload
    return resp


def chart_payload(bars, regular_market_price, regular_market_time, change_pct=None,
                  tz="Asia/Seoul", chart_previous_close=None):
    """(거래일, 종가) 목록으로 Yahoo chart 응답을 만든다. close가 None이면 미체결 봉."""
    timestamps, closes = [], []
    for day, close in bars:
        d = dt.datetime.strptime(day, "%Y-%m-%d").replace(hour=9, tzinfo=KST)
        timestamps.append(int(d.timestamp()))
        closes.append(close)
    meta = {
        "symbol": "TEST",
        "exchangeTimezoneName": tz,
        "regularMarketPrice": regular_market_price,
        "regularMarketTime": int(regular_market_time.timestamp()),
    }
    if change_pct is not None:
        meta["regularMarketChangePercent"] = change_pct
    if chart_previous_close is not None:
        meta["chartPreviousClose"] = chart_previous_close
    return {"chart": {"result": [{
        "meta": meta,
        "timestamp": timestamps,
        "indicators": {"quote": [{"close": closes}]},
    }], "error": None}}


class PreviousCloseTest(unittest.TestCase):
    def test_real_kospi_uses_previous_trading_day_close(self):
        """실제 ^KS11 응답: 전일(11-30) 종가 5221.17을 써야 한다. 이틀 전(11-27) 4915.68이 아니다."""
        payload = load_fixture("yahoo_ks11_1mo.json")
        with mock.patch.object(fm.s, "get", return_value=fake_response(payload)):
            q = fm.fetch_quote("^KS11")
        bar_closes = [b[1] for b in fm.daily_closes(payload["chart"]["result"][0])]
        self.assertAlmostEqual(q["prev_close"], round(bar_closes[-2], 2), places=2)
        self.assertNotAlmostEqual(q["prev_close"], round(bar_closes[-3], 2), places=2)
        self.assertAlmostEqual(q["change"], round(q["price"] - q["prev_close"], 2), places=2)
        # Yahoo가 계산한 등락률과 같은 방향·같은 크기여야 한다(부풀림 없음)
        ref = payload["chart"]["result"][0]["meta"]["regularMarketChangePercent"]
        self.assertLess(abs(q["change_pct"] - ref), 0.2)

    def test_chart_previous_close_is_ignored(self):
        """chartPreviousClose가 이틀 전 값이어도 전일종가 계산에 끌려가지 않는다."""
        payload = chart_payload(
            [("2026-11-26", 4915.68), ("2026-11-27", 4915.68),
             ("2026-11-30", 5221.17), ("2026-12-01", 5339.19)],
            regular_market_price=5339.19,
            regular_market_time=dt.datetime(2026, 12, 1, 13, 0, tzinfo=KST),
            chart_previous_close=4915.68,
        )
        with mock.patch.object(fm.s, "get", return_value=fake_response(payload)):
            q = fm.fetch_quote("^KS11")
        self.assertEqual(q["prev_close"], 5221.17)
        self.assertEqual(q["change"], 118.02)
        self.assertEqual(q["change_pct"], 2.26)

    def test_before_open_shows_last_session_move(self):
        """장 시작 전(오늘 봉 없음)에는 마지막 봉이 그날 종가이고, 전일종가는 그 앞 봉이다.
        즉 11-30 종가 5221.17 / 11-27 종가 4915.68 → +6.21%(11-30의 등락률)가 맞다."""
        payload = chart_payload(
            [("2026-11-27", 4915.68), ("2026-11-30", 5221.17)],
            regular_market_price=5221.17,
            regular_market_time=dt.datetime(2026, 11, 30, 15, 30, tzinfo=KST),
        )
        with mock.patch.object(fm.s, "get", return_value=fake_response(payload)):
            q = fm.fetch_quote("^KS11")
        self.assertEqual(q["prev_close"], 4915.68)
        self.assertEqual(q["change_pct"], 6.21)

    def test_null_close_bar_is_skipped(self):
        """오늘 봉이 미체결(null)이면 건너뛰고 전일종가를 쓴다."""
        payload = chart_payload(
            [("2026-11-28", 4915.68), ("2026-11-30", 5221.17), ("2026-12-01", None)],
            regular_market_price=5221.17,
            regular_market_time=dt.datetime(2026, 11, 30, 15, 30, tzinfo=KST),
        )
        with mock.patch.object(fm.s, "get", return_value=fake_response(payload)):
            q = fm.fetch_quote("^KS11")
        self.assertEqual(q["prev_close"], 4915.68)

    def test_single_bar_falls_back_to_meta(self):
        """봉이 하나뿐이면(데이터 결손) Yahoo 종가 값으로 대체한다."""
        payload = chart_payload(
            [("2026-12-01", 829.25)],
            regular_market_price=829.25,
            regular_market_time=dt.datetime(2026, 12, 1, 13, 0, tzinfo=KST),
            chart_previous_close=810.01,
        )
        with mock.patch.object(fm.s, "get", return_value=fake_response(payload)):
            q = fm.fetch_quote("^KS200")
        self.assertEqual(q["prev_close"], 810.01)


class NightFuturesTest(unittest.TestCase):
    def test_delisted_symbol_returns_none_without_raising(self):
        """KM=F는 Yahoo에서 404(상장폐지). 예외 대신 None을 돌려주고 로그만 남긴다."""
        payload = load_fixture("yahoo_kmf_notfound.json")
        with mock.patch.object(fm.s, "get", return_value=fake_response(payload)):
            self.assertIsNone(fm.fetch_quote("KM=F"))

    def test_main_keeps_going_when_night_futures_missing(self):
        """야간선물이 없어도 KOSPI·KOSDAQ·S&P 500·USD/KRW는 저장되고 항목만 빠진다."""
        prices = {"^KS11": 5339.19, "^KQ11": 741.44, "^GSPC": 7344.73, "KRW=X": 1323.8}
        saved = {}

        def fake_fetch_quote(symbol):
            if symbol == "KM=F":
                return None
            p = prices[symbol]
            return {"price": p, "prev_close": 1.0, "change": p - 1, "change_pct": (p - 1) * 100}

        def fake_put(data, sha, _retry=0):
            saved.update(data)
            return True

        with mock.patch.object(fm, "fetch_quote", side_effect=fake_fetch_quote), \
                mock.patch.object(fm, "fetch_history", return_value=None), \
                mock.patch.object(fm, "gh_get_file", return_value=None), \
                mock.patch.object(fm, "gh_put_file", side_effect=fake_put), \
                mock.patch.object(fm.time, "sleep", return_value=None):
            fm.main()

        self.assertEqual(set(saved["quotes"]), {"KOSPI", "KOSDAQ", "S&P 500", "USD/KRW"})
        self.assertNotIn("야간선물", saved["quotes"])
        self.assertIn("updated_at", saved)

    def test_night_futures_appears_when_symbol_works_again(self):
        """KM=F가 되살아나면(또는 후보를 바꾸면) 야간선물이 다시 저장된다."""
        payload = chart_payload(
            [("2026-11-28", 828.0), ("2026-12-01", 835.5)],
            regular_market_price=835.5,
            regular_market_time=dt.datetime(2026, 12, 1, 6, 0, tzinfo=KST),
        )
        saved = {}

        def fake_put(data, sha, _retry=0):
            saved.update(data)
            return True

        with mock.patch.object(fm.s, "get", return_value=fake_response(payload)), \
                mock.patch.object(fm, "fetch_history", return_value=None), \
                mock.patch.object(fm, "gh_get_file", return_value=None), \
                mock.patch.object(fm, "gh_put_file", side_effect=fake_put), \
                mock.patch.object(fm.time, "sleep", return_value=None):
            fm.main()

        self.assertIn("야간선물", saved["quotes"])
        self.assertEqual(saved["quotes"]["야간선물"]["price"], 835.5)
        self.assertEqual(saved["quotes"]["야간선물"]["prev_close"], 828.0)


if __name__ == "__main__":
    unittest.main()
