"""브로커 추상 인터페이스."""
from abc import ABC, abstractmethod
from typing import Optional


class BaseBroker(ABC):
    @abstractmethod
    def buy(self, stock_code: str, quantity: int, price: Optional[float] = None) -> dict:
        """매수 주문. price=None이면 시장가."""

    @abstractmethod
    def sell(self, stock_code: str, quantity: int, price: Optional[float] = None) -> dict:
        """매도 주문. price=None이면 시장가."""

    @abstractmethod
    def get_balance(self) -> dict:
        """계좌 잔고 조회."""

    @abstractmethod
    def get_positions(self) -> list:
        """보유 종목 조회."""

    @abstractmethod
    def get_current_price(self, stock_code: str) -> float:
        """현재가 조회."""
