"""Candle 모델 및 서비스 테스트"""
import pytest
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.candle import Candle
from app.services.candle_service import CandleService
from app.schemas.market import CandleCreate
from app.constants import Timeframe


def test_create_candle(db_session: Session):
    """Candle 생성 테스트"""
    service = CandleService(db_session)
    
    candle_data = CandleCreate(
        symbol_id="069500",
        timeframe=Timeframe.FIVE_MIN,
        timestamp=datetime.now(timezone.utc),
        open=100.0,
        high=105.0,
        low=99.0,
        close=103.0,
        volume=1000.0
    )
    
    candle = service.create_candle(candle_data)
    
    assert candle.symbol_id == "069500"
    assert candle.timeframe == Timeframe.FIVE_MIN
    assert candle.open == 100.0
    assert candle.high == 105.0
    assert candle.low == 99.0
    assert candle.close == 103.0
    assert candle.volume == 1000.0


def test_upsert_candle(db_session: Session):
    """Candle 업서트 테스트 (중복 방지)"""
    service = CandleService(db_session)
    
    timestamp = datetime.now(timezone.utc)
    
    candle_data = CandleCreate(
        symbol_id="069500",
        timeframe=Timeframe.FIVE_MIN,
        timestamp=timestamp,
        open=100.0,
        high=105.0,
        low=99.0,
        close=103.0,
        volume=1000.0
    )
    
    # 첫 번째 호출: 생성
    candle1 = service.upsert_candle(candle_data)
    assert candle1.close == 103.0
    
    # 두 번째 호출: 업데이트 (같은 timestamp)
    candle_data.close = 104.0
    candle2 = service.upsert_candle(candle_data)
    assert candle2.id == candle1.id  # 같은 레코드
    assert candle2.close == 104.0  # 업데이트됨


def test_get_candles_by_limit(db_session: Session):
    """최신 N개 조회 테스트"""
    service = CandleService(db_session)
    
    # 테스트 데이터 생성
    base_time = datetime.now(timezone.utc)
    for i in range(5):
        candle_data = CandleCreate(
            symbol_id="069500",
            timeframe=Timeframe.FIVE_MIN,
            timestamp=base_time.replace(minute=base_time.minute + i * 5),
            open=100.0 + i,
            high=105.0 + i,
            low=99.0 + i,
            close=103.0 + i,
            volume=1000.0 + i
        )
        service.create_candle(candle_data)
    
    # 최신 3개 조회
    candles, total_count, has_more = service._get_candles_by_limit(
        "069500",
        Timeframe.FIVE_MIN,
        limit=3,
        order="desc"
    )
    
    assert len(candles) == 3
    assert total_count == 3


def test_get_candles_by_date_range(db_session: Session):
    """기간 조회 테스트"""
    service = CandleService(db_session)
    
    # 테스트 데이터 생성
    base_time = datetime.now(timezone.utc)
    for i in range(10):
        candle_data = CandleCreate(
            symbol_id="069500",
            timeframe=Timeframe.FIVE_MIN,
            timestamp=base_time.replace(minute=base_time.minute + i * 5),
            open=100.0 + i,
            high=105.0 + i,
            low=99.0 + i,
            close=103.0 + i,
            volume=1000.0 + i
        )
        service.create_candle(candle_data)
    
    # 기간 조회
    start_date = base_time.replace(minute=base_time.minute + 2 * 5)
    end_date = base_time.replace(minute=base_time.minute + 7 * 5)
    
    candles, total_count, has_more = service._get_candles_by_date_range(
        "069500",
        Timeframe.FIVE_MIN,
        start_date,
        end_date,
        limit=10,
        offset=0,
        order="desc"
    )
    
    assert len(candles) <= 10
    assert total_count >= len(candles)


def test_get_latest_candle(db_session: Session):
    """최신 캔들 조회 테스트"""
    service = CandleService(db_session)
    
    # 기존 데이터 정리 (테스트 격리)
    db_session.query(Candle).filter(
        Candle.symbol_id == "TEST_LATEST",
        Candle.timeframe == Timeframe.FIVE_MIN
    ).delete()
    db_session.commit()
    
    # 테스트 데이터 생성
    from datetime import timedelta
    base_time = datetime.now(timezone.utc)
    expected_close = None
    for i in range(3):
        close_value = 200.0 + i  # 고유한 값으로 설정
        candle_data = CandleCreate(
            symbol_id="TEST_LATEST",
            timeframe=Timeframe.FIVE_MIN,
            timestamp=base_time + timedelta(minutes=i * 5),
            open=100.0 + i,
            high=105.0 + i,
            low=99.0 + i,
            close=close_value,
            volume=1000.0 + i
        )
        service.create_candle(candle_data)
        expected_close = close_value  # 마지막 값 저장
    
    # 최신 캔들 조회
    latest = service.get_latest_candle("TEST_LATEST", Timeframe.FIVE_MIN)
    
    assert latest is not None
    # 가장 최신 데이터의 close 값 확인
    assert float(latest.close) == expected_close

