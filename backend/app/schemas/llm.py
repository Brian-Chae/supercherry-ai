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
    analysis_type: Optional[str] = None
    is_market_closed: Optional[bool] = None
    date: Optional[str] = None
    snapshot: Optional[Dict[str, Any]] = None
    playbooks_used: Optional[Dict[str, Any]] = None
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


class DailyAnalysisRequest(BaseModel):
    """일봉 기준 분석 요청"""
    symbol: str = Field(..., description="종목 코드")
    limit: int = Field(240, ge=50, le=1000, description="조회할 캔들 개수")


class ComprehensiveAnalysisRequest(BaseModel):
    """종합 분석 요청 (두 ETF 비교)"""
    symbol1: str = Field("069500", description="첫 번째 종목 코드 (KODEX 200)")
    symbol2: str = Field("114800", description="두 번째 종목 코드 (KODEX 인버스)")
    limit: int = Field(240, ge=50, le=1000, description="조회할 캔들 개수")


class ComprehensiveAnalysisResponse(BaseModel):
    """종합 분석 응답"""
    symbol1: str
    symbol2: str
    snapshot1: Dict[str, Any]
    snapshot2: Dict[str, Any]
    analysis1: Dict[str, Any]
    analysis2: Dict[str, Any]
    comprehensive_analysis: Dict[str, Any]  # 종합 분석 결과 (보유 비율 포함)

    class Config:
        from_attributes = True

