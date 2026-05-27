"""
자동매매 엔진

- 설정된 종목에 대해 매매 신호 생성
- 리스크 관리 (손절/익절, 포지션 한도)
- 장 운영 시간 체크
- 정해진 주기로 반복 실행
"""
import logging
import time
from datetime import datetime
from typing import Dict, List, Optional

from config import KISConfig
from kis_client import KISClient
from strategies import BaseStrategy, Signal, MovingAverageCrossStrategy, RSIStrategy

logger = logging.getLogger(__name__)


class Trader:

    def __init__(self, config: KISConfig, client: KISClient, strategies: Optional[List[BaseStrategy]] = None):
        self.config = config
        self.client = client
        # 기본 전략: MA + RSI 앙상블 (둘 다 같은 신호일 때만 거래)
        self.strategies = strategies or [
            MovingAverageCrossStrategy(short_window=5, long_window=20),
            RSIStrategy(period=14, oversold=30, overbought=70),
        ]
        self._running = False

    # ─── 장 시간 체크 ────────────────────────────────────────────────────────

    def _is_market_open(self) -> bool:
        now = datetime.now()
        # 주말 제외
        if now.weekday() >= 5:
            return False
        open_h, open_m = map(int, self.config.market_open.split(":"))
        close_h, close_m = map(int, self.config.market_close.split(":"))
        current_minutes = now.hour * 60 + now.minute
        open_minutes = open_h * 60 + open_m
        close_minutes = close_h * 60 + close_m
        return open_minutes <= current_minutes <= close_minutes

    # ─── 신호 앙상블 ─────────────────────────────────────────────────────────

    def _combined_signal(self, candles: list) -> Signal:
        """모든 전략이 동일 방향일 때만 매매 신호 발생"""
        signals = [s.generate_signal(candles) for s in self.strategies]
        buy_count = signals.count(Signal.BUY)
        sell_count = signals.count(Signal.SELL)
        total = len(signals)

        # 과반수 이상 일치 시 신호 발생
        if buy_count >= (total + 1) // 2:
            return Signal.BUY
        if sell_count >= (total + 1) // 2:
            return Signal.SELL
        return Signal.HOLD

    # ─── 리스크 관리 ─────────────────────────────────────────────────────────

    def _check_stop_loss_take_profit(self, balance: Dict) -> None:
        """보유 종목의 손절/익절 조건 확인"""
        for pos in balance.get("positions", []):
            rate = pos["profit_loss_rate"] / 100
            code = pos["stock_code"]
            qty = pos["quantity"]

            if rate <= self.config.stop_loss_pct:
                logger.warning("[손절] %s | 수익률 %.2f%% → 시장가 매도", code, rate * 100)
                try:
                    self.client.sell_market_order(code, qty)
                except Exception as e:
                    logger.error("손절 매도 실패: %s", e)

            elif rate >= self.config.take_profit_pct:
                logger.info("[익절] %s | 수익률 %.2f%% → 시장가 매도", code, rate * 100)
                try:
                    self.client.sell_market_order(code, qty)
                except Exception as e:
                    logger.error("익절 매도 실패: %s", e)

    def _calc_buy_quantity(self, price: int, available_cash: int, total_eval: int) -> int:
        """매수 수량 계산 (최대 금액 및 포트폴리오 비중 제한)"""
        if price <= 0:
            return 0
        cash_limit = min(self.config.max_buy_amount, available_cash)
        ratio_limit = int(total_eval * self.config.max_position_ratio)
        budget = min(cash_limit, ratio_limit)
        return max(0, budget // price)

    # ─── 종목 처리 ───────────────────────────────────────────────────────────

    def _process_stock(self, stock_code: str, balance: Dict) -> None:
        try:
            candles = self.client.get_daily_ohlcv(stock_code, period=60)
            if not candles:
                return

            signal = self._combined_signal(candles)
            price_info = self.client.get_current_price(stock_code)
            current_price = price_info["current_price"]

            # 현재 보유 수량 확인
            held_positions = {p["stock_code"]: p for p in balance.get("positions", [])}
            current_pos = held_positions.get(stock_code)

            logger.info(
                "[%s] 현재가: %d원 | 신호: %s | 보유: %s",
                stock_code,
                current_price,
                signal.value,
                f"{current_pos['quantity']}주" if current_pos else "없음",
            )

            if signal == Signal.BUY and not current_pos:
                qty = self._calc_buy_quantity(
                    current_price,
                    balance["available_cash"],
                    balance["total_eval_amount"],
                )
                if qty > 0:
                    logger.info("[매수 실행] %s | %d주 | 시장가", stock_code, qty)
                    self.client.buy_market_order(stock_code, qty)

            elif signal == Signal.SELL and current_pos:
                logger.info("[매도 실행] %s | %d주 | 시장가", stock_code, current_pos["quantity"])
                self.client.sell_market_order(stock_code, current_pos["quantity"])

        except Exception as e:
            logger.error("[%s] 처리 중 오류: %s", stock_code, e)

    # ─── 메인 루프 ───────────────────────────────────────────────────────────

    def run_once(self) -> None:
        """단일 사이클 실행 (테스트 및 스케줄러 연동용)"""
        logger.info("=== 매매 사이클 시작 ===")
        try:
            balance = self.client.get_balance()
            logger.info(
                "계좌 현황 | 평가금액: %s원 | 가용현금: %s원 | 손익: %s원",
                f"{balance['total_eval_amount']:,}",
                f"{balance['available_cash']:,}",
                f"{balance['total_profit_loss']:,}",
            )

            # 손절/익절 우선 처리
            self._check_stop_loss_take_profit(balance)

            # 종목별 신호 체크
            for code in self.config.target_stocks:
                self._process_stock(code.strip(), balance)

        except Exception as e:
            logger.error("사이클 오류: %s", e)

    def start(self) -> None:
        """자동매매 시작 (블로킹)"""
        logger.info(
            "자동매매 시작 | 모의투자: %s | 종목: %s",
            self.config.paper_trading,
            ", ".join(self.config.target_stocks),
        )
        self._running = True
        try:
            while self._running:
                if self._is_market_open():
                    self.run_once()
                else:
                    logger.debug("장 시간 외 — 대기 중")
                time.sleep(self.config.check_interval_sec)
        except KeyboardInterrupt:
            logger.info("사용자 중단")
        finally:
            self._running = False
            logger.info("자동매매 종료")

    def stop(self) -> None:
        self._running = False
