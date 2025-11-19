"""시장 관련 타입 정의"""
from typing import TypedDict, List, Optional, Dict, Any
from datetime import datetime


class MarketStructureDict(TypedDict, total=False):
    """시장 구조 정보"""
    higher_highs: int
    higher_lows: int
    lower_highs: int
    lower_lows: int


class SwingPointDict(TypedDict, total=False):
    """스윙 포인트 정보"""
    timestamp: str  # ISO 형식 문자열
    price: float
    type: str  # "high" 또는 "low"
    pattern: Optional[str]  # "HH", "HL", "LH", "LL"
    index: int


class OrderBlockDict(TypedDict, total=False):
    """Order Block 정보"""
    timestamp: str
    price: float
    type: str  # "BULLISH" 또는 "BEARISH"
    # 기타 필드들...


class FVGZoneDict(TypedDict, total=False):
    """FVG Zone 정보"""
    timestamp: str
    price: float
    filled: bool
    # 기타 필드들...


class MarketSnapshot(TypedDict, total=False):
    """Market Snapshot 타입 정의"""
    symbol: str
    timeframe: str
    timestamp: datetime
    price: float
    trend: str
    rsi: Optional[float]
    ema: Optional[float]
    atr: Optional[float]
    ema_series: Dict[str, Optional[float]]  # ema_20, ema_50, ema_200
    support: List[float]
    resistance: List[float]
    market_structure: MarketStructureDict
    swing_points: List[SwingPointDict]
    order_blocks: List[OrderBlockDict]
    fvg_zones: List[FVGZoneDict]
    notes: str


class LLMDecisionDict(TypedDict, total=False):
    """LLM 결정 결과 타입 정의"""
    action: str  # "BUY", "SELL", "FLAT", "ANALYSIS"
    confidence: float  # 0.0-1.0
    reasoning: Optional[str]
    entry_price: Optional[float]
    stop_loss: Optional[float]
    take_profit: Optional[float]
    position_size_percent: Optional[float]  # 0-100
    risk_reward_ratio: Optional[float]
    key_factors: List[str]
    warnings: List[str]


class LLMDecisionResult(TypedDict, total=False):
    """LLM 결정 전체 결과 타입 정의"""
    snapshot: MarketSnapshot
    playbooks: List[Dict[str, Any]]
    decision: LLMDecisionDict
    analysis: Dict[str, Any]


class MarketAnalysisResult(TypedDict, total=False):
    """시장 분석 결과 타입 정의"""
    snapshot: MarketSnapshot
    playbooks: List[Dict[str, Any]]
    analysis: Dict[str, Any]


class ComprehensiveAnalysisResult(TypedDict, total=False):
    """종합 분석 결과 타입 정의"""
    snapshot1: MarketSnapshot
    snapshot2: MarketSnapshot
    analysis1: Dict[str, Any]
    analysis2: Dict[str, Any]
    comprehensive_analysis: Dict[str, Any]

