"""복합 전략: MA + RSI + BB 신호를 가중합산하여 최종 신호 생성."""
from typing import List

import pandas as pd

from strategies.base import BaseStrategy, Signal, TradeSignal
from strategies.ma_strategy import MAStrategy
from strategies.rsi_strategy import RSIStrategy
from strategies.bb_strategy import BBStrategy


class CombinedStrategy(BaseStrategy):
    """
    3개 전략 신호를 가중 투표로 합산한다.
    BUY score >= 2.0 → BUY
    SELL score >= 2.0 → SELL
    그 외 → HOLD
    """

    WEIGHTS = {
        "MA CrossOver": 1.0,
        "RSI": 1.2,
        "Bollinger Bands": 0.8,
    }

    def __init__(self):
        super().__init__("Combined")
        self.sub_strategies: List[BaseStrategy] = [
            MAStrategy(),
            RSIStrategy(),
            BBStrategy(),
        ]

    def generate_signal(self, df: pd.DataFrame, stock_code: str) -> TradeSignal:
        buy_score = 0.0
        sell_score = 0.0
        reasons = []

        for strat in self.sub_strategies:
            sig = strat.generate_signal(df, stock_code)
            w = self.WEIGHTS.get(strat.name, 1.0)
            if sig.signal == Signal.BUY:
                buy_score += w * sig.strength
                reasons.append(f"[BUY] {strat.name}: {sig.reason}")
            elif sig.signal == Signal.SELL:
                sell_score += w * sig.strength
                reasons.append(f"[SELL] {strat.name}: {sig.reason}")
            else:
                reasons.append(f"[HOLD] {strat.name}: {sig.reason}")

        price = float(df["close"].iloc[-1])
        total_weight = sum(self.WEIGHTS.values())

        # RSI 단독(1.2) 이상이면 신호 발생, BB 단독(0.8)은 불가
        threshold = total_weight * 0.38

        if buy_score >= threshold and buy_score > sell_score:
            return TradeSignal(Signal.BUY, stock_code, price,
                               " | ".join(reasons), buy_score / total_weight)

        if sell_score >= threshold and sell_score > buy_score:
            return TradeSignal(Signal.SELL, stock_code, price,
                               " | ".join(reasons), sell_score / total_weight)

        return TradeSignal(Signal.HOLD, stock_code, price,
                           " | ".join(reasons))
