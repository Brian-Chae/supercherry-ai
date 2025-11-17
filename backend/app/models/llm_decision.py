"""LLM 판단 히스토리 모델"""
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class LLMDecision(Base):
    """LLM 판단 히스토리"""
    __tablename__ = "llm_decisions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    symbol_id = Column(String, nullable=False, index=True)
    timeframe = Column(String, nullable=False, index=True)
    
    # 판단 결과
    action = Column(String, nullable=False)  # BUY, SELL, FLAT
    confidence = Column(Float, nullable=False)  # 0.0-1.0
    reasoning = Column(Text, nullable=True)
    
    # 거래 정보
    entry_price = Column(Float, nullable=True)
    stop_loss = Column(Float, nullable=True)
    take_profit = Column(Float, nullable=True)
    position_size_percent = Column(Float, nullable=True)  # 0-100
    risk_reward_ratio = Column(Float, nullable=True)
    
    # 추가 정보
    key_factors = Column(JSON, nullable=True)  # List[str]
    warnings = Column(JSON, nullable=True)  # List[str]
    
    # 스냅샷 및 컨텍스트 (참고용)
    snapshot = Column(JSON, nullable=True)  # Market Snapshot 전체
    playbooks_used = Column(JSON, nullable=True)  # 사용된 플레이북 정보
    
    # 메타데이터
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # 관계
    user = relationship("User", back_populates="llm_decisions")

