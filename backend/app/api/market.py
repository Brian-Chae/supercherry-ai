from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from app.database import get_db
from app.models.user import User
from app.models.trading_account import TradingAccount
from app.models.symbol import Symbol
from app.api.dependencies import get_current_user
from app.services.kis_api import KISAPIClient
from app.services.candle_service import CandleService
from app.services.snapshot_generator import SnapshotGenerator
from app.schemas.market import CandleQueryParams, CandleListResponse, MarketSnapshotResponse
from app.constants import Timeframe
from app.exceptions import NotFoundError

router = APIRouter(prefix="/api/market", tags=["market"])


@router.get("/current-price/{symbol}")
def get_current_price(
    symbol: str,
    market_code: str = "J",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """현재가 조회"""
    # 사용자의 활성 계정 조회
    trading_account = db.query(TradingAccount).filter(
        TradingAccount.user_id == current_user.id,
        TradingAccount.is_active == True
    ).first()
    
    if not trading_account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trading account not found"
        )
    
    try:
        client = KISAPIClient(trading_account, db)
        result = client.get_current_price(symbol, market_code)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get current price: {str(e)}"
        )


@router.get("/candles/{symbol}", response_model=CandleListResponse)
def get_candles(
    symbol: str,
    timeframe: Timeframe = Query(..., description="Timeframe (1m, 5m, 15m, etc.)"),
    # 최신 N개 조회
    limit: Optional[int] = Query(None, gt=0, le=10000, description="최신 N개 조회"),
    # 특정일 기준 tick 수 조회
    base_date: Optional[datetime] = Query(None, description="특정일 기준 (ISO 8601)"),
    tick_count: Optional[int] = Query(None, gt=0, le=10000, description="Tick 수"),
    # 기간 조회
    start_date: Optional[datetime] = Query(None, description="시작일 (ISO 8601)"),
    end_date: Optional[datetime] = Query(None, description="종료일 (ISO 8601)"),
    # 추가 옵션
    order: str = Query("desc", pattern="^(asc|desc)$", description="정렬 순서"),
    offset: int = Query(0, ge=0, description="오프셋 (페이징)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """캔들 데이터 조회 - 유연한 쿼리 옵션 지원
    
    사용 예시:
    - 최신 100개: ?timeframe=5m&limit=100
    - 특정일 기준 50개: ?timeframe=5m&base_date=2025-01-15T09:00:00&tick_count=50
    - 기간 조회: ?timeframe=5m&start_date=2025-01-01T09:00:00&end_date=2025-01-15T15:30:00
    """
    # Symbol 조회
    symbol_obj = db.query(Symbol).filter(Symbol.symbol == symbol).first()
    if not symbol_obj:
        raise NotFoundError("Symbol")
    
    # 쿼리 파라미터 검증
    try:
        query_params = CandleQueryParams(
            timeframe=timeframe,
            limit=limit,
            base_date=base_date,
            tick_count=tick_count,
            start_date=start_date,
            end_date=end_date,
            order=order,
            offset=offset
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    
    # Service 호출
    candle_service = CandleService(db)
    candles, total_count, has_more = candle_service.get_candles(
        symbol_obj.symbol,
        timeframe,
        query_params.model_dump(exclude_none=True)
    )
    
    return CandleListResponse(
        candles=candles,
        total_count=total_count if (start_date and end_date) else None,
        has_more=has_more,
        query_params=query_params.model_dump(exclude_none=True)
    )


@router.get("/snapshot/{symbol}", response_model=MarketSnapshotResponse)
def get_market_snapshot(
    symbol: str,
    timeframe: Timeframe = Query(Timeframe.FIVE_MIN, description="Timeframe (1m, 5m, 15m, etc.)"),
    limit: int = Query(200, ge=50, le=1000, description="조회할 캔들 개수"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Market Snapshot 조회
    
    기술 지표(RSI, EMA, ATR)와 시장 구조 분석(HH/HL/LH/LL, 지지/저항, OB, FVG)을
    통합하여 시장 스냅샷을 생성합니다.
    
    Args:
        symbol: 종목 코드
        timeframe: 타임프레임 (기본값: 5m)
        limit: 조회할 캔들 개수 (기본값: 200, 최소: 50, 최대: 1000)
    
    Returns:
        MarketSnapshotResponse: 시장 스냅샷 데이터
    """
    # Symbol 조회
    symbol_obj = db.query(Symbol).filter(Symbol.symbol == symbol).first()
    if not symbol_obj:
        raise NotFoundError("Symbol")
    
    try:
        snapshot_generator = SnapshotGenerator(db)
        snapshot = snapshot_generator.generate_snapshot(
            symbol_obj.symbol,
            timeframe,
            limit=limit
        )
        return snapshot
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate market snapshot: {str(e)}"
        )

