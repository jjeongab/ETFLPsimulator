# ETF LP 시뮬레이터

ETF 유동성 공급자(LP)의 호가 제출, 재고 관리, 일별 손익을 시뮬레이션하는 Python 기반 프로젝트입니다.

## 주요 기능

- **동적 호가 제출**: 실현변동성에 따라 스프레드를 자동 조절
- **재고 스큐(Inventory Skew)**: 재고가 한쪽으로 쏠릴수록 호가를 반대 방향으로 조정해 리스크 감소
- **일별 PnL 추적**: 실현 손익 및 Mark-to-Market 손익 모두 계산
- **실제 시장 데이터**: yfinance를 통한 ETF 가격 데이터 수신 (KODEX 200, SPY 등)
- **Streamlit 대시보드**: 파라미터 조정 → 시뮬레이션 실행 → 결과 시각화

## 프로젝트 구조

```
ETFLPSimulator/
├── app.py                  # Streamlit 메인 앱
├── requirements.txt
└── simulator/
    ├── market_data.py      # yfinance 데이터 수신 + 장중 경로 생성
    ├── orderbook.py        # 호가 레벨 구조 정의
    ├── lp_strategy.py      # LP 동적 호가 전략 (변동성/재고 조정)
    └── pnl_tracker.py      # 체결 기록 및 손익 계산
```

## 설치 및 실행

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 핵심 전략 로직

### 스프레드 조정
```
half_spread = mid × (base_spread / 2) × (1 + vol_multiplier × realized_vol)
```
변동성이 높을수록 스프레드를 넓혀 리스크를 헤지합니다.

### 재고 스큐
```
skew = mid × base_spread × inventory_skew × (inventory / max_inventory)
```
재고가 양(+)으로 쏠리면 매도 호가를 낮춰 자연스럽게 포지션을 줄입니다.

## 시뮬레이션 결과 예시

| 항목 | 내용 |
|---|---|
| 시뮬레이션 기간 | 1~30일 설정 가능 |
| 데이터 | 실제 ETF 종가 기반 장중 경로 시뮬레이션 |
| 출력 | 일별 PnL, 재고 추이, 스프레드 분포, 체결 내역 |

## 관련 경험

One Satoshi Trading 인턴십에서 웹소켓 기반 실시간 오더북 데이터 처리 경험을 토대로 구현하였으며, ETF LP 실무(호가 제출 및 일별 손익 관리)에 직접 적용 가능한 구조로 설계했습니다.

## 기술 스택

`Python` `Streamlit` `NumPy` `Pandas` `Plotly` `yfinance`
