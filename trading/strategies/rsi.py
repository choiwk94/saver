"""
RSI(상대강도지수) 기반 전략

RSI < oversold_level  → 매수 (과매도 구간)
RSI > overbought_level → 매도 (과매수 구간)
"""
from typing import List, Dict
from .base import BaseStrategy, Signal


class RSIStrategy(BaseStrategy):

    name = "RSI"

    def __init__(self, period: int = 14, oversold: float = 30.0, overbought: float = 70.0):
        self.period = period
        self.oversold = oversold
        self.overbought = overbought

    def generate_signal(self, candles: List[Dict]) -> Signal:
        closes = self._closes(candles)
        rsi = self._rsi(closes, self.period)
        if rsi is None:
            return Signal.HOLD

        if rsi < self.oversold:
            return Signal.BUY
        if rsi > self.overbought:
            return Signal.SELL
        return Signal.HOLD

    def _rsi(self, closes: List[float], period: int) -> float | None:
        if len(closes) < period + 1:
            return None

        deltas = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
        gains = [d if d > 0 else 0.0 for d in deltas]
        losses = [-d if d < 0 else 0.0 for d in deltas]

        # 초기 평균
        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period

        # Wilder 평활 이동평균
        for i in range(period, len(gains)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period

        if avg_gain == 0 and avg_loss == 0:
            return 50.0  # 가격 변동 없음 → 중립
        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        return 100.0 - (100.0 / (1 + rs))
