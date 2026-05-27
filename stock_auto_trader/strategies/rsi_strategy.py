"""RSI 과매도/과매수 역추세 전략."""
import pandas as pd

from config import config
from strategies.base import BaseStrategy, Signal, TradeSignal
from utils.indicators import rsi


class RSIStrategy(BaseStrategy):
    """RSI가 과매도 구간에서 반등 → 매수, 과매수 구간에서 하락 → 매도."""

    def __init__(self, period: int = None, oversold: float = None, overbought: float = None):
        super().__init__("RSI")
        self.period = period or config.rsi_period
        self.oversold = oversold or config.rsi_oversold
        self.overbought = overbought or config.rsi_overbought

    def generate_signal(self, df: pd.DataFrame, stock_code: str) -> TradeSignal:
        if len(df) < self.period + 2:
            return TradeSignal(Signal.HOLD, stock_code, self._last_close(df), "데이터 부족")

        rsi_vals = rsi(df["close"], self.period)
        prev_rsi = float(rsi_vals.iloc[-2])
        curr_rsi = float(rsi_vals.iloc[-1])
        price = float(df["close"].iloc[-1])

        # 과매도 → 반등 확인 후 매수
        if prev_rsi < self.oversold and curr_rsi >= self.oversold:
            return TradeSignal(Signal.BUY, stock_code, price,
                               f"RSI 과매도 반등 ({prev_rsi:.1f}→{curr_rsi:.1f})", 1.0)

        # 과매수 → 하락 확인 후 매도
        if prev_rsi > self.overbought and curr_rsi <= self.overbought:
            return TradeSignal(Signal.SELL, stock_code, price,
                               f"RSI 과매수 하락 ({prev_rsi:.1f}→{curr_rsi:.1f})", 1.0)

        return TradeSignal(Signal.HOLD, stock_code, price, f"RSI {curr_rsi:.1f}")
