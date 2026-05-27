#!/usr/bin/env python3
"""주식 자동매매 시스템 진입점.

사용법:
    python main.py              # 자동매매 시작 (스케줄 루프)
    python main.py --status     # 포트폴리오 현황 출력
    python main.py --backtest   # 관심종목 전략 백테스트
    python main.py --once       # 1회 매매 사이클 실행 후 종료
"""
import argparse
import sys
import time
from datetime import datetime

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from config import config
from core.auto_trader import AutoTrader
from core.backtest import Backtester
from data.fetcher import fetch_ohlcv
from strategies.combined import CombinedStrategy
from strategies.ma_strategy import MAStrategy
from strategies.rsi_strategy import RSIStrategy
from strategies.bb_strategy import BBStrategy
from utils.logger import get_logger

logger = get_logger("main")


def run_backtest():
    """모든 관심종목에 대해 전략별 백테스트 실행."""
    strategies = [MAStrategy(), RSIStrategy(), BBStrategy(), CombinedStrategy()]

    for stock_code in config.watch_stocks:
        print(f"\n{'#'*60}")
        print(f"  백테스트: {stock_code}")
        print(f"{'#'*60}")
        df = fetch_ohlcv(stock_code, period=500)
        if df.empty:
            print(f"  데이터 없음: {stock_code}")
            continue

        for strategy in strategies:
            bt = Backtester(strategy, initial_capital=config.initial_capital)
            result = bt.run(df, stock_code)
            result.print_summary()


def run_scheduler(trader: AutoTrader):
    """장 운영 시간(9:00~15:30)에 맞춰 스케줄러로 자동매매."""
    scheduler = BlockingScheduler(timezone="Asia/Seoul")

    # 장 중 10분마다 실행 (평일 9:05 ~ 15:25)
    scheduler.add_job(
        trader.run_cycle,
        CronTrigger(
            day_of_week="mon-fri",
            hour="9-15",
            minute="5,15,25,35,45,55",
            second=0,
        ),
        id="trade_cycle",
        name="매매 사이클",
    )

    # 장 마감 후 15:35 포트폴리오 요약
    scheduler.add_job(
        trader.print_status,
        CronTrigger(day_of_week="mon-fri", hour=15, minute=35),
        id="end_of_day",
        name="일일 마감 리포트",
    )

    logger.info("스케줄러 시작: 평일 09:05~15:25 10분 간격 매매")
    logger.info("종료하려면 Ctrl+C를 누르세요.")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("스케줄러 종료")
        scheduler.shutdown()


def main():
    parser = argparse.ArgumentParser(description="주식 자동매매 시스템")
    parser.add_argument("--status", action="store_true", help="포트폴리오 현황 출력")
    parser.add_argument("--backtest", action="store_true", help="백테스트 실행")
    parser.add_argument("--once", action="store_true", help="1회 사이클 실행")
    args = parser.parse_args()

    logger.info(f"{'='*50}")
    logger.info(f"주식 자동매매 시스템 시작")
    logger.info(f"전략: {config.strategy}  모드: {config.trade_mode}")
    logger.info(f"관심종목: {', '.join(config.watch_stocks)}")
    logger.info(f"초기자본: {config.initial_capital:,.0f}원")
    logger.info(f"{'='*50}")

    if args.backtest:
        run_backtest()
        return

    trader = AutoTrader()

    if args.status:
        trader.print_status()
        return

    if args.once:
        trader.run_cycle()
        trader.print_status()
        return

    # 기본: 스케줄 루프 실행
    run_scheduler(trader)


if __name__ == "__main__":
    main()
