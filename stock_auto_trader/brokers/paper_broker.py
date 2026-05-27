"""페이퍼 트레이딩 브로커 (실제 주문 없음, 시뮬레이션)."""
from typing import Optional
from datetime import datetime

from brokers.base import BaseBroker
from core.portfolio import Portfolio
from data.fetcher import fetch_ohlcv_yfinance
from utils.logger import get_logger

logger = get_logger(__name__)


class PaperBroker(BaseBroker):
    def __init__(self, portfolio: Portfolio):
        self.portfolio = portfolio

    def buy(self, stock_code: str, quantity: int, price: Optional[float] = None) -> dict:
        if price is None:
            price = self.get_current_price(stock_code)
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        success = self.portfolio.buy(stock_code, quantity, price, date)
        return {"ok": success, "stock_code": stock_code, "quantity": quantity, "price": price}

    def sell(self, stock_code: str, quantity: int, price: Optional[float] = None) -> dict:
        if price is None:
            price = self.get_current_price(stock_code)
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        success = self.portfolio.sell(stock_code, quantity, price, date)
        return {"ok": success, "stock_code": stock_code, "quantity": quantity, "price": price}

    def get_balance(self) -> dict:
        return {"cash": self.portfolio.cash}

    def get_positions(self) -> list:
        return [
            {"stock_code": code, "quantity": pos.quantity, "avg_price": pos.avg_price}
            for code, pos in self.portfolio.positions.items()
        ]

    def get_current_price(self, stock_code: str) -> float:
        df = fetch_ohlcv_yfinance(stock_code, period=5)
        if df.empty:
            raise ValueError(f"가격 조회 실패: {stock_code}")
        return float(df["close"].iloc[-1])
