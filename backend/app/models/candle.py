from sqlalchemy import Column, Integer, String, ForeignKey, Numeric, DateTime, UniqueConstraint, Index, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from app.constants import Timeframe


class Candle(Base):
    __tablename__ = "candles"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol_id = Column(String, ForeignKey("symbols.symbol"), nullable=False, index=True)
    timeframe = Column(SQLEnum(Timeframe), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    
    # OHLCV 데이터
    open = Column(Numeric(precision=20, scale=4), nullable=False)
    high = Column(Numeric(precision=20, scale=4), nullable=False)
    low = Column(Numeric(precision=20, scale=4), nullable=False)
    close = Column(Numeric(precision=20, scale=4), nullable=False)
    volume = Column(Numeric(precision=20, scale=4), nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    symbol = relationship("Symbol", back_populates="candles")
    
    # 복합 인덱스: (symbol_id, timeframe, timestamp DESC) - 가장 자주 사용되는 조회 패턴
    __table_args__ = (
        Index('idx_candle_symbol_timeframe_timestamp', 'symbol_id', 'timeframe', 'timestamp'),
        UniqueConstraint('symbol_id', 'timeframe', 'timestamp', name='uq_candle_symbol_timeframe_timestamp'),
    )

