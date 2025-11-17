"""시장 구조 분석 모듈 테스트"""
import pytest
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
from app.services.market_structure import MarketStructure
from app.services.candle_service import CandleService
from app.schemas.market import CandleCreate
from app.constants import Timeframe


@pytest.fixture(scope="function")
def test_candles_with_swings(db_session: Session):
    """스윙 포인트가 있는 테스트용 캔들 데이터 생성"""
    from app.models.candle import Candle
    from app.models.symbol import Symbol
    from app.constants import SymbolType
    
    service = CandleService(db_session)
    
    # Symbol 생성 (없으면)
    symbol = db_session.query(Symbol).filter(Symbol.symbol == "TEST_MS").first()
    if not symbol:
        symbol = Symbol(
            symbol="TEST_MS",
            name="Test Symbol MS",
            symbol_type=SymbolType.ETF,
            market="KRX",
            exchange="KRX",
            is_active=True
        )
        db_session.add(symbol)
        db_session.commit()
    
    # 기존 테스트 데이터 정리
    db_session.query(Candle).filter(
        Candle.symbol_id == "TEST_MS"
    ).delete()
    db_session.commit()
    
    # 상승 추세 패턴 생성 (HH/HL)
    base_time = datetime.now(timezone.utc) - timedelta(hours=10)
    base_price = 100.0
    
    for i in range(100):
        # 상승 추세: 고점과 저점이 점진적으로 상승
        trend_factor = i * 0.3
        swing_factor = (i % 10) * 0.5  # 스윙 패턴
        
        # 고점과 저점 생성
        high = base_price + trend_factor + swing_factor + 1.0
        low = base_price + trend_factor - swing_factor - 1.0
        close = base_price + trend_factor + (swing_factor * 0.3)
        open_price = base_price + trend_factor - (swing_factor * 0.2)
        
        candle_data = CandleCreate(
            symbol_id="TEST_MS",
            timeframe=Timeframe.FIVE_MIN,
            timestamp=base_time + timedelta(minutes=i * 5),
            open=open_price,
            high=high,
            low=low,
            close=close,
            volume=1000.0 + i * 10
        )
        service.create_candle(candle_data)
    
    return "TEST_MS"


def test_identify_trend(db_session: Session, test_candles_with_swings):
    """트렌드 식별 테스트"""
    ms = MarketStructure(db_session)
    
    trend_data = ms.identify_trend(test_candles_with_swings, Timeframe.FIVE_MIN, limit=100)
    
    assert "trend" in trend_data
    assert trend_data["trend"] in ["UPTREND", "DOWNTREND", "SIDEWAYS"]
    assert "swing_points" in trend_data
    assert "higher_highs" in trend_data
    assert "higher_lows" in trend_data
    assert "lower_highs" in trend_data
    assert "lower_lows" in trend_data
    
    print(f"✅ 트렌드 식별 성공:")
    print(f"   - 트렌드: {trend_data['trend']}")
    print(f"   - Higher Highs: {trend_data['higher_highs']}")
    print(f"   - Higher Lows: {trend_data['higher_lows']}")
    print(f"   - Lower Highs: {trend_data['lower_highs']}")
    print(f"   - Lower Lows: {trend_data['lower_lows']}")
    print(f"   - 스윙 포인트: {len(trend_data['swing_points'])}개")


def test_find_support_resistance(db_session: Session, test_candles_with_swings):
    """지지/저항선 찾기 테스트"""
    ms = MarketStructure(db_session)
    
    sr = ms.find_support_resistance(test_candles_with_swings, Timeframe.FIVE_MIN, limit=100)
    
    assert "support" in sr
    assert "resistance" in sr
    assert isinstance(sr["support"], list)
    assert isinstance(sr["resistance"], list)
    
    print(f"✅ 지지/저항선 찾기 성공:")
    print(f"   - 지지선: {len(sr['support'])}개")
    if sr["support"]:
        print(f"     {sr['support'][:3]}")
    print(f"   - 저항선: {len(sr['resistance'])}개")
    if sr["resistance"]:
        print(f"     {sr['resistance'][:3]}")


def test_identify_order_blocks(db_session: Session, test_candles_with_swings):
    """Order Block 식별 테스트"""
    ms = MarketStructure(db_session)
    
    ob = ms.identify_order_blocks(test_candles_with_swings, Timeframe.FIVE_MIN, limit=100)
    
    assert isinstance(ob, list)
    
    for block in ob:
        assert "timestamp" in block
        assert "type" in block
        assert block["type"] in ["BULLISH", "BEARISH"]
        assert "high" in block
        assert "low" in block
        assert "close" in block
        assert "volume" in block
    
    print(f"✅ Order Block 식별 성공: {len(ob)}개")
    for block in ob[:3]:
        print(f"   - {block['type']} OB at {block['timestamp']}")


def test_identify_fvg_zones(db_session: Session, test_candles_with_swings):
    """FVG 구간 식별 테스트"""
    ms = MarketStructure(db_session)
    
    fvg = ms.identify_fvg_zones(test_candles_with_swings, Timeframe.FIVE_MIN, limit=100)
    
    assert isinstance(fvg, list)
    
    for zone in fvg:
        assert "timestamp" in zone
        assert "type" in zone
        assert zone["type"] in ["BULLISH", "BEARISH"]
        assert "high" in zone
        assert "low" in zone
        assert "filled" in zone
        assert isinstance(zone["filled"], bool)
    
    print(f"✅ FVG 구간 식별 성공: {len(fvg)}개")
    for zone in fvg[:3]:
        print(f"   - {zone['type']} FVG: {zone['low']:.2f} - {zone['high']:.2f} (filled: {zone['filled']})")


def test_insufficient_data(db_session: Session):
    """데이터 부족 시 빈 결과 반환 테스트"""
    ms = MarketStructure(db_session)
    
    trend = ms.identify_trend("NONEXISTENT", Timeframe.FIVE_MIN, limit=10)
    assert trend["trend"] == "SIDEWAYS"
    assert len(trend["swing_points"]) == 0
    
    sr = ms.find_support_resistance("NONEXISTENT", Timeframe.FIVE_MIN, limit=10)
    assert len(sr["support"]) == 0
    assert len(sr["resistance"]) == 0
    
    ob = ms.identify_order_blocks("NONEXISTENT", Timeframe.FIVE_MIN, limit=10)
    assert len(ob) == 0
    
    fvg = ms.identify_fvg_zones("NONEXISTENT", Timeframe.FIVE_MIN, limit=10)
    assert len(fvg) == 0
    
    print("✅ 데이터 부족 시 빈 결과 반환 확인")

