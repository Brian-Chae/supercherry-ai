"""Market Snapshot Generator 테스트"""
import pytest
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
from app.services.snapshot_generator import SnapshotGenerator
from app.services.candle_service import CandleService
from app.services.symbol_service import SymbolService
from app.schemas.market import CandleCreate
from app.schemas.symbol import SymbolCreate
from app.constants import Timeframe, SymbolType


@pytest.fixture(scope="function")
def test_symbol_and_candles(db_session: Session):
    """테스트용 Symbol 및 캔들 데이터 생성"""
    from app.models.candle import Candle
    from app.models.symbol import Symbol
    
    symbol_service = SymbolService(db_session)
    
    # Symbol 생성
    symbol = db_session.query(Symbol).filter(Symbol.symbol == "TEST_SNAP").first()
    if not symbol:
        symbol_data = SymbolCreate(
            symbol="TEST_SNAP",
            name="Test Symbol Snapshot",
            symbol_type=SymbolType.ETF,
            market="KRX",
            exchange="KRX",
            is_active=True
        )
        symbol = symbol_service.create_symbol(symbol_data)
    
    # 기존 캔들 데이터 정리
    db_session.query(Candle).filter(
        Candle.symbol_id == "TEST_SNAP"
    ).delete()
    db_session.commit()
    
    # 테스트 데이터 생성 (100개)
    service = CandleService(db_session)
    base_time = datetime.now(timezone.utc) - timedelta(hours=10)
    base_price = 100.0
    
    for i in range(100):
        # 상승 추세 패턴
        trend_factor = i * 0.3
        swing_factor = (i % 10) * 0.5
        
        candle_data = CandleCreate(
            symbol_id="TEST_SNAP",
            timeframe=Timeframe.FIVE_MIN,
            timestamp=base_time + timedelta(minutes=i * 5),
            open=base_price + trend_factor - swing_factor * 0.2,
            high=base_price + trend_factor + swing_factor + 1.0,
            low=base_price + trend_factor - swing_factor - 1.0,
            close=base_price + trend_factor + swing_factor * 0.3,
            volume=1000.0 + i * 10
        )
        service.create_candle(candle_data)
    
    return "TEST_SNAP"


def test_generate_snapshot(db_session: Session, test_symbol_and_candles):
    """Market Snapshot 생성 테스트"""
    generator = SnapshotGenerator(db_session)
    
    snapshot = generator.generate_snapshot(
        test_symbol_and_candles,
        Timeframe.FIVE_MIN,
        limit=100
    )
    
    # 필수 필드 확인
    assert snapshot["symbol"] == test_symbol_and_candles
    assert snapshot["timeframe"] == Timeframe.FIVE_MIN.value
    assert "timestamp" in snapshot
    assert "price" in snapshot
    assert snapshot["price"] > 0
    assert "trend" in snapshot
    assert snapshot["trend"] in ["UPTREND", "DOWNTREND", "SIDEWAYS"]
    
    # 기술 지표 확인
    assert "rsi" in snapshot
    assert "ema" in snapshot
    assert "atr" in snapshot
    
    # 시장 구조 확인
    assert "market_structure" in snapshot
    assert "higher_highs" in snapshot["market_structure"]
    assert "higher_lows" in snapshot["market_structure"]
    assert "lower_highs" in snapshot["market_structure"]
    assert "lower_lows" in snapshot["market_structure"]
    
    # 지지/저항선 확인
    assert "support" in snapshot
    assert "resistance" in snapshot
    assert isinstance(snapshot["support"], list)
    assert isinstance(snapshot["resistance"], list)
    
    # Order Blocks 및 FVG 확인
    assert "order_blocks" in snapshot
    assert "fvg_zones" in snapshot
    assert isinstance(snapshot["order_blocks"], list)
    assert isinstance(snapshot["fvg_zones"], list)
    
    # Notes 확인
    assert "notes" in snapshot
    assert isinstance(snapshot["notes"], str)
    assert len(snapshot["notes"]) > 0
    
    print(f"✅ Market Snapshot 생성 성공:")
    print(f"   - Symbol: {snapshot['symbol']}")
    print(f"   - Price: {snapshot['price']:.2f}")
    print(f"   - Trend: {snapshot['trend']}")
    rsi_str = f"{snapshot['rsi']:.2f}" if snapshot['rsi'] else "N/A"
    print(f"   - RSI: {rsi_str}")
    print(f"   - Notes: {snapshot['notes'][:100]}...")


def test_snapshot_with_insufficient_data(db_session: Session):
    """데이터 부족 시 에러 처리 테스트"""
    generator = SnapshotGenerator(db_session)
    
    with pytest.raises(ValueError):
        generator.generate_snapshot("NONEXISTENT", Timeframe.FIVE_MIN, limit=10)
    
    print("✅ 데이터 부족 시 에러 처리 확인")

