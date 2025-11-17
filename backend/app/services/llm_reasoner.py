"""LLM 판단 서비스

Market Snapshot과 RAG 컨텍스트를 기반으로 LLM이 거래 결정을 내립니다.
"""
import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.services.llm_service import LLMService
from app.services.rag_service import RAGService
from app.services.snapshot_generator import SnapshotGenerator
from app.services.prompts import (
    get_system_prompt,
    build_trading_decision_prompt,
    build_market_analysis_prompt
)

logger = logging.getLogger(__name__)


class LLMReasoner:
    """LLM 기반 거래 판단 서비스"""
    
    def __init__(self, db: Session):
        self.db = db
        self.llm_service = LLMService(db=db)  # DB 세션 전달
        self.rag_service = RAGService()
        self.snapshot_generator = SnapshotGenerator(db)
    
    def make_decision(
        self,
        symbol_id: str,
        timeframe: str,
        limit: int = 200
    ) -> Dict[str, Any]:
        """거래 결정 생성
        
        Args:
            symbol_id: 종목 코드
            timeframe: 타임프레임 문자열 (예: "5m")
            limit: 조회할 캔들 개수
        
        Returns:
            {
                "snapshot": Dict,
                "playbooks": List,
                "decision": Dict,
                "analysis": Dict
            }
        """
        from app.constants import Timeframe
        
        # Timeframe 문자열을 Enum으로 변환
        timeframe_enum = Timeframe(timeframe)
        
        # Market Snapshot 생성
        snapshot = self.snapshot_generator.generate_snapshot(
            symbol_id,
            timeframe_enum,
            limit=limit
        )
        
        # RAG로 관련 플레이북 검색
        playbook_context = self.rag_service.get_context_for_llm(snapshot, max_sections=5)
        playbook_summary = self.rag_service.get_playbook_summary(snapshot)
        
        # LLM 프롬프트 생성
        system_prompt = get_system_prompt()
        user_prompt = build_trading_decision_prompt(snapshot, playbook_context)
        
        # LLM 호출
        decision_json = self.llm_service.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=4096,  # 충분한 토큰 수 확보 (MAX_TOKENS 방지)
            temperature=0.3  # 결정은 낮은 온도로 일관성 있게
        )
        
        if not decision_json:
            logger.warning("LLM이 응답을 생성하지 못했습니다. 기본값을 사용합니다.")
            decision_json = {
                "action": "FLAT",
                "confidence": 0.0,
                "reasoning": "LLM 응답 생성 실패",
                "entry_price": None,
                "stop_loss": None,
                "take_profit": None,
                "position_size_percent": 0,
                "risk_reward_ratio": None,
                "key_factors": [],
                "warnings": ["LLM 응답 생성 실패"]
            }
        
        # 시장 분석도 함께 생성 (선택적)
        analysis_prompt = build_market_analysis_prompt(snapshot, playbook_context)
        analysis_json = self.llm_service.generate_json(
            system_prompt=system_prompt,
            user_prompt=analysis_prompt,
            max_tokens=4096,  # 충분한 토큰 수 확보 (MAX_TOKENS 방지)
            temperature=0.5
        )
        
        return {
            "snapshot": snapshot,
            "playbooks": playbook_summary,
            "decision": decision_json,
            "analysis": analysis_json or {}
        }
    
    def analyze_market(
        self,
        symbol_id: str,
        timeframe: str,
        limit: int = 200
    ) -> Dict[str, Any]:
        """시장 분석만 수행 (의사결정 없이)
        
        Args:
            symbol_id: 종목 코드
            timeframe: 타임프레임 문자열
            limit: 조회할 캔들 개수
        
        Returns:
            {
                "snapshot": Dict,
                "playbooks": List,
                "analysis": Dict
            }
        """
        from app.constants import Timeframe
        
        timeframe_enum = Timeframe(timeframe)
        
        # Market Snapshot 생성
        snapshot = self.snapshot_generator.generate_snapshot(
            symbol_id,
            timeframe_enum,
            limit=limit
        )
        
        # RAG로 관련 플레이북 검색
        playbook_context = self.rag_service.get_context_for_llm(snapshot, max_sections=5)
        playbook_summary = self.rag_service.get_playbook_summary(snapshot)
        
        # 시장 분석 프롬프트
        system_prompt = get_system_prompt()
        analysis_prompt = build_market_analysis_prompt(snapshot, playbook_context)
        
        # LLM 호출
        analysis_json = self.llm_service.generate_json(
            system_prompt=system_prompt,
            user_prompt=analysis_prompt,
            max_tokens=4096,  # 충분한 토큰 수 확보 (MAX_TOKENS 방지)
            temperature=0.5
        )
        
        return {
            "snapshot": snapshot,
            "playbooks": playbook_summary,
            "analysis": analysis_json or {}
        }

