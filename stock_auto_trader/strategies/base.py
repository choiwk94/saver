"""전략 기본 클래스."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

import pandas as pd


class Signal(Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass
class TradeSignal:
    signal: Signal
    stock_code: str
    price: float
    reason: str
    strength: float = 1.0  # 0~1, 신호 강도


class BaseStrategy(ABC):
    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def generate_signal(self, df: pd.DataFrame, stock_code: str) -> TradeSignal:
        """OHLCV DataFrame을 받아 매매 신호를 반환한다."""

    def _last_close(self, df: pd.DataFrame) -> float:
        return float(df["close"].iloc[-1])
