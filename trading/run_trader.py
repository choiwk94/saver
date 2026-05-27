"""
자동매매 실행 진입점

사용법:
    python run_trader.py

환경변수 설정 (.env 파일 또는 shell export):
    KIS_APP_KEY=발급받은_앱키
    KIS_APP_SECRET=발급받은_시크릿
    KIS_ACCOUNT_NO=계좌번호-상품코드  (예: 12345678-01)
    KIS_PAPER_TRADING=true            (모의투자: true, 실전: false)
    KIS_STOCKS=005930,000660          (삼성전자, SK하이닉스)
    KIS_MAX_BUY_AMOUNT=500000         (1회 최대 매수금액)
    KIS_STOP_LOSS_PCT=-0.05           (손절 -5%)
    KIS_TAKE_PROFIT_PCT=0.10          (익절 +10%)
    KIS_CHECK_INTERVAL=60             (체크 주기 초)
"""
import logging
import sys

# .env 파일 지원 (선택적)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from config import KISConfig
from kis_client import KISClient
from trader import Trader

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("trading.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


def main():
    config = KISConfig.from_env()

    if not config.app_key or not config.app_secret:
        logger.error("KIS_APP_KEY와 KIS_APP_SECRET 환경변수를 설정하세요.")
        sys.exit(1)

    if not config.account_no:
        logger.error("KIS_ACCOUNT_NO 환경변수를 설정하세요. (예: 12345678-01)")
        sys.exit(1)

    client = KISClient(
        app_key=config.app_key,
        app_secret=config.app_secret,
        account_no=config.account_no,
        paper_trading=config.paper_trading,
    )

    trader = Trader(config=config, client=client)
    trader.start()


if __name__ == "__main__":
    main()
