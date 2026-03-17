from datetime import datetime, timedelta

try:
    from pykrx import stock
    PYKRX_AVAILABLE = True
except ImportError:
    PYKRX_AVAILABLE = False
    print("[경고] pykrx 미설치 — 현재가/시총 조회 불가")


def get_price_info(ticker: str) -> dict:
    """종목 코드로 현재가와 시총 반환"""
    if not PYKRX_AVAILABLE:
        return {}
    try:
        today = datetime.now().strftime("%Y%m%d")
        # 장 마감 후 당일 데이터가 없을 수 있으므로 최근 3일 시도
        for delta in range(3):
            date = (datetime.now() - timedelta(days=delta)).strftime("%Y%m%d")
            df = stock.get_market_ohlcv_by_date(date, date, ticker)
            if not df.empty:
                price = int(df["종가"].iloc[-1])
                break
        else:
            price = None

        # 시가총액
        for delta in range(3):
            date = (datetime.now() - timedelta(days=delta)).strftime("%Y%m%d")
            df_cap = stock.get_market_cap_by_date(date, date, ticker)
            if not df_cap.empty:
                cap = int(df_cap["시가총액"].iloc[-1]) // 100_000_000  # 억원 단위
                break
        else:
            cap = None

        return {"price": price, "cap": cap}
    except Exception as e:
        print(f"[가격 조회 오류] {ticker}: {e}")
        return {}
