"""이동평균 골든크로스 / 데드크로스 전략."""
import pandas as pd

from config import config
from strategies.base import BaseStrategy, Signal, TradeSignal
from utils.indicators import sma


class MAStrategy(BaseStrategy):
    """단기 MA가 장기 MA를 상향돌파 → 매수, 하향돌파 → 매도."""

    def __init__(self, short: int = None, long: int = None):
        super().__init__("MA CrossOver")
        self.short = short or config.ma_short
        self.long = long or config.ma_long

    def generate_signal(self, df: pd.DataFrame, stock_code: str) -> TradeSignal:
        if len(df) < self.long + 2:
            return TradeSignal(Signal.HOLD, stock_code, self._last_close(df), "데이터 부족")

        close = df["close"]
        ma_s = sma(close, self.short)
        ma_l = sma(close, self.long)

        prev_s, prev_l = ma_s.iloc[-2], ma_l.iloc[-2]
        curr_s, curr_l = ma_s.iloc[-1], ma_l.iloc[-1]
        price = float(close.iloc[-1])

        if prev_s <= prev_l and curr_s > curr_l:
            return TradeSignal(Signal.BUY, stock_code, price,
                               f"골든크로스 MA{self.short}>{self.long}", 1.0)

        if prev_s >= prev_l and curr_s < curr_l:
            return TradeSignal(Signal.SELL, stock_code, price,
                               f"데드크로스 MA{self.short}<{self.long}", 1.0)

        trend = "상승" if curr_s > curr_l else "하락"
        return TradeSignal(Signal.HOLD, stock_code, price, f"MA 추세 {trend}")
