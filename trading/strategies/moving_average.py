"""
이동평균 골든크로스/데드크로스 전략

단기 이동평균이 장기 이동평균을 상향 돌파 → 매수
단기 이동평균이 장기 이동평균을 하향 돌파 → 매도
"""
from typing import List, Dict
from .base import BaseStrategy, Signal


class MovingAverageCrossStrategy(BaseStrategy):

    name = "MA_Cross"

    def __init__(self, short_window: int = 5, long_window: int = 20):
        self.short_window = short_window
        self.long_window = long_window

    def generate_signal(self, candles: List[Dict]) -> Signal:
        closes = self._closes(candles)
        if len(closes) < self.long_window + 1:
            return Signal.HOLD

        def sma(data: List[float], n: int) -> float:
            return sum(data[-n:]) / n

        short_now = sma(closes, self.short_window)
        long_now = sma(closes, self.long_window)
        short_prev = sma(closes[:-1], self.short_window)
        long_prev = sma(closes[:-1], self.long_window)

        # 골든크로스: 단기MA가 장기MA를 위로 돌파
        if short_prev <= long_prev and short_now > long_now:
            return Signal.BUY

        # 데드크로스: 단기MA가 장기MA를 아래로 돌파
        if short_prev >= long_prev and short_now < long_now:
            return Signal.SELL

        return Signal.HOLD
