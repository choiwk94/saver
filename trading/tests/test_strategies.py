"""전략 유닛 테스트 — API 연결 없이 실행 가능"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from strategies import MovingAverageCrossStrategy, RSIStrategy, Signal


def make_candles(closes):
    """종가 리스트 → candles 포맷 변환 (최신→과거 역순)"""
    candles = []
    for i, close in enumerate(reversed(closes)):
        candles.append({"date": f"2024010{i+1}", "open": close, "high": close + 100,
                        "low": close - 100, "close": close, "volume": 100000})
    return candles  # 최신이 index 0


class TestMovingAverage:

    def test_buy_signal_on_golden_cross(self):
        # 21개 낮은 가격 뒤에 1개 급등 → 단기MA가 장기MA를 위로 돌파(골든크로스)
        closes = [1000] * 21 + [5000]
        candles = make_candles(closes)
        strategy = MovingAverageCrossStrategy(short_window=5, long_window=20)
        assert strategy.generate_signal(candles) == Signal.BUY

    def test_sell_signal_on_dead_cross(self):
        # 21개 높은 가격 뒤에 1개 급락 → 단기MA가 장기MA를 아래로 돌파(데드크로스)
        closes = [5000] * 21 + [1000]
        candles = make_candles(closes)
        strategy = MovingAverageCrossStrategy(short_window=5, long_window=20)
        assert strategy.generate_signal(candles) == Signal.SELL

    def test_hold_on_insufficient_data(self):
        candles = make_candles([1000] * 10)
        strategy = MovingAverageCrossStrategy(short_window=5, long_window=20)
        assert strategy.generate_signal(candles) == Signal.HOLD

    def test_hold_on_flat_prices(self):
        closes = [1000] * 30
        candles = make_candles(closes)
        strategy = MovingAverageCrossStrategy(short_window=5, long_window=20)
        assert strategy.generate_signal(candles) == Signal.HOLD


class TestRSI:

    def test_buy_signal_when_oversold(self):
        # 지속 하락 → RSI 낮음
        closes = [1000 - i * 30 for i in range(30)]
        candles = make_candles(closes)
        strategy = RSIStrategy(period=14, oversold=30, overbought=70)
        assert strategy.generate_signal(candles) == Signal.BUY

    def test_sell_signal_when_overbought(self):
        # 지속 상승 → RSI 높음
        closes = [1000 + i * 30 for i in range(30)]
        candles = make_candles(closes)
        strategy = RSIStrategy(period=14, oversold=30, overbought=70)
        assert strategy.generate_signal(candles) == Signal.SELL

    def test_hold_on_insufficient_data(self):
        candles = make_candles([1000] * 10)
        strategy = RSIStrategy(period=14)
        assert strategy.generate_signal(candles) == Signal.HOLD

    def test_rsi_flat_price(self):
        closes = [1000] * 30
        candles = make_candles(closes)
        strategy = RSIStrategy(period=14)
        # 변동 없으면 HOLD
        assert strategy.generate_signal(candles) == Signal.HOLD


if __name__ == "__main__":
    import unittest

    # 간단한 테스트 러너
    passed = 0
    failed = 0
    for cls in [TestMovingAverage, TestRSI]:
        obj = cls()
        for method in [m for m in dir(cls) if m.startswith("test_")]:
            try:
                getattr(obj, method)()
                print(f"  PASS  {cls.__name__}::{method}")
                passed += 1
            except AssertionError as e:
                print(f"  FAIL  {cls.__name__}::{method} — {e}")
                failed += 1
            except Exception as e:
                print(f"  ERROR {cls.__name__}::{method} — {e}")
                failed += 1

    print(f"\n결과: {passed}개 통과, {failed}개 실패")
    sys.exit(0 if failed == 0 else 1)
