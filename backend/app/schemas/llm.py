"""LLM 판단 관련 스키마"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.constants import Timeframe


class LLMDecisionRequest(BaseModel):
    """LLM 판단 요청"""
    symbol: str = Field(..., description="종목 코드")
    timeframe: Timeframe = Field(..., description="타임프레임")
    limit: int = Field(200, ge=50, le=1000, description="조회할 캔들 개수")


class LLMDecisionResponse(BaseModel):
    """LLM 판단 응답"""
    id: Optional[int] = None
    symbol: str
    timeframe: str
    action: str  # BUY, SELL, FLAT
    confidence: float
    reasoning: Optional[str]
    entry_price: Optional[float]
    stop_loss: Optional[float]
    take_profit: Optional[float]
    position_size_percent: Optional[float]
    risk_reward_ratio: Optional[float]
    key_factors: List[str]
    warnings: List[str]
    snapshot: Dict[str, Any]
    playbooks: Dict[str, Any]
    analysis: Optional[Dict[str, Any]]
    created_at: Optional[datetime]

    class Config:
        from_attributes = True


class LLMDecisionHistoryResponse(BaseModel):
    """LLM 판단 히스토리 응답"""
    id: int
    symbol_id: str
    timeframe: str
    action: str
    confidence: float
    reasoning: Optional[str]
    entry_price: Optional[float]
    stop_loss: Optional[float]
    take_profit: Optional[float]
    position_size_percent: Optional[float]
    risk_reward_ratio: Optional[float]
    key_factors: List[str]
    warnings: List[str]
    created_at: datetime

    class Config:
        from_attributes = True


class MarketAnalysisRequest(BaseModel):
    """시장 분석 요청"""
    symbol: str = Field(..., description="종목 코드")
    timeframe: Timeframe = Field(..., description="타임프레임")
    limit: int = Field(200, ge=50, le=1000, description="조회할 캔들 개수")


class MarketAnalysisResponse(BaseModel):
    """시장 분석 응답"""
    symbol: str
    timeframe: str
    snapshot: Dict[str, Any]
    playbooks: Dict[str, Any]
    analysis: Dict[str, Any]

    class Config:
        from_attributes = True

