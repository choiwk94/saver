"""
한국투자증권 KIS Open API 클라이언트
REST API 인증 및 주요 기능 (시세조회, 주문, 잔고조회) 구현
"""
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, Optional

import requests

logger = logging.getLogger(__name__)

REAL_BASE_URL = "https://openapi.koreainvestment.com:9443"
PAPER_BASE_URL = "https://openapifin.koreainvestment.com:443"


class TokenManager:
    """OAuth Access Token 관리 (만료 전 자동 갱신)"""

    def __init__(self, base_url: str, app_key: str, app_secret: str):
        self._base_url = base_url
        self._app_key = app_key
        self._app_secret = app_secret
        self._token: Optional[str] = None
        self._expires_at: Optional[datetime] = None

    def get_token(self) -> str:
        if self._token and self._expires_at and datetime.now() < self._expires_at:
            return self._token
        return self._refresh_token()

    def _refresh_token(self) -> str:
        url = f"{self._base_url}/oauth2/tokenP"
        payload = {
            "grant_type": "client_credentials",
            "appkey": self._app_key,
            "appsecret": self._app_secret,
        }
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        self._token = data["access_token"]
        # 만료 30분 전 갱신 버퍼
        expires_in = int(data.get("expires_in", 86400))
        self._expires_at = datetime.now() + timedelta(seconds=expires_in - 1800)
        logger.info("KIS 액세스 토큰 발급 완료 (만료: %s)", self._expires_at)
        return self._token


class KISClient:
    """한국투자증권 KIS Open API 클라이언트"""

    def __init__(self, app_key: str, app_secret: str, account_no: str, paper_trading: bool = True):
        self.app_key = app_key
        self.app_secret = app_secret
        self.account_no = account_no          # "12345678-01" 형태
        self.paper_trading = paper_trading

        self.base_url = PAPER_BASE_URL if paper_trading else REAL_BASE_URL
        self.token_mgr = TokenManager(self.base_url, app_key, app_secret)
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json; charset=utf-8"})

    # ─── 공통 헤더 ───────────────────────────────────────────────────────────

    def _headers(self, tr_id: str) -> Dict:
        acct_parts = self.account_no.split("-")
        return {
            "authorization": f"Bearer {self.token_mgr.get_token()}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "tr_id": tr_id,
            "custtype": "P",
        }

    def _acct_prefix(self) -> str:
        return self.account_no.split("-")[0]

    def _acct_suffix(self) -> str:
        parts = self.account_no.split("-")
        return parts[1] if len(parts) > 1 else "01"

    # ─── 시세 조회 ───────────────────────────────────────────────────────────

    def get_current_price(self, stock_code: str) -> Dict:
        """현재가 조회"""
        url = f"{self.base_url}/uapi/domestic-stock/v1/quotations/inquire-price"
        params = {
            "fid_cond_mrkt_div_code": "J",
            "fid_input_iscd": stock_code,
        }
        resp = self.session.get(url, headers=self._headers("FHKST01010100"), params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        output = data.get("output", {})
        return {
            "stock_code": stock_code,
            "current_price": int(output.get("stck_prpr", 0)),
            "open_price": int(output.get("stck_oprc", 0)),
            "high_price": int(output.get("stck_hgpr", 0)),
            "low_price": int(output.get("stck_lwpr", 0)),
            "volume": int(output.get("acml_vol", 0)),
            "change_rate": float(output.get("prdy_ctrt", 0)),
        }

    def get_daily_ohlcv(self, stock_code: str, period: int = 60) -> list:
        """일봉 OHLCV 데이터 조회 (최근 N일)"""
        url = f"{self.base_url}/uapi/domestic-stock/v1/quotations/inquire-daily-price"
        end_date = datetime.now().strftime("%Y%m%d")
        params = {
            "fid_cond_mrkt_div_code": "J",
            "fid_input_iscd": stock_code,
            "fid_input_date_1": "",
            "fid_input_date_2": end_date,
            "fid_period_div_code": "D",
            "fid_org_adj_prc": "0",
        }
        resp = self.session.get(url, headers=self._headers("FHKST01010400"), params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        candles = []
        for item in data.get("output2", [])[:period]:
            candles.append({
                "date": item.get("stck_bsop_date"),
                "open": int(item.get("stck_oprc", 0)),
                "high": int(item.get("stck_hgpr", 0)),
                "low": int(item.get("stck_lwpr", 0)),
                "close": int(item.get("stck_clpr", 0)),
                "volume": int(item.get("acml_vol", 0)),
            })
        return candles  # 최신 날짜가 앞에 있음 → 역순 정렬된 상태

    # ─── 주문 ────────────────────────────────────────────────────────────────

    def _order(self, stock_code: str, order_type: str, quantity: int, price: int, tr_id: str) -> Dict:
        """주문 공통 처리 (매수/매도)"""
        url = f"{self.base_url}/uapi/domestic-stock/v1/trading/order-cash"
        payload = {
            "CANO": self._acct_prefix(),
            "ACNT_PRDT_CD": self._acct_suffix(),
            "PDNO": stock_code,
            "ORD_DVSN": order_type,   # "00"=지정가, "01"=시장가
            "ORD_QTY": str(quantity),
            "ORD_UNPR": str(price),   # 시장가 주문 시 "0"
        }
        resp = self.session.post(url, headers=self._headers(tr_id), json=payload, timeout=10)
        resp.raise_for_status()
        result = resp.json()
        if result.get("rt_cd") != "0":
            raise RuntimeError(f"주문 실패: {result.get('msg1')}")
        logger.info("주문 완료 | 종목: %s | %s | %d주 | %d원",
                    stock_code, "매수" if "BUY" in tr_id else "매도", quantity, price)
        return result

    def buy_market_order(self, stock_code: str, quantity: int) -> Dict:
        """시장가 매수"""
        tr_id = "VTTC0802U" if self.paper_trading else "TTTC0802U"
        return self._order(stock_code, "01", quantity, 0, tr_id)

    def sell_market_order(self, stock_code: str, quantity: int) -> Dict:
        """시장가 매도"""
        tr_id = "VTTC0801U" if self.paper_trading else "TTTC0801U"
        return self._order(stock_code, "01", quantity, 0, tr_id)

    def buy_limit_order(self, stock_code: str, quantity: int, price: int) -> Dict:
        """지정가 매수"""
        tr_id = "VTTC0802U" if self.paper_trading else "TTTC0802U"
        return self._order(stock_code, "00", quantity, price, tr_id)

    def sell_limit_order(self, stock_code: str, quantity: int, price: int) -> Dict:
        """지정가 매도"""
        tr_id = "VTTC0801U" if self.paper_trading else "TTTC0801U"
        return self._order(stock_code, "00", quantity, price, tr_id)

    # ─── 계좌 조회 ───────────────────────────────────────────────────────────

    def get_balance(self) -> Dict:
        """주식 잔고 조회"""
        url = f"{self.base_url}/uapi/domestic-stock/v1/trading/inquire-balance"
        tr_id = "VTTC8434R" if self.paper_trading else "TTTC8434R"
        params = {
            "CANO": self._acct_prefix(),
            "ACNT_PRDT_CD": self._acct_suffix(),
            "AFHR_FLPR_YN": "N",
            "OFL_YN": "N",
            "INQR_DVSN": "02",
            "UNPR_DVSN": "01",
            "FUND_STTL_ICLD_YN": "N",
            "FNCG_AMT_AUTO_RDPT_YN": "N",
            "PRCS_DVSN": "00",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": "",
        }
        resp = self.session.get(url, headers=self._headers(tr_id), params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        positions = []
        for item in data.get("output1", []):
            qty = int(item.get("hldg_qty", 0))
            if qty <= 0:
                continue
            positions.append({
                "stock_code": item.get("pdno"),
                "stock_name": item.get("prdt_name"),
                "quantity": qty,
                "avg_price": int(float(item.get("pchs_avg_pric", 0))),
                "current_price": int(item.get("prpr", 0)),
                "profit_loss": int(item.get("evlu_pfls_amt", 0)),
                "profit_loss_rate": float(item.get("evlu_pfls_rt", 0)),
            })

        summary = data.get("output2", [{}])[0]
        return {
            "positions": positions,
            "total_eval_amount": int(summary.get("tot_evlu_amt", 0)),
            "available_cash": int(summary.get("prvs_rcdv_cblc_amt", 0)),
            "total_profit_loss": int(summary.get("evlu_pfls_smtl_amt", 0)),
        }
