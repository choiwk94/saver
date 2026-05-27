# 주식 자동매매 시스템

한국투자증권(KIS) OpenAPI 기반 자동매매 봇. 국내 주식 자동 매수/매도를 지원하며, 페이퍼 트레이딩 모드로 실제 주문 없이 시뮬레이션도 가능합니다.

---

## 빠른 시작

### 1. 의존성 설치
```bash
pip install -r requirements.txt
```

### 2. 환경 설정
```bash
cp .env.example .env
# .env 파일을 편집하여 KIS API 키 및 계좌 정보 입력
```

### 3. 실행 모드

| 명령 | 설명 |
|------|------|
| `python main.py` | 스케줄 자동매매 시작 (평일 9:05~15:25) |
| `python main.py --once` | 1회 매매 사이클 실행 |
| `python main.py --status` | 포트폴리오 현황 출력 |
| `python main.py --backtest` | 전략 백테스트 실행 |

---

## 시스템 구조

```
stock_auto_trader/
├── main.py                  # 진입점 (스케줄러 / 백테스트 / 현황)
├── config.py                # .env 기반 설정
├── requirements.txt
├── .env.example             # 환경변수 예시
│
├── data/
│   └── fetcher.py           # KIS API / yfinance 주가 데이터 수집
│
├── strategies/
│   ├── base.py              # Signal, TradeSignal 기본 클래스
│   ├── ma_strategy.py       # 이동평균 골든/데드크로스
│   ├── rsi_strategy.py      # RSI 과매도/과매수
│   ├── bb_strategy.py       # 볼린저밴드 이탈 전략
│   └── combined.py          # 3전략 가중 복합 신호
│
├── core/
│   ├── portfolio.py         # 포트폴리오 상태 관리 (JSON 영속화)
│   ├── risk_manager.py      # 손절/익절/포지션 사이징
│   ├── auto_trader.py       # 매매 사이클 엔진
│   └── backtest.py          # 백테스팅 엔진 (MDD, Sharpe, 승률)
│
├── brokers/
│   ├── base.py              # 브로커 추상 인터페이스
│   ├── paper_broker.py      # 페이퍼 트레이딩 (시뮬레이션)
│   └── kis_broker.py        # 한국투자증권 OpenAPI
│
├── utils/
│   ├── indicators.py        # SMA, EMA, RSI, BB, MACD, ATR
│   └── logger.py            # 파일 + 콘솔 로깅
│
└── logs/                    # 자동 생성
    └── trader_YYYYMMDD.log
```

---

## 매매 전략

### MA 전략 (이동평균 크로스오버)
- 단기 MA(5일)가 장기 MA(20일)를 **상향돌파** → 매수 (골든크로스)
- 단기 MA가 장기 MA를 **하향돌파** → 매도 (데드크로스)

### RSI 전략 (역추세)
- RSI < 30 (과매도) → 반등 시 매수
- RSI > 70 (과매수) → 하락 시 매도

### 볼린저밴드 전략
- 종가가 하단밴드 이탈 후 **복귀** → 매수
- 종가가 상단밴드 이탈 후 **복귀** → 매도

### 복합 전략 (Combined) - 기본값
- MA(가중치 1.0) + RSI(1.2) + BB(0.8) 신호 합산
- 총 가중치의 50% 이상 동의해야 매매

---

## 리스크 관리

| 설정 | 기본값 | 설명 |
|------|--------|------|
| `STOP_LOSS_PCT` | 5% | 매수가 대비 손실 시 자동 매도 |
| `TAKE_PROFIT_PCT` | 15% | 매수가 대비 수익 시 자동 매도 |
| `MAX_POSITION_SIZE` | 10% | 종목당 최대 투자 비중 |
| `MAX_PORTFOLIO_STOCKS` | 10 | 최대 동시 보유 종목 수 |

---

## KIS API 설정

1. [한국투자증권 개발자센터](https://apiportal.koreainvestment.com) 가입
2. 앱 생성 후 `App Key` / `App Secret` 발급
3. 모의투자: `KIS_IS_VIRTUAL=true` / 실전: `false`

> **주의**: `TRADE_MODE=live` 설정 시 실제 주문이 발생합니다.
> 반드시 `paper` 모드 또는 모의투자로 충분히 테스트 후 실전 전환하세요.
