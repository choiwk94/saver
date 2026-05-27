"""한국투자증권(KIS) OpenAPI 실전/모의 투자 브로커."""
from typing import Optional

import requests

from brokers.base import BaseBroker
from config import config
from data.fetcher import _kis_headers, fetch_current_price_kis
from utils.logger import get_logger

logger = get_logger(__name__)

# 모의/실전 TR ID 매핑
_TR = {
    "virtual": {
        "buy":  "VTTC0802U",
        "sell": "VTTC0801U",
        "balance": "VTTC8434R",
        "positions": "VTTC8434R",
    },
    "live": {
        "buy":  "TTTC0802U",
        "sell": "TTTC0801U",
        "balance": "TTTC8434R",
        "positions": "TTTC8434R",
    },
}


class KISBroker(BaseBroker):
    def __init__(self, cfg=None):
        self.cfg = cfg or config
        self._env = "virtual" if self.cfg.is_virtual else "live"

    def _tr(self, key: str) -> str:
        return _TR[self._env][key]

    def buy(self, stock_code: str, quantity: int, price: Optional[float] = None) -> dict:
        order_type = "00" if price else "01"  # 00=지정가, 01=시장가
        order_price = str(int(price)) if price else "0"

        url = f"{self.cfg.kis_base_url}/uapi/domestic-stock/v1/trading/order-cash"
        body = {
            "CANO": self.cfg.account_no.split("-")[0],
            "ACNT_PRDT_CD": self.cfg.account_no.split("-")[1] if "-" in self.cfg.account_no else "01",
            "PDNO": stock_code,
            "ORD_DVSN": order_type,
            "ORD_QTY": str(quantity),
            "ORD_UNPR": order_price,
            "CTAC_TLNO": "",
            "SLL_TYPE": "000",
            "ALGO_NO": "",
        }
        try:
            resp = requests.post(
                url, headers=_kis_headers(self._tr("buy")), json=body, timeout=10
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("rt_cd") == "0":
                logger.info(f"KIS 매수 주문 성공: {stock_code} {quantity}주")
                return {"ok": True, "order_no": data.get("output", {}).get("ODNO"), "data": data}
            else:
                logger.error(f"KIS 매수 주문 실패: {data.get('msg1')}")
                return {"ok": False, "error": data.get("msg1")}
        except Exception as e:
            logger.error(f"KIS 매수 주문 예외: {e}")
            return {"ok": False, "error": str(e)}

    def sell(self, stock_code: str, quantity: int, price: Optional[float] = None) -> dict:
        order_type = "00" if price else "01"
        order_price = str(int(price)) if price else "0"

        url = f"{self.cfg.kis_base_url}/uapi/domestic-stock/v1/trading/order-cash"
        body = {
            "CANO": self.cfg.account_no.split("-")[0],
            "ACNT_PRDT_CD": self.cfg.account_no.split("-")[1] if "-" in self.cfg.account_no else "01",
            "PDNO": stock_code,
            "ORD_DVSN": order_type,
            "ORD_QTY": str(quantity),
            "ORD_UNPR": order_price,
            "CTAC_TLNO": "",
            "SLL_TYPE": "000",
            "ALGO_NO": "",
        }
        try:
            resp = requests.post(
                url, headers=_kis_headers(self._tr("sell")), json=body, timeout=10
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("rt_cd") == "0":
                logger.info(f"KIS 매도 주문 성공: {stock_code} {quantity}주")
                return {"ok": True, "order_no": data.get("output", {}).get("ODNO"), "data": data}
            else:
                logger.error(f"KIS 매도 주문 실패: {data.get('msg1')}")
                return {"ok": False, "error": data.get("msg1")}
        except Exception as e:
            logger.error(f"KIS 매도 주문 예외: {e}")
            return {"ok": False, "error": str(e)}

    def get_balance(self) -> dict:
        url = f"{self.cfg.kis_base_url}/uapi/domestic-stock/v1/trading/inquire-psbl-order"
        params = {
            "CANO": self.cfg.account_no.split("-")[0],
            "ACNT_PRDT_CD": self.cfg.account_no.split("-")[1] if "-" in self.cfg.account_no else "01",
            "PDNO": "005930",
            "ORD_UNPR": "0",
            "ORD_DVSN": "01",
            "CMA_EVLU_AMT_ICLD_YN": "Y",
            "OVRS_ICLD_YN": "N",
        }
        resp = requests.get(
            url, headers=_kis_headers("VTTC8908R" if self.cfg.is_virtual else "TTTC8908R"),
            params=params, timeout=10
        )
        resp.raise_for_status()
        data = resp.json()
        return {"cash": float(data.get("output", {}).get("ord_psbl_cash", 0))}

    def get_positions(self) -> list:
        url = f"{self.cfg.kis_base_url}/uapi/domestic-stock/v1/trading/inquire-balance"
        params = {
            "CANO": self.cfg.account_no.split("-")[0],
            "ACNT_PRDT_CD": self.cfg.account_no.split("-")[1] if "-" in self.cfg.account_no else "01",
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
        resp = requests.get(
            url, headers=_kis_headers(self._tr("positions")), params=params, timeout=10
        )
        resp.raise_for_status()
        data = resp.json()
        positions = []
        for item in data.get("output1", []):
            qty = int(item.get("hldg_qty", 0))
            if qty > 0:
                positions.append({
                    "stock_code": item.get("pdno"),
                    "quantity": qty,
                    "avg_price": float(item.get("pchs_avg_pric", 0)),
                    "current_price": float(item.get("prpr", 0)),
                    "pnl_pct": float(item.get("evlu_pfls_rt", 0)),
                })
        return positions

    def get_current_price(self, stock_code: str) -> float:
        price = fetch_current_price_kis(stock_code)
        if price is None:
            raise ValueError(f"현재가 조회 실패: {stock_code}")
        return price
