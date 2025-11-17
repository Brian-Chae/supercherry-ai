"""RAG (Retrieval Augmented Generation) 서비스

시장 스냅샷을 기반으로 벡터DB에서 관련 플레이북을 검색하고,
LLM이 참조할 수 있는 컨텍스트를 제공합니다.
"""
import logging
from typing import List, Dict, Any
from app.services.vector_db import VectorDBService
from app.services.snapshot_generator import SnapshotGenerator

logger = logging.getLogger(__name__)


class RAGService:
    """RAG 서비스 클래스"""
    
    def __init__(self):
        self.vector_db = VectorDBService()
    
    def retrieve_relevant_playbooks(
        self,
        snapshot: Dict[str, Any],
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """시장 스냅샷을 기반으로 관련 플레이북 검색
        
        Args:
            snapshot: Market Snapshot 데이터
            limit: 검색할 플레이북 개수
        
        Returns:
            관련 플레이북 리스트
        """
        # 스냅샷을 기반으로 검색 쿼리 생성
        query_parts = []
        
        # 트렌드 정보
        if snapshot.get("trend"):
            query_parts.append(f"트렌드: {snapshot['trend']}")
        
        # 기술 지표 정보
        if snapshot.get("rsi"):
            rsi = snapshot["rsi"]
            if rsi > 70:
                query_parts.append("RSI 과매수 전략")
            elif rsi < 30:
                query_parts.append("RSI 과매도 전략")
            else:
                query_parts.append("RSI 정상 구간 전략")
        
        # 시장 구조 정보
        market_structure = snapshot.get("market_structure", {})
        if market_structure.get("higher_highs", 0) > 0 or market_structure.get("higher_lows", 0) > 0:
            query_parts.append("상승 추세 추종 전략")
        if market_structure.get("lower_highs", 0) > 0 or market_structure.get("lower_lows", 0) > 0:
            query_parts.append("하락 추세 추종 전략")
        
        # 지지/저항선 정보
        if snapshot.get("support"):
            query_parts.append("지지선 기반 전략")
        if snapshot.get("resistance"):
            query_parts.append("저항선 기반 전략")
        
        # Order Blocks 정보
        if snapshot.get("order_blocks"):
            query_parts.append("Order Block 전략")
        
        # FVG 정보
        if snapshot.get("fvg_zones"):
            query_parts.append("Fair Value Gap 전략")
        
        # 검색 쿼리 생성
        query = " ".join(query_parts) if query_parts else "트레이딩 전략"
        
        logger.info(f"Searching playbooks with query: {query}")
        
        # 벡터DB에서 검색
        results = self.vector_db.search(query, limit=limit, score_threshold=0.6)
        
        return results
    
    def get_context_for_llm(
        self,
        snapshot: Dict[str, Any],
        max_sections: int = 5
    ) -> str:
        """LLM이 사용할 컨텍스트 생성
        
        Args:
            snapshot: Market Snapshot 데이터
            max_sections: 최대 플레이북 섹션 개수
        
        Returns:
            LLM 프롬프트에 포함할 컨텍스트 문자열
        """
        playbooks = self.retrieve_relevant_playbooks(snapshot, limit=max_sections)
        
        if not playbooks:
            return "관련 플레이북을 찾을 수 없습니다."
        
        context_parts = ["## 관련 트레이딩 플레이북\n"]
        
        for i, playbook in enumerate(playbooks, 1):
            context_parts.append(f"### {i}. {playbook.get('metadata', {}).get('section_title', 'Section')}")
            context_parts.append(f"신뢰도: {playbook['score']:.2f}\n")
            context_parts.append(playbook['text'])
            context_parts.append("\n---\n")
        
        return "\n".join(context_parts)
    
    def get_playbook_summary(
        self,
        snapshot: Dict[str, Any]
    ) -> Dict[str, Any]:
        """플레이북 요약 정보 반환 (프론트엔드용)"""
        playbooks = self.retrieve_relevant_playbooks(snapshot, limit=5)
        
        return {
            "count": len(playbooks),
            "playbooks": [
                {
                    "title": pb.get("metadata", {}).get("section_title", "Unknown"),
                    "filename": pb.get("metadata", {}).get("filename", "Unknown"),
                    "score": pb["score"],
                    "preview": pb["text"][:200] + "..." if len(pb["text"]) > 200 else pb["text"]
                }
                for pb in playbooks
            ]
        }

