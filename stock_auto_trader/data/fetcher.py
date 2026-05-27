"""주가 데이터 수집 모듈.

국내주식: KIS OpenAPI (장중 실시간 + 일봉)
해외주식 / 백테스트용: yfinance
"""
import time
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Optional

import pandas as pd
import requests
import yfinance as yf

from config import config
from utils.logger import get_logger

logger = get_logger(__name__)

# KIS 접근토큰 캐시
_token_cache: dict = {"token": None, "expires_at": datetime.min}


def _kis_access_token() -> str:
    """KIS OAuth 토큰 발급/재사용."""
    global _token_cache
    if _token_cache["token"] and datetime.now() < _token_cache["expires_at"]:
        return _token_cache["token"]

    url = f"{config.kis_base_url}/oauth2/tokenP"
    payload = {
        "grant_type": "client_credentials",
        "appkey": config.app_key,
        "appsecret": config.app_secret,
    }
    resp = requests.post(url, json=payload, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    _token_cache["token"] = data["access_token"]
    # 만료 10분 전에 재발급
    _token_cache["expires_at"] = datetime.now() + timedelta(hours=23, minutes=50)
    logger.info("KIS 접근토큰 발급 완료")
    return _token_cache["token"]


def _kis_headers(tr_id: str) -> dict:
    return {
        "Content-Type": "application/json",
        "authorization": f"Bearer {_kis_access_token()}",
        "appkey": config.app_key,
        "appsecret": config.app_secret,
        "tr_id": tr_id,
        "custtype": "P",
    }


def fetch_ohlcv_kis(stock_code: str, period: int = 100) -> pd.DataFrame:
    """KIS API로 국내주식 일봉 데이터 조회."""
    end_date = datetime.now().strftime("%Y%m%d")
    start_date = (datetime.now() - timedelta(days=period * 2)).strftime("%Y%m%d")

    url = f"{config.kis_base_url}/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice"
    params = {
        "FID_COND_MRKT_DIV_CODE": "J",
        "FID_INPUT_ISCD": stock_code,
        "FID_INPUT_DATE_1": start_date,
        "FID_INPUT_DATE_2": end_date,
        "FID_PERIOD_DIV_CODE": "D",
        "FID_ORG_ADJ_PRC": "0",
    }

    resp = requests.get(
        url, headers=_kis_headers("FHKST03010100"), params=params, timeout=10
    )
    resp.raise_for_status()
    data = resp.json()

    if data.get("rt_cd") != "0":
        raise RuntimeError(f"KIS API 오류: {data.get('msg1')}")

    rows = data.get("output2", [])
    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    df = df.rename(
        columns={
            "stck_bsop_date": "date",
            "stck_oprc": "open",
            "stck_hgpr": "high",
            "stck_lwpr": "low",
            "stck_clpr": "close",
            "acml_vol": "volume",
        }
    )[["date", "open", "high", "low", "close", "volume"]]

    df["date"] = pd.to_datetime(df["date"])
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col])
    df = df.sort_values("date").reset_index(drop=True)
    return df


def fetch_ohlcv_yfinance(ticker: str, period: int = 200) -> pd.DataFrame:
    """yfinance로 주가 OHLCV 조회 (백테스트 / 해외주식)."""
    # 한국 종목코드 → yfinance 티커 변환 (예: 005930 → 005930.KS)
    if ticker.isdigit() and len(ticker) == 6:
        ticker = f"{ticker}.KS"

    end = datetime.now()
    start = end - timedelta(days=period * 2)
    df = yf.download(ticker, start=start.strftime("%Y-%m-%d"), end=end.strftime("%Y-%m-%d"),
                     progress=False, auto_adjust=True)
    if df.empty:
        logger.warning(f"yfinance: {ticker} 데이터 없음")
        return pd.DataFrame()

    df = df.reset_index()
    # yfinance MultiIndex 컬럼 처리
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [col[0].lower() if col[1] == "" else col[0].lower() for col in df.columns]
    else:
        df.columns = [c.lower() for c in df.columns]

    df = df.rename(columns={"date": "date"})[["date", "open", "high", "low", "close", "volume"]]
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values("date").reset_index(drop=True)


def fetch_current_price_kis(stock_code: str) -> Optional[float]:
    """KIS API 현재가 조회."""
    url = f"{config.kis_base_url}/uapi/domestic-stock/v1/quotations/inquire-price"
    params = {
        "FID_COND_MRKT_DIV_CODE": "J",
        "FID_INPUT_ISCD": stock_code,
    }
    try:
        resp = requests.get(
            url, headers=_kis_headers("FHKST01010100"), params=params, timeout=5
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("rt_cd") == "0":
            return float(data["output"]["stck_prpr"])
    except Exception as e:
        logger.error(f"현재가 조회 실패 ({stock_code}): {e}")
    return None


def fetch_ohlcv(stock_code: str, period: int = 200, use_kis: bool = False) -> pd.DataFrame:
    """통합 OHLCV 조회 (KIS 우선, 실패시 yfinance fallback)."""
    if use_kis and config.app_key:
        try:
            df = fetch_ohlcv_kis(stock_code, period)
            if not df.empty:
                return df
        except Exception as e:
            logger.warning(f"KIS 조회 실패, yfinance fallback: {e}")
    return fetch_ohlcv_yfinance(stock_code, period)
