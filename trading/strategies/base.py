"""전략 기본 인터페이스"""
from enum import Enum
from typing import List, Dict


class Signal(Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class BaseStrategy:
    """모든 전략이 상속받는 기본 클래스"""

    name: str = "base"

    def generate_signal(self, candles: List[Dict]) -> Signal:
        """
        candles: 최신→과거 순서의 OHLCV 리스트
        [{date, open, high, low, close, volume}, ...]
        """
        raise NotImplementedError

    @staticmethod
    def _closes(candles: List[Dict]) -> List[float]:
        """candles에서 종가 리스트 추출 (과거→최신 순)"""
        return [c["close"] for c in reversed(candles)]
