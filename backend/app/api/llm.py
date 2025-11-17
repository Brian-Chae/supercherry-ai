"""LLM 판단 API 엔드포인트"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Any, Dict
from datetime import datetime
from app.database import get_db
from app.models.user import User
from app.models.symbol import Symbol
from app.models.llm_decision import LLMDecision
from app.api.dependencies import get_current_user
from app.services.llm_reasoner import LLMReasoner
from app.schemas.llm import (
    LLMDecisionRequest,
    LLMDecisionResponse,
    LLMDecisionHistoryResponse,
    MarketAnalysisRequest,
    MarketAnalysisResponse
)
from app.constants import Timeframe
from app.exceptions import NotFoundError


def json_serialize_datetime(obj: Any) -> Any:
    """datetime 객체를 JSON 직렬화 가능한 형식으로 변환"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {k: json_serialize_datetime(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [json_serialize_datetime(item) for item in obj]
    else:
        return obj

router = APIRouter(prefix="/api/llm", tags=["llm"])


@router.post("/decision", response_model=LLMDecisionResponse)
def make_decision(
    request: LLMDecisionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """LLM 기반 거래 결정 생성
    
    Market Snapshot과 RAG 컨텍스트를 기반으로 LLM이 거래 결정을 내립니다.
    결정은 데이터베이스에 저장됩니다.
    """
    # Symbol 조회
    symbol_obj = db.query(Symbol).filter(Symbol.symbol == request.symbol).first()
    if not symbol_obj:
        raise NotFoundError("Symbol")
    
    try:
        # LLM 판단 서비스 호출
        reasoner = LLMReasoner(db)
        result = reasoner.make_decision(
            symbol_obj.symbol,
            request.timeframe.value,
            limit=request.limit
        )
        
        # 데이터베이스에 저장 (datetime 객체를 JSON 직렬화 가능한 형식으로 변환)
        snapshot_serialized = json_serialize_datetime(result["snapshot"])
        playbooks_serialized = json_serialize_datetime(result["playbooks"])
        
        decision = LLMDecision(
            user_id=current_user.id,
            symbol_id=request.symbol,
            timeframe=request.timeframe.value,
            action=result["decision"]["action"],
            confidence=result["decision"]["confidence"],
            reasoning=result["decision"].get("reasoning"),
            entry_price=result["decision"].get("entry_price"),
            stop_loss=result["decision"].get("stop_loss"),
            take_profit=result["decision"].get("take_profit"),
            position_size_percent=result["decision"].get("position_size_percent"),
            risk_reward_ratio=result["decision"].get("risk_reward_ratio"),
            key_factors=result["decision"].get("key_factors", []),
            warnings=result["decision"].get("warnings", []),
            snapshot=snapshot_serialized,
            playbooks_used=playbooks_serialized
        )
        
        db.add(decision)
        db.commit()
        db.refresh(decision)
        
        # 응답 생성
        return LLMDecisionResponse(
            id=decision.id,
            symbol=request.symbol,
            timeframe=request.timeframe.value,
            action=decision.action,
            confidence=decision.confidence,
            reasoning=decision.reasoning,
            entry_price=decision.entry_price,
            stop_loss=decision.stop_loss,
            take_profit=decision.take_profit,
            position_size_percent=decision.position_size_percent,
            risk_reward_ratio=decision.risk_reward_ratio,
            key_factors=decision.key_factors or [],
            warnings=decision.warnings or [],
            snapshot=result["snapshot"],
            playbooks=result["playbooks"],
            analysis=result.get("analysis"),
            created_at=decision.created_at
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate LLM decision: {str(e)}"
        )


@router.post("/analysis", response_model=MarketAnalysisResponse)
def analyze_market(
    request: MarketAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """시장 분석 (의사결정 없이)
    
    Market Snapshot과 RAG 컨텍스트를 기반으로 시장 상황을 분석합니다.
    """
    # Symbol 조회
    symbol_obj = db.query(Symbol).filter(Symbol.symbol == request.symbol).first()
    if not symbol_obj:
        raise NotFoundError("Symbol")
    
    try:
        # LLM 판단 서비스 호출 (분석만)
        reasoner = LLMReasoner(db)
        result = reasoner.analyze_market(
            symbol_obj.symbol,
            request.timeframe.value,
            limit=request.limit
        )
        
        return MarketAnalysisResponse(
            symbol=request.symbol,
            timeframe=request.timeframe.value,
            snapshot=result["snapshot"],
            playbooks=result["playbooks"],
            analysis=result["analysis"]
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyze market: {str(e)}"
        )


@router.get("/decisions", response_model=List[LLMDecisionHistoryResponse])
def get_decision_history(
    symbol: Optional[str] = Query(None, description="종목 코드 필터"),
    timeframe: Optional[Timeframe] = Query(None, description="타임프레임 필터"),
    limit: int = Query(50, ge=1, le=100, description="조회 개수"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """LLM 판단 히스토리 조회"""
    query = db.query(LLMDecision).filter(LLMDecision.user_id == current_user.id)
    
    if symbol:
        query = query.filter(LLMDecision.symbol_id == symbol)
    
    if timeframe:
        query = query.filter(LLMDecision.timeframe == timeframe.value)
    
    decisions = query.order_by(LLMDecision.created_at.desc()).limit(limit).all()
    
    return [
        LLMDecisionHistoryResponse(
            id=d.id,
            symbol_id=d.symbol_id,
            timeframe=d.timeframe,
            action=d.action,
            confidence=d.confidence,
            reasoning=d.reasoning,
            entry_price=d.entry_price,
            stop_loss=d.stop_loss,
            take_profit=d.take_profit,
            position_size_percent=d.position_size_percent,
            risk_reward_ratio=d.risk_reward_ratio,
            key_factors=d.key_factors or [],
            warnings=d.warnings or [],
            created_at=d.created_at
        )
        for d in decisions
    ]


@router.get("/decisions/{decision_id}", response_model=LLMDecisionHistoryResponse)
def get_decision_detail(
    decision_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """특정 LLM 판단 상세 조회"""
    decision = db.query(LLMDecision).filter(
        LLMDecision.id == decision_id,
        LLMDecision.user_id == current_user.id
    ).first()
    
    if not decision:
        raise NotFoundError("LLM Decision")
    
    return LLMDecisionHistoryResponse(
        id=decision.id,
        symbol_id=decision.symbol_id,
        timeframe=decision.timeframe,
        action=decision.action,
        confidence=decision.confidence,
        reasoning=decision.reasoning,
        entry_price=decision.entry_price,
        stop_loss=decision.stop_loss,
        take_profit=decision.take_profit,
        position_size_percent=decision.position_size_percent,
        risk_reward_ratio=decision.risk_reward_ratio,
        key_factors=decision.key_factors or [],
        warnings=decision.warnings or [],
        created_at=decision.created_at
    )

