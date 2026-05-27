"""리스크 관리: 포지션 사이징, 손절/익절, 포트폴리오 한도."""
from datetime import datetime

from config import config
from core.portfolio import Portfolio, Position
from utils.logger import get_logger

logger = get_logger(__name__)


class RiskManager:
    def __init__(self, portfolio: Portfolio, cfg=None):
        self.portfolio = portfolio
        self.cfg = cfg or config

    def calc_buy_quantity(self, stock_code: str, price: float) -> int:
        """매수 수량 계산 (포지션 크기 = 전체 자산의 max_position_size)."""
        total = self.portfolio.total_value()
        max_amount = total * self.cfg.max_position_size

        # 이미 보유 중이면 기존 비중 고려
        if stock_code in self.portfolio.positions:
            pos = self.portfolio.positions[stock_code]
            current_val = pos.current_value(price)
            remaining = max_amount - current_val
            if remaining <= 0:
                logger.info(f"{stock_code}: 이미 최대 비중 도달 ({current_val/total:.1%})")
                return 0
            max_amount = remaining

        # 가용 현금 한도
        max_amount = min(max_amount, self.portfolio.cash)
        qty = int(max_amount / price)
        return max(qty, 0)

    def check_stop_loss(self, stock_code: str, current_price: float) -> bool:
        """손절 조건 확인."""
        if stock_code not in self.portfolio.positions:
            return False
        pos = self.portfolio.positions[stock_code]
        pnl_pct = pos.pnl_pct(current_price)
        if pnl_pct <= -self.cfg.stop_loss_pct:
            logger.warning(
                f"손절 발동 | {stock_code}: {pnl_pct:.1%} "
                f"(기준: -{self.cfg.stop_loss_pct:.1%})"
            )
            return True
        return False

    def check_take_profit(self, stock_code: str, current_price: float) -> bool:
        """익절 조건 확인."""
        if stock_code not in self.portfolio.positions:
            return False
        pos = self.portfolio.positions[stock_code]
        pnl_pct = pos.pnl_pct(current_price)
        if pnl_pct >= self.cfg.take_profit_pct:
            logger.info(
                f"익절 발동 | {stock_code}: {pnl_pct:.1%} "
                f"(기준: +{self.cfg.take_profit_pct:.1%})"
            )
            return True
        return False

    def can_open_new_position(self) -> bool:
        """신규 종목 편입 가능 여부 확인."""
        if len(self.portfolio.positions) >= self.cfg.max_portfolio_stocks:
            logger.info(f"최대 종목 수 도달: {len(self.portfolio.positions)}/{self.cfg.max_portfolio_stocks}")
            return False
        if self.portfolio.cash < self.portfolio.initial_capital * 0.02:
            logger.info("현금 잔고 부족 (2% 미만)")
            return False
        return True

    def check_risk_all(self, current_prices: dict) -> list[dict]:
        """모든 보유 종목의 손절/익절 체크 결과 반환."""
        actions = []
        for code, pos in list(self.portfolio.positions.items()):
            cp = current_prices.get(code)
            if cp is None:
                continue
            if self.check_stop_loss(code, cp):
                actions.append({"action": "SELL", "stock_code": code, "reason": "손절", "price": cp})
            elif self.check_take_profit(code, cp):
                actions.append({"action": "SELL", "stock_code": code, "reason": "익절", "price": cp})
        return actions
