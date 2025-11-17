from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from app.constants import SymbolType


class Symbol(Base):
    __tablename__ = "symbols"
    
    symbol = Column(String, primary_key=True, index=True)  # 종목 코드 (예: "069500" for KODEX200)
    name = Column(String, nullable=False)  # 종목명 (예: "KODEX 200")
    symbol_type = Column(SQLEnum(SymbolType), nullable=False, index=True)  # ETF, CRYPTO, STOCK, INDEX
    market = Column(String, nullable=False)  # 시장 정보 (예: "KRX", "Binance")
    exchange = Column(String, nullable=False)  # 거래소 (예: "KRX", "Binance")
    is_active = Column(Boolean, default=True, index=True)  # 활성화 여부
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    candles = relationship("Candle", back_populates="symbol", cascade="all, delete-orphan")

