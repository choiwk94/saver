import os
from dataclasses import dataclass, field
from typing import List
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    # KIS API
    app_key: str = field(default_factory=lambda: os.getenv("KIS_APP_KEY", ""))
    app_secret: str = field(default_factory=lambda: os.getenv("KIS_APP_SECRET", ""))
    account_no: str = field(default_factory=lambda: os.getenv("KIS_ACCOUNT_NO", ""))
    is_virtual: bool = field(default_factory=lambda: os.getenv("KIS_IS_VIRTUAL", "true").lower() == "true")

    # 매매 모드
    trade_mode: str = field(default_factory=lambda: os.getenv("TRADE_MODE", "paper"))

    # 자금/리스크 관리
    initial_capital: float = field(default_factory=lambda: float(os.getenv("INITIAL_CAPITAL", "10000000")))
    max_position_size: float = field(default_factory=lambda: float(os.getenv("MAX_POSITION_SIZE", "0.1")))
    max_portfolio_stocks: int = field(default_factory=lambda: int(os.getenv("MAX_PORTFOLIO_STOCKS", "10")))
    stop_loss_pct: float = field(default_factory=lambda: float(os.getenv("STOP_LOSS_PCT", "0.05")))
    take_profit_pct: float = field(default_factory=lambda: float(os.getenv("TAKE_PROFIT_PCT", "0.15")))

    # 전략
    strategy: str = field(default_factory=lambda: os.getenv("STRATEGY", "combined"))
    ma_short: int = field(default_factory=lambda: int(os.getenv("MA_SHORT", "5")))
    ma_long: int = field(default_factory=lambda: int(os.getenv("MA_LONG", "20")))
    rsi_period: int = field(default_factory=lambda: int(os.getenv("RSI_PERIOD", "14")))
    rsi_oversold: float = field(default_factory=lambda: float(os.getenv("RSI_OVERSOLD", "30")))
    rsi_overbought: float = field(default_factory=lambda: float(os.getenv("RSI_OVERBOUGHT", "70")))
    bb_period: int = field(default_factory=lambda: int(os.getenv("BB_PERIOD", "20")))
    bb_std: float = field(default_factory=lambda: float(os.getenv("BB_STD", "2.0")))

    # 관심 종목
    watch_stocks: List[str] = field(
        default_factory=lambda: [
            s.strip() for s in os.getenv("WATCH_STOCKS", "005930,000660,035720").split(",") if s.strip()
        ]
    )

    @property
    def kis_base_url(self) -> str:
        if self.is_virtual:
            return "https://openapivts.koreainvestment.com:29443"
        return "https://openapi.koreainvestment.com:9443"

    @property
    def is_live(self) -> bool:
        return self.trade_mode == "live"


config = Config()
