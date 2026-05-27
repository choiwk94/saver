"""자동매매 메인 엔진."""
from datetime import datetime
from typing import Dict, List

import pandas as pd

from brokers.base import BaseBroker
from brokers.paper_broker import PaperBroker
from brokers.kis_broker import KISBroker
from config import config
from core.portfolio import Portfolio
from core.risk_manager import RiskManager
from data.fetcher import fetch_ohlcv
from strategies.base import Signal
from strategies.ma_strategy import MAStrategy
from strategies.rsi_strategy import RSIStrategy
from strategies.bb_strategy import BBStrategy
from strategies.combined import CombinedStrategy
from utils.logger import get_logger

logger = get_logger(__name__)

STRATEGY_MAP = {
    "ma": MAStrategy,
    "rsi": RSIStrategy,
    "bb": BBStrategy,
    "combined": CombinedStrategy,
}


def _build_strategy(name: str):
    cls = STRATEGY_MAP.get(name.lower(), CombinedStrategy)
    return cls()


def _build_broker(portfolio: Portfolio, cfg=None) -> BaseBroker:
    cfg = cfg or config
    if cfg.is_live and cfg.app_key:
        logger.info("실전 매매 모드: KIS 브로커 사용")
        return KISBroker(cfg)
    if cfg.trade_mode == "paper":
        logger.info("페이퍼 트레이딩 모드")
        return PaperBroker(portfolio)
    # 모의투자 모드
    logger.info("모의투자 모드: KIS 모의 브로커 사용")
    return KISBroker(cfg)


class AutoTrader:
    def __init__(self, cfg=None):
        self.cfg = cfg or config
        self.portfolio = Portfolio(self.cfg.initial_capital)
        self.broker = _build_broker(self.portfolio, self.cfg)
        self.risk_manager = RiskManager(self.portfolio, self.cfg)
        self.strategy = _build_strategy(self.cfg.strategy)
        self.watch_stocks: List[str] = self.cfg.watch_stocks
        logger.info(
            f"AutoTrader 초기화 완료 | 전략: {self.strategy.name} "
            f"| 관심종목: {', '.join(self.watch_stocks)} "
            f"| 모드: {self.cfg.trade_mode}"
        )

    def _fetch_data(self, stock_code: str) -> pd.DataFrame:
        use_kis = bool(self.cfg.app_key) and self.cfg.trade_mode != "paper"
        return fetch_ohlcv(stock_code, period=200, use_kis=use_kis)

    def _get_current_prices(self) -> Dict[str, float]:
        prices = {}
        for code in list(self.portfolio.positions.keys()) + self.watch_stocks:
            try:
                prices[code] = self.broker.get_current_price(code)
            except Exception as e:
                logger.warning(f"현재가 조회 실패 ({code}): {e}")
        return prices

    # ── 핵심 매매 사이클 ───────────────────────────────────────────────────────

    def run_cycle(self):
        """1회 매매 사이클 실행 (스케줄러에 의해 주기적으로 호출)."""
        now = datetime.now()
        logger.info(f"매매 사이클 시작: {now.strftime('%Y-%m-%d %H:%M:%S')}")

        current_prices = self._get_current_prices()

        # 1. 손절/익절 우선 체크
        risk_actions = self.risk_manager.check_risk_all(current_prices)
        for action in risk_actions:
            code = action["stock_code"]
            pos = self.portfolio.positions.get(code)
            if pos:
                self.broker.sell(code, pos.quantity, action["price"])
                logger.info(f"{action['reason']} 매도: {code}")

        # 2. 전략 신호 처리
        for stock_code in self.watch_stocks:
            try:
                df = self._fetch_data(stock_code)
                if df.empty or len(df) < 30:
                    logger.warning(f"데이터 부족: {stock_code}")
                    continue

                signal = self.strategy.generate_signal(df, stock_code)
                cp = current_prices.get(stock_code, signal.price)

                logger.info(
                    f"[{stock_code}] {signal.signal.value} "
                    f"@ {cp:,.0f}원 | {signal.reason[:80]}"
                )

                if signal.signal == Signal.BUY:
                    if not self.risk_manager.can_open_new_position() and stock_code not in self.portfolio.positions:
                        logger.info(f"신규 편입 불가: {stock_code}")
                        continue
                    qty = self.risk_manager.calc_buy_quantity(stock_code, cp)
                    if qty > 0:
                        self.broker.buy(stock_code, qty, cp)

                elif signal.signal == Signal.SELL:
                    if stock_code in self.portfolio.positions:
                        pos = self.portfolio.positions[stock_code]
                        self.broker.sell(stock_code, pos.quantity, cp)

            except Exception as e:
                logger.error(f"종목 처리 오류 ({stock_code}): {e}", exc_info=True)

        # 3. 포트폴리오 현황 출력
        summary = self.portfolio.summary(current_prices)
        logger.info(
            f"포트폴리오 | 총자산: {summary['total_value']:,.0f}원 "
            f"| 현금: {summary['cash']:,.0f}원 "
            f"| 수익률: {summary['total_return']:+.2%}"
        )

    def print_status(self):
        """현재 포트폴리오 상태 출력."""
        current_prices = self._get_current_prices()
        summary = self.portfolio.summary(current_prices)

        print(f"\n{'='*60}")
        print(f"  포트폴리오 현황  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print(f"{'='*60}")
        print(f"  총 자산:  {summary['total_value']:>15,.0f}원")
        print(f"  현금:     {summary['cash']:>15,.0f}원")
        print(f"  수익률:   {summary['total_return']:>+14.2%}")
        print(f"{'─'*60}")
        if summary["positions"]:
            print(f"  {'종목':^8} {'수량':^6} {'매수가':^10} {'현재가':^10} {'손익':^12} {'수익률':^8}")
            print(f"  {'─'*55}")
            for p in summary["positions"]:
                print(
                    f"  {p['code']:^8} {p['qty']:^6} {p['avg_price']:^10,.0f} "
                    f"{p['current_price']:^10,.0f} {p['pnl']:^+12,.0f} {p['pnl_pct']:^+7.1%}"
                )
        else:
            print("  보유 종목 없음")
        print(f"{'='*60}\n")
