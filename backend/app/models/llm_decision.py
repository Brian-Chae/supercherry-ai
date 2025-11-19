"""LLM 판단 히스토리 모델"""
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, ForeignKey, Text, Boolean, Index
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
    action = Column(String, nullable=False)  # BUY, SELL, FLAT, ANALYSIS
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
    
    # 일일 분석 관련 필드
    analysis_type = Column(String, nullable=True, index=True)  # DAILY_AUTO, MANUAL, COMPREHENSIVE
    is_market_closed = Column(Boolean, nullable=True)  # 분석 생성 시점의 장 마감 여부
    date = Column(String, nullable=True, index=True)  # 분석 날짜 (YYYY-MM-DD 형식)
    
    # 메타데이터
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # 관계
    user = relationship("User", back_populates="llm_decisions")
    
    # 복합 인덱스: 일봉 분석 조회 최적화
    __table_args__ = (
        Index('ix_llm_decisions_date_symbol', 'date', 'symbol_id'),
    )

