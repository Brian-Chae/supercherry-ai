from pydantic import BaseModel, Field, model_validator
from datetime import datetime
from typing import Optional, List, Dict, Any
from app.constants import Timeframe


class CandleBase(BaseModel):
    open: float
    high: float
    low: float
    close: float
    volume: float
    timestamp: datetime


class CandleCreate(CandleBase):
    symbol_id: str
    timeframe: Timeframe


class CandleResponse(CandleBase):
    id: int
    symbol_id: str
    timeframe: Timeframe
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    # 기술적 지표
    ema_10: Optional[float] = None
    ema_20: Optional[float] = None
    ema_50: Optional[float] = None
    rsi_14: Optional[float] = None
    atr_14: Optional[float] = None
    macd_line: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None
    bb_upper: Optional[float] = None
    bb_middle: Optional[float] = None
    bb_lower: Optional[float] = None

    class Config:
        from_attributes = True


class CandleQueryParams(BaseModel):
    timeframe: Timeframe
    limit: Optional[int] = Field(None, gt=0, le=10000)
    base_date: Optional[datetime] = None
    tick_count: Optional[int] = Field(None, gt=0, le=10000)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    order: str = Field("desc", pattern="^(asc|desc)$")
    offset: int = Field(0, ge=0)

    @model_validator(mode='after')
    def validate_query_groups(self):
        """쿼리 파라미터 그룹 검증"""
        has_limit = self.limit is not None
        has_base_date = self.base_date is not None
        has_tick_count = self.tick_count is not None
        has_date_range = self.start_date is not None and self.end_date is not None
        
        # Case 1: limit만 있는 경우 (최신 N개)
        if has_limit and not (has_base_date or has_date_range):
            return self
        
        # Case 2: base_date + tick_count
        if has_base_date and has_tick_count:
            if has_limit or has_date_range:
                raise ValueError("base_date + tick_count는 다른 파라미터와 함께 사용할 수 없습니다.")
            return self
        
        # Case 3: start_date + end_date (기간 조회)
        if has_date_range:
            if has_base_date or has_tick_count:
                raise ValueError("start_date + end_date는 base_date/tick_count와 함께 사용할 수 없습니다.")
            return self
        
        # 기본값: limit=100
        if not (has_limit or has_base_date or has_date_range):
            self.limit = 100
        
        return self


class CandleListResponse(BaseModel):
    candles: List[CandleResponse]
    total_count: Optional[int] = None
    has_more: bool = False
    query_params: Dict[str, Any]


class MarketSnapshotResponse(BaseModel):
    """Market Snapshot 응답 스키마"""
    symbol: str
    timeframe: str
    timestamp: datetime
    price: float
    trend: str
    rsi: Optional[float] = None
    ema: Optional[float] = None
    atr: Optional[float] = None
    ema_series: Dict[str, List[Optional[float]]] = {}  # EMA 시리즈 (ema_20, ema_50, ema_200)
    support: List[float] = []
    resistance: List[float] = []
    market_structure: Dict[str, int] = {}
    swing_points: List[Dict[str, Any]] = []
    order_blocks: List[Dict[str, Any]] = []
    fvg_zones: List[Dict[str, Any]] = []
    notes: str = ""

    class Config:
        from_attributes = True
