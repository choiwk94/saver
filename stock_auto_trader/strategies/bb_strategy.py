"""볼린저밴드 전략."""
import pandas as pd

from config import config
from strategies.base import BaseStrategy, Signal, TradeSignal
from utils.indicators import bollinger_bands


class BBStrategy(BaseStrategy):
    """하단 밴드 이탈 후 복귀 → 매수, 상단 밴드 이탈 후 복귀 → 매도."""

    def __init__(self, period: int = None, std_dev: float = None):
        super().__init__("Bollinger Bands")
        self.period = period or config.bb_period
        self.std_dev = std_dev or config.bb_std

    def generate_signal(self, df: pd.DataFrame, stock_code: str) -> TradeSignal:
        if len(df) < self.period + 2:
            return TradeSignal(Signal.HOLD, stock_code, self._last_close(df), "데이터 부족")

        close = df["close"]
        upper, middle, lower = bollinger_bands(close, self.period, self.std_dev)

        prev_close = float(close.iloc[-2])
        curr_close = float(close.iloc[-1])
        prev_lower = float(lower.iloc[-2])
        curr_lower = float(lower.iloc[-1])
        prev_upper = float(upper.iloc[-2])
        curr_upper = float(upper.iloc[-1])
        curr_mid = float(middle.iloc[-1])
        price = curr_close

        # 하단 밴드 돌파 후 복귀 → 매수
        if prev_close < prev_lower and curr_close >= curr_lower:
            bw = (curr_upper - curr_lower) / curr_mid
            return TradeSignal(Signal.BUY, stock_code, price,
                               f"BB 하단 반등 (밴드폭:{bw:.2%})", 1.0)

        # 상단 밴드 돌파 후 복귀 → 매도
        if prev_close > prev_upper and curr_close <= curr_upper:
            bw = (curr_upper - curr_lower) / curr_mid
            return TradeSignal(Signal.SELL, stock_code, price,
                               f"BB 상단 반락 (밴드폭:{bw:.2%})", 1.0)

        # 현재 포지션 표시
        if curr_close < curr_lower:
            pos = "하단밴드 이탈"
        elif curr_close > curr_upper:
            pos = "상단밴드 이탈"
        else:
            pct = (curr_close - curr_lower) / (curr_upper - curr_lower) * 100
            pos = f"밴드 내 {pct:.0f}%"

        return TradeSignal(Signal.HOLD, stock_code, price, f"BB {pos}")
