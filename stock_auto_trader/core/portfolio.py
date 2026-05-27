"""포트폴리오 상태 관리."""
import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, Optional

from utils.logger import get_logger

logger = get_logger(__name__)
STATE_FILE = Path(__file__).parent.parent / "data" / "portfolio_state.json"
STATE_FILE.parent.mkdir(exist_ok=True)


@dataclass
class Position:
    stock_code: str
    quantity: int
    avg_price: float
    entry_date: str = ""

    @property
    def value(self) -> float:
        return self.quantity * self.avg_price

    def current_value(self, current_price: float) -> float:
        return self.quantity * current_price

    def pnl(self, current_price: float) -> float:
        return (current_price - self.avg_price) * self.quantity

    def pnl_pct(self, current_price: float) -> float:
        if self.avg_price == 0:
            return 0.0
        return (current_price - self.avg_price) / self.avg_price


class Portfolio:
    def __init__(self, initial_capital: float):
        self.initial_capital = initial_capital
        self.cash: float = initial_capital
        self.positions: Dict[str, Position] = {}
        self.trade_history = []
        self._load()

    # ── 거래 실행 ──────────────────────────────────────────────────────────────

    def buy(self, stock_code: str, quantity: int, price: float, date: str = "") -> bool:
        cost = quantity * price
        if cost > self.cash:
            logger.warning(f"잔고 부족: 필요 {cost:,.0f}원, 보유 {self.cash:,.0f}원")
            return False

        self.cash -= cost
        if stock_code in self.positions:
            pos = self.positions[stock_code]
            total_qty = pos.quantity + quantity
            pos.avg_price = (pos.avg_price * pos.quantity + price * quantity) / total_qty
            pos.quantity = total_qty
        else:
            self.positions[stock_code] = Position(stock_code, quantity, price, date)

        self.trade_history.append({
            "type": "BUY", "stock_code": stock_code,
            "quantity": quantity, "price": price, "date": date,
            "amount": cost,
        })
        self._save()
        logger.info(f"매수 | {stock_code} {quantity}주 @ {price:,.0f}원 (잔고: {self.cash:,.0f}원)")
        return True

    def sell(self, stock_code: str, quantity: int, price: float, date: str = "") -> bool:
        if stock_code not in self.positions:
            logger.warning(f"보유하지 않은 종목: {stock_code}")
            return False

        pos = self.positions[stock_code]
        if pos.quantity < quantity:
            quantity = pos.quantity  # 전량 매도

        proceeds = quantity * price
        pnl = (price - pos.avg_price) * quantity
        self.cash += proceeds

        pos.quantity -= quantity
        if pos.quantity == 0:
            del self.positions[stock_code]

        self.trade_history.append({
            "type": "SELL", "stock_code": stock_code,
            "quantity": quantity, "price": price, "date": date,
            "amount": proceeds, "pnl": pnl,
        })
        self._save()
        logger.info(
            f"매도 | {stock_code} {quantity}주 @ {price:,.0f}원 "
            f"(손익: {pnl:+,.0f}원, 잔고: {self.cash:,.0f}원)"
        )
        return True

    # ── 조회 ───────────────────────────────────────────────────────────────────

    def total_value(self, current_prices: Dict[str, float] = None) -> float:
        stock_value = sum(
            pos.current_value(current_prices.get(code, pos.avg_price))
            for code, pos in self.positions.items()
        ) if current_prices else sum(pos.value for pos in self.positions.values())
        return self.cash + stock_value

    def total_return(self, current_prices: Dict[str, float] = None) -> float:
        return (self.total_value(current_prices) - self.initial_capital) / self.initial_capital

    def position_weight(self, stock_code: str, current_price: float = None) -> float:
        """특정 종목의 포트폴리오 비중."""
        if stock_code not in self.positions:
            return 0.0
        pos = self.positions[stock_code]
        val = pos.current_value(current_price) if current_price else pos.value
        return val / self.total_value()

    def summary(self, current_prices: Dict[str, float] = None) -> dict:
        total = self.total_value(current_prices)
        ret = self.total_return(current_prices)
        positions_info = []
        for code, pos in self.positions.items():
            cp = current_prices.get(code, pos.avg_price) if current_prices else pos.avg_price
            positions_info.append({
                "code": code,
                "qty": pos.quantity,
                "avg_price": pos.avg_price,
                "current_price": cp,
                "pnl": pos.pnl(cp),
                "pnl_pct": pos.pnl_pct(cp),
            })
        return {
            "total_value": total,
            "cash": self.cash,
            "total_return": ret,
            "positions": positions_info,
        }

    # ── 영속성 ─────────────────────────────────────────────────────────────────

    def _save(self):
        state = {
            "initial_capital": self.initial_capital,
            "cash": self.cash,
            "positions": {k: asdict(v) for k, v in self.positions.items()},
            "trade_history": self.trade_history,
        }
        STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2))

    def _load(self):
        if not STATE_FILE.exists():
            return
        try:
            state = json.loads(STATE_FILE.read_text())
            self.cash = state.get("cash", self.initial_capital)
            for code, pos_data in state.get("positions", {}).items():
                self.positions[code] = Position(**pos_data)
            self.trade_history = state.get("trade_history", [])
            logger.info(f"포트폴리오 상태 불러옴: 잔고 {self.cash:,.0f}원, {len(self.positions)}종목 보유")
        except Exception as e:
            logger.error(f"포트폴리오 상태 로드 실패: {e}")
