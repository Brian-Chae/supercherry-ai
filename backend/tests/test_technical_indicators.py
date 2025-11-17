"""기술 지표 계산 모듈 테스트"""
import pytest
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
from app.services.technical_indicators import TechnicalIndicators
from app.services.candle_service import CandleService
from app.schemas.market import CandleCreate
from app.constants import Timeframe


@pytest.fixture(scope="function")
def test_candles(db_session: Session):
    """테스트용 캔들 데이터 생성"""
    from app.models.candle import Candle
    from app.models.symbol import Symbol
    from app.constants import SymbolType
    
    service = CandleService(db_session)
    
    # Symbol 생성 (없으면)
    symbol = db_session.query(Symbol).filter(Symbol.symbol == "TEST_TI").first()
    if not symbol:
        symbol = Symbol(
            symbol="TEST_TI",
            name="Test Symbol TI",
            symbol_type=SymbolType.ETF,
            market="KRX",
            exchange="KRX",
            is_active=True
        )
        db_session.add(symbol)
        db_session.commit()
    
    # 기존 테스트 데이터 정리
    db_session.query(Candle).filter(
        Candle.symbol_id == "TEST_TI"
    ).delete()
    db_session.commit()
    
    # 테스트 데이터 생성 (50개)
    base_time = datetime.now(timezone.utc) - timedelta(hours=5)
    candles = []
    
    for i in range(50):
        # 가격이 점진적으로 변동하는 데이터
        base_price = 100.0
        price_change = i * 0.5  # 상승 추세
        volatility = (i % 10) * 0.2  # 변동성
        
        candle_data = CandleCreate(
            symbol_id="TEST_TI",
            timeframe=Timeframe.FIVE_MIN,
            timestamp=base_time + timedelta(minutes=i * 5),
            open=base_price + price_change - volatility,
            high=base_price + price_change + volatility + 1.0,
            low=base_price + price_change - volatility - 1.0,
            close=base_price + price_change + volatility,
            volume=1000.0 + i * 10
        )
        service.create_candle(candle_data)
        candles.append(candle_data)
    
    return "TEST_TI"


def test_calculate_rsi(db_session: Session, test_candles):
    """RSI 계산 테스트"""
    ti = TechnicalIndicators(db_session)
    
    rsi = ti.calculate_rsi(test_candles, Timeframe.FIVE_MIN, period=14, limit=50)
    
    assert rsi is not None
    assert 0 <= rsi <= 100
    print(f"✅ RSI 계산 성공: {rsi:.2f}")


def test_calculate_ema(db_session: Session, test_candles):
    """EMA 계산 테스트"""
    ti = TechnicalIndicators(db_session)
    
    ema = ti.calculate_ema(test_candles, Timeframe.FIVE_MIN, period=20, limit=50)
    
    assert ema is not None
    assert ema > 0
    print(f"✅ EMA 계산 성공: {ema:.2f}")


def test_calculate_atr(db_session: Session, test_candles):
    """ATR 계산 테스트"""
    ti = TechnicalIndicators(db_session)
    
    atr = ti.calculate_atr(test_candles, Timeframe.FIVE_MIN, period=14, limit=50)
    
    assert atr is not None
    assert atr > 0
    print(f"✅ ATR 계산 성공: {atr:.2f}")


def test_calculate_all_indicators(db_session: Session, test_candles):
    """모든 지표 한 번에 계산 테스트"""
    ti = TechnicalIndicators(db_session)
    
    indicators = ti.calculate_all_indicators(
        test_candles,
        Timeframe.FIVE_MIN,
        rsi_period=14,
        ema_period=20,
        atr_period=14,
        limit=50
    )
    
    assert "rsi" in indicators
    assert "ema" in indicators
    assert "atr" in indicators
    assert "current_price" in indicators
    
    assert indicators["current_price"] is not None
    assert indicators["current_price"] > 0
    
    if indicators["rsi"] is not None:
        assert 0 <= indicators["rsi"] <= 100
    
    if indicators["ema"] is not None:
        assert indicators["ema"] > 0
    
    if indicators["atr"] is not None:
        assert indicators["atr"] > 0
    
    print(f"✅ 모든 지표 계산 성공:")
    print(f"   - Current Price: {indicators['current_price']:.2f}")
    rsi_str = f"{indicators['rsi']:.2f}" if indicators['rsi'] else "N/A"
    ema_str = f"{indicators['ema']:.2f}" if indicators['ema'] else "N/A"
    atr_str = f"{indicators['atr']:.2f}" if indicators['atr'] else "N/A"
    print(f"   - RSI: {rsi_str}")
    print(f"   - EMA: {ema_str}")
    print(f"   - ATR: {atr_str}")


def test_insufficient_data(db_session: Session):
    """데이터 부족 시 None 반환 테스트"""
    ti = TechnicalIndicators(db_session)
    
    # 데이터가 없는 Symbol에 대해 테스트
    rsi = ti.calculate_rsi("NONEXISTENT", Timeframe.FIVE_MIN, period=14, limit=10)
    assert rsi is None
    
    ema = ti.calculate_ema("NONEXISTENT", Timeframe.FIVE_MIN, period=20, limit=10)
    assert ema is None
    
    atr = ti.calculate_atr("NONEXISTENT", Timeframe.FIVE_MIN, period=14, limit=10)
    assert atr is None
    
    print("✅ 데이터 부족 시 None 반환 확인")

