"""백테스팅 엔진."""
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime

import pandas as pd

from strategies.base import BaseStrategy, Signal
from utils.indicators import sma
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class BacktestResult:
    stock_code: str
    strategy_name: str
    initial_capital: float
    final_capital: float
    total_return: float
    total_trades: int
    win_trades: int
    lose_trades: int
    win_rate: float
    max_drawdown: float
    sharpe_ratio: float
    trades: List[dict] = field(default_factory=list)

    def print_summary(self):
        print(f"\n{'='*50}")
        print(f"종목: {self.stock_code}  전략: {self.strategy_name}")
        print(f"{'='*50}")
        print(f"초기 자본:      {self.initial_capital:>15,.0f}원")
        print(f"최종 자본:      {self.final_capital:>15,.0f}원")
        print(f"총 수익률:      {self.total_return:>+15.2%}")
        print(f"총 거래:        {self.total_trades:>15}회")
        print(f"승/패:          {self.win_trades}/{self.lose_trades}")
        print(f"승률:           {self.win_rate:>15.1%}")
        print(f"최대 낙폭(MDD): {self.max_drawdown:>15.2%}")
        print(f"샤프 비율:      {self.sharpe_ratio:>15.2f}")
        print(f"{'='*50}\n")


class Backtester:
    def __init__(
        self,
        strategy: BaseStrategy,
        initial_capital: float = 10_000_000,
        stop_loss_pct: float = 0.05,
        take_profit_pct: float = 0.15,
        max_position_pct: float = 1.0,  # 백테스트에선 전액 투자
        commission: float = 0.00015,    # 매매수수료 0.015%
        tax: float = 0.0018,            # 매도세 0.18%
    ):
        self.strategy = strategy
        self.initial_capital = initial_capital
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct
        self.max_position_pct = max_position_pct
        self.commission = commission
        self.tax = tax

    def run(self, df: pd.DataFrame, stock_code: str) -> BacktestResult:
        df = df.copy().reset_index(drop=True)
        cash = self.initial_capital
        qty = 0
        avg_price = 0.0
        trades = []
        equity_curve = []

        min_period = 30  # 지표 계산을 위한 최소 데이터
        for i in range(min_period, len(df)):
            window = df.iloc[: i + 1]
            close = float(df["close"].iloc[i])
            date = str(df["date"].iloc[i])

            # 손절/익절 우선 체크
            if qty > 0 and avg_price > 0:
                pnl_pct = (close - avg_price) / avg_price
                if pnl_pct <= -self.stop_loss_pct or pnl_pct >= self.take_profit_pct:
                    reason = "손절" if pnl_pct <= -self.stop_loss_pct else "익절"
                    proceeds = qty * close * (1 - self.commission - self.tax)
                    pnl = proceeds - qty * avg_price
                    cash += proceeds
                    trades.append({
                        "date": date, "type": "SELL", "price": close,
                        "qty": qty, "pnl": pnl, "reason": reason,
                    })
                    qty = 0
                    avg_price = 0.0
                    equity_curve.append(cash)
                    continue

            sig = self.strategy.generate_signal(window, stock_code)

            if sig.signal == Signal.BUY and qty == 0:
                invest = cash * self.max_position_pct
                buy_qty = int(invest / (close * (1 + self.commission)))
                if buy_qty > 0:
                    cost = buy_qty * close * (1 + self.commission)
                    cash -= cost
                    qty = buy_qty
                    avg_price = close
                    trades.append({
                        "date": date, "type": "BUY", "price": close,
                        "qty": qty, "pnl": 0, "reason": sig.reason[:50],
                    })

            elif sig.signal == Signal.SELL and qty > 0:
                proceeds = qty * close * (1 - self.commission - self.tax)
                pnl = proceeds - qty * avg_price * (1 + self.commission)
                cash += proceeds
                trades.append({
                    "date": date, "type": "SELL", "price": close,
                    "qty": qty, "pnl": pnl, "reason": sig.reason[:50],
                })
                qty = 0
                avg_price = 0.0

            equity = cash + qty * close
            equity_curve.append(equity)

        # 미청산 포지션 정리
        final_close = float(df["close"].iloc[-1])
        final_capital = cash + qty * final_close * (1 - self.commission - self.tax)

        # 통계 계산
        sell_trades = [t for t in trades if t["type"] == "SELL"]
        win_trades = [t for t in sell_trades if t["pnl"] > 0]
        lose_trades = [t for t in sell_trades if t["pnl"] <= 0]
        win_rate = len(win_trades) / len(sell_trades) if sell_trades else 0.0

        # MDD (최대 낙폭)
        eq_series = pd.Series(equity_curve)
        rolling_max = eq_series.cummax()
        drawdown = (eq_series - rolling_max) / rolling_max
        max_drawdown = float(drawdown.min())

        # 샤프 비율 (일별 수익률 기준)
        daily_returns = eq_series.pct_change().dropna()
        sharpe = (
            float(daily_returns.mean() / daily_returns.std() * (252 ** 0.5))
            if len(daily_returns) > 1 and daily_returns.std() != 0
            else 0.0
        )

        return BacktestResult(
            stock_code=stock_code,
            strategy_name=self.strategy.name,
            initial_capital=self.initial_capital,
            final_capital=final_capital,
            total_return=(final_capital - self.initial_capital) / self.initial_capital,
            total_trades=len(sell_trades),
            win_trades=len(win_trades),
            lose_trades=len(lose_trades),
            win_rate=win_rate,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe,
            trades=trades,
        )
