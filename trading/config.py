"""
한국투자증권 KIS Open API 설정 관리
환경변수 또는 config.yaml로 설정값을 관리합니다.
"""
import os
from dataclasses import dataclass, field
from typing import List


@dataclass
class KISConfig:
    # API 기본 설정
    app_key: str = ""
    app_secret: str = ""
    account_no: str = ""        # 예: "12345678-01"
    paper_trading: bool = True   # True = 모의투자, False = 실전투자

    # 거래 설정
    target_stocks: List[str] = field(default_factory=list)  # 종목코드 리스트 ["005930", "000660"]
    max_buy_amount: int = 500_000        # 1회 최대 매수 금액 (원)
    max_position_ratio: float = 0.2      # 종목당 최대 포트폴리오 비중
    stop_loss_pct: float = -0.05         # 손절 기준 (-5%)
    take_profit_pct: float = 0.10        # 익절 기준 (+10%)

    # 스케줄 설정
    check_interval_sec: int = 60         # 매매 신호 체크 주기 (초)
    market_open: str = "09:00"
    market_close: str = "15:30"

    @classmethod
    def from_env(cls) -> "KISConfig":
        return cls(
            app_key=os.environ.get("KIS_APP_KEY", ""),
            app_secret=os.environ.get("KIS_APP_SECRET", ""),
            account_no=os.environ.get("KIS_ACCOUNT_NO", ""),
            paper_trading=os.environ.get("KIS_PAPER_TRADING", "true").lower() == "true",
            target_stocks=os.environ.get("KIS_STOCKS", "005930,000660").split(","),
            max_buy_amount=int(os.environ.get("KIS_MAX_BUY_AMOUNT", "500000")),
            max_position_ratio=float(os.environ.get("KIS_MAX_POSITION_RATIO", "0.2")),
            stop_loss_pct=float(os.environ.get("KIS_STOP_LOSS_PCT", "-0.05")),
            take_profit_pct=float(os.environ.get("KIS_TAKE_PROFIT_PCT", "0.10")),
            check_interval_sec=int(os.environ.get("KIS_CHECK_INTERVAL", "60")),
        )
