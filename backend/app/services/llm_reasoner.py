"""LLM 판단 서비스

Market Snapshot과 RAG 컨텍스트를 기반으로 LLM이 거래 결정을 내립니다.
"""
import logging
import json
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from app.services.llm_service import LLMService
from app.services.rag_service import RAGService
from app.services.snapshot_generator import SnapshotGenerator
from app.types.market import (
    LLMDecisionResult,
    MarketAnalysisResult,
    ComprehensiveAnalysisResult
)
from app.services.prompts import (
    get_system_prompt,
    build_trading_decision_prompt,
    build_market_analysis_prompt,
    build_comprehensive_analysis_prompt
)
from app.models.llm_decision import LLMDecision
from app.utils.serialization import json_serialize_datetime
from app.constants import ETFSymbols, MARKET_CLOSE_HOUR, MARKET_CLOSE_MINUTE

logger = logging.getLogger(__name__)

# 한국 시간대 (UTC+9)
KST = timezone(timedelta(hours=9))


def is_market_closed(now: Optional[datetime] = None) -> bool:
    """장 마감 여부 확인 (15:30 기준)
    
    Args:
        now: 확인할 시간 (기본값: 현재 시간)
    
    Returns:
        True: 장 마감 후 (15:30 이후), False: 장중
    """
    if now is None:
        now = datetime.now(KST)
    else:
        # UTC 시간을 KST로 변환
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        now = now.astimezone(KST)
    
    # 시간과 분 추출
    hour = now.hour
    minute = now.minute
    
    # 장 마감 시간 이후면 장 마감
    return hour > MARKET_CLOSE_HOUR or (hour == MARKET_CLOSE_HOUR and minute >= MARKET_CLOSE_MINUTE)


class LLMReasoner:
    """LLM 기반 거래 판단 서비스"""
    
    def __init__(
        self,
        db: Session,
        llm_service: Optional[LLMService] = None,
        rag_service: Optional[RAGService] = None,
        snapshot_generator: Optional[SnapshotGenerator] = None
    ):
        """LLMReasoner 초기화
        
        Args:
            db: 데이터베이스 세션 (필수)
            llm_service: LLM 서비스 인스턴스 (선택적, 기본값: 새로 생성)
            rag_service: RAG 서비스 인스턴스 (선택적, 기본값: 새로 생성)
            snapshot_generator: Snapshot 생성기 인스턴스 (선택적, 기본값: 새로 생성)
        """
        self.db = db
        self.llm_service = llm_service or LLMService(db=db)
        self.rag_service = rag_service or RAGService()
        self.snapshot_generator = snapshot_generator or SnapshotGenerator(db)
    
    def _retry_analysis(
        self,
        symbol_id: str,
        timeframe: str,
        limit: int,
        max_retries: int = 2
    ) -> tuple[Dict[str, Any], Dict[str, Any]]:
        """시장 분석 재시도 로직
        
        Args:
            symbol_id: 종목 코드
            timeframe: 타임프레임
            limit: 조회할 캔들 개수
            max_retries: 최대 재시도 횟수
            
        Returns:
            (snapshot, analysis) 튜플
        """
        retry_count = 0
        snapshot = {}
        analysis = {}
        
        try:
            result = self.analyze_market(symbol_id, timeframe, limit=limit)
            snapshot = result.get("snapshot", {})
            analysis = result.get("analysis", {})
            
            # analysis가 비어있거나 유효하지 않은 경우 재시도
            while (not analysis or not isinstance(analysis, dict) or len(analysis) == 0) and retry_count < max_retries:
                logger.warning(f"analysis가 비어있음, 재생성 시도 ({retry_count + 1}/{max_retries}): {symbol_id}")
                try:
                    retry_result = self.analyze_market(symbol_id, timeframe, limit=limit)
                    analysis = retry_result.get("analysis", {})
                    retry_count += 1
                    if analysis and isinstance(analysis, dict) and len(analysis) > 0:
                        logger.info(f"analysis 재생성 성공: {symbol_id}")
                        break
                except ValueError as e:
                    logger.warning(f"재시도 중 검증 오류 발생: {e}")
                    retry_count += 1
                except Exception as e:
                    logger.warning(f"재시도 중 예상치 못한 오류 발생: {e}")
                    retry_count += 1
        except ValueError as e:
            logger.error(f"분석 중 검증 오류: {e}", exc_info=True)
        except Exception as e:
            logger.error(f"분석 중 예상치 못한 오류: {e}", exc_info=True)
        
        if not analysis or len(analysis) == 0:
            logger.error(f"analysis 재생성 실패 (최대 재시도 횟수 초과): {symbol_id}")
        else:
            logger.info(f"분석 완료: 분석 필드 수={len(analysis)}")
        
        return snapshot, analysis
    
    def _create_default_comprehensive_analysis(self, reason: str) -> Dict[str, Any]:
        """기본 종합 분석 결과 생성
        
        Args:
            reason: 기본값을 사용하는 이유
            
        Returns:
            기본 종합 분석 딕셔너리
        """
        return {
            "market_condition": reason,
            "allocation": {ETFSymbols.KODEX_200: 50.0, ETFSymbols.KODEX_INVERSE: 50.0},
            "recommendation": f"{reason}로 인해 기본 비율(50:50)을 권장합니다.",
            "key_factors": [reason],
            "risks": [f"{reason}로 인한 불확실성"]
        }
    
    def make_decision(
        self,
        symbol_id: str,
        timeframe: str,
        limit: int = 200
    ) -> LLMDecisionResult:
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
    ) -> MarketAnalysisResult:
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
        
        # 인버스 ETF 여부 판단
        is_inverse = symbol_id == ETFSymbols.KODEX_INVERSE
        
        # RAG로 관련 플레이북 검색
        playbook_context = self.rag_service.get_context_for_llm(snapshot, max_sections=5)
        playbook_summary = self.rag_service.get_playbook_summary(snapshot)
        
        # 시장 분석 프롬프트 (인버스 ETF 여부 전달)
        system_prompt = get_system_prompt()
        analysis_prompt = build_market_analysis_prompt(snapshot, playbook_context, is_inverse=is_inverse)
        
        # LLM 호출
        analysis_json = self.llm_service.generate_json(
            system_prompt=system_prompt,
            user_prompt=analysis_prompt,
            max_tokens=4096,  # 충분한 토큰 수 확보 (MAX_TOKENS 방지)
            temperature=0.5
        )
        
        # 분석 결과 검증 및 로깅
        if not analysis_json or not isinstance(analysis_json, dict) or len(analysis_json) == 0:
            logger.warning(f"LLM 분석 생성 실패 또는 빈 결과: {symbol_id}, timeframe={timeframe}")
            logger.debug(f"프롬프트 길이: system={len(system_prompt)}, user={len(analysis_prompt)}")
            # 빈 딕셔너리 반환 (호출자가 처리하도록)
            analysis_json = {}
        else:
            logger.info(f"LLM 분석 생성 성공: {symbol_id}, 분석 필드 수={len(analysis_json)}")
        
        return {
            "snapshot": snapshot,
            "playbooks": playbook_summary,
            "analysis": analysis_json
        }
    
    def save_daily_analysis(
        self,
        user_id: int,
        symbol_id: str,
        analysis_result: Dict[str, Any],
        analysis_type: str = "MANUAL"
    ) -> Optional[LLMDecision]:
        """일봉 기준 분석 결과 저장
        
        Args:
            user_id: 사용자 ID
            symbol_id: 종목 코드
            analysis_result: analyze_market() 결과
            analysis_type: 분석 타입 (DAILY_AUTO, MANUAL, COMPREHENSIVE)
        
        Returns:
            저장된 LLMDecision 객체 또는 None (장 마감 후 중복 저장 방지)
        """
        from datetime import datetime, timezone
        
        # 현재 시간 및 장 마감 여부 확인
        now = datetime.now(KST)
        market_closed = is_market_closed(now)
        date_str = now.strftime("%Y-%m-%d")
        
        # 일봉 기준 분석인지 확인 (snapshot의 timeframe 필드 확인)
        snapshot = analysis_result.get("snapshot", {})
        # snapshot에 timeframe이 없을 수 있으므로, analyze_market 호출 시 "1d"를 전달했는지 확인
        # snapshot의 timeframe 필드가 없으면 일봉으로 간주 (기본값)
        timeframe = snapshot.get("timeframe", "1d")
        if timeframe != "1d":
            logger.warning(f"일봉 분석이 아닙니다: timeframe={timeframe}")
            return None
        
        # 같은 날짜의 기존 분석 확인
        existing_decision = self.db.query(LLMDecision).filter(
            LLMDecision.user_id == user_id,
            LLMDecision.symbol_id == symbol_id,
            LLMDecision.timeframe == "1d",
            LLMDecision.date == date_str
        ).first()
        
        # 장 마감 후이고 기존 분석이 있으면 새로 생성하지 않음
        if market_closed and existing_decision:
            logger.info(f"장 마감 후 기존 분석이 존재하여 새로 생성하지 않습니다: {symbol_id}, {date_str}")
            return None
        
        # datetime 객체를 JSON 직렬화 가능한 형식으로 변환
        snapshot_serialized = json_serialize_datetime(analysis_result.get("snapshot", {}))
        playbooks_serialized = json_serialize_datetime(analysis_result.get("playbooks", {}))
        
        # 장중이고 기존 분석이 있으면 업데이트
        if not market_closed and existing_decision:
            logger.info(f"장중 기존 분석 업데이트: {symbol_id}, {date_str}")
            existing_decision.analysis_type = analysis_type
            existing_decision.is_market_closed = market_closed
            existing_decision.snapshot = snapshot_serialized
            existing_decision.playbooks_used = playbooks_serialized
            # analysis 필드를 reasoning에 저장하거나 별도 필드에 저장
            analysis = analysis_result.get("analysis", {})
            if isinstance(analysis, dict):
                # JSON 문자열로 변환
                existing_decision.reasoning = json.dumps(json_serialize_datetime(analysis), ensure_ascii=False)
            self.db.commit()
            self.db.refresh(existing_decision)
            return existing_decision
        
        # 새 분석 생성
        analysis = analysis_result.get("analysis", {})
        reasoning_text = ""
        if isinstance(analysis, dict):
            # JSON 문자열로 변환
            reasoning_text = json.dumps(json_serialize_datetime(analysis), ensure_ascii=False)
        
        decision = LLMDecision(
            user_id=user_id,
            symbol_id=symbol_id,
            timeframe="1d",
            action="ANALYSIS",
            confidence=0.0,  # 분석은 confidence가 없음
            reasoning=reasoning_text,
            analysis_type=analysis_type,
            is_market_closed=market_closed,
            date=date_str,
            snapshot=snapshot_serialized,
            playbooks_used=playbooks_serialized
        )
        
        try:
            self.db.add(decision)
            self.db.commit()
            self.db.refresh(decision)
            
            logger.info(f"일일 분석 저장 완료: {symbol_id}, {date_str}, type={analysis_type}, market_closed={market_closed}")
            return decision
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"데이터베이스 오류로 인한 일일 분석 저장 실패: {symbol_id}, {date_str}: {e}", exc_info=True)
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(f"예상치 못한 오류로 인한 일일 분석 저장 실패: {symbol_id}, {date_str}: {e}", exc_info=True)
            raise
    
    def generate_comprehensive_analysis(
        self,
        symbol1: str = ETFSymbols.KODEX_200,
        symbol2: str = ETFSymbols.KODEX_INVERSE,
        limit: int = 240
    ) -> ComprehensiveAnalysisResult:
        """두 ETF를 종합 분석하여 거래 전략 제시 (3단계 프로세스)
        
        Args:
            symbol1: 첫 번째 종목 코드 (KODEX 200)
            symbol2: 두 번째 종목 코드 (KODEX 인버스)
            limit: 조회할 캔들 개수
        
        Returns:
            {
                "snapshot1": Dict,
                "snapshot2": Dict,
                "analysis1": Dict,
                "analysis2": Dict,
                "comprehensive_analysis": Dict  # 보유 비율 포함
            }
        """
        logger.info(f"[종합 분석 시작] {symbol1} + {symbol2}, limit={limit}")
        
        # ========== 1단계: KODEX 200 상세 분석 ==========
        logger.info(f"[1단계] KODEX 200 ({symbol1}) 상세 분석 시작")
        snapshot1, analysis1 = self._retry_analysis(symbol1, "1d", limit, max_retries=2)
        
        # ========== 2단계: KODEX 200 인버스 상세 분석 ==========
        logger.info(f"[2단계] KODEX 200 인버스 ({symbol2}) 상세 분석 시작")
        snapshot2, analysis2 = self._retry_analysis(symbol2, "1d", limit, max_retries=2)
        
        # ========== 3단계: 종합 분석 생성 (LLM 기반) ==========
        logger.info(f"[3단계] 종합 분석 생성 시작")
        
        # 1단계 또는 2단계가 실패한 경우 처리
        if (not analysis1 or len(analysis1) == 0) and (not analysis2 or len(analysis2) == 0):
            logger.error("[3단계] 두 ETF 분석 모두 실패하여 종합 분석을 생성할 수 없습니다.")
            # 기본값으로 종합 분석 생성
            comprehensive_analysis = {
                "market_condition": "분석 데이터 부족",
                "allocation": {ETFSymbols.KODEX_200: 50.0, ETFSymbols.KODEX_INVERSE: 50.0},
                "recommendation": "두 ETF 분석이 모두 실패하여 기본 비율(50:50)을 권장합니다.",
                "key_factors": ["분석 데이터 부족"],
                "risks": ["분석 실패로 인한 불확실성"]
            }
        else:
            # 종합 분석 프롬프트 생성
            comprehensive_prompt = build_comprehensive_analysis_prompt(
                analysis1=analysis1 if analysis1 else {},
                analysis2=analysis2 if analysis2 else {},
                snapshot1=snapshot1,
                snapshot2=snapshot2
            )
            
            # LLM 호출하여 종합 분석 생성
            system_prompt = get_system_prompt()
            comprehensive_analysis_json = self.llm_service.generate_json(
                system_prompt=system_prompt,
                user_prompt=comprehensive_prompt,
                max_tokens=4096,
                temperature=0.5
            )
            
            if not comprehensive_analysis_json or not isinstance(comprehensive_analysis_json, dict) or len(comprehensive_analysis_json) == 0:
                logger.error("[3단계] 종합 분석 생성 실패")
                comprehensive_analysis = self._create_default_comprehensive_analysis("종합 분석 생성 실패")
            else:
                # allocation 검증 및 정규화
                allocation = comprehensive_analysis_json.get("allocation", {})
                kodex200_ratio = allocation.get(ETFSymbols.KODEX_200, allocation.get("069500", 50.0))
                inverse_ratio = allocation.get(ETFSymbols.KODEX_INVERSE, allocation.get("114800", 50.0))
                
                # 합이 100이 되도록 정규화
                total = kodex200_ratio + inverse_ratio
                if total > 0:
                    kodex200_ratio = round((kodex200_ratio / total) * 100, 1)
                    inverse_ratio = round((inverse_ratio / total) * 100, 1)
                else:
                    kodex200_ratio = 50.0
                    inverse_ratio = 50.0
                
                comprehensive_analysis = {
                    "market_condition": comprehensive_analysis_json.get("market_condition", "분석 데이터 없음"),
                    "allocation": {
                        ETFSymbols.KODEX_200: kodex200_ratio,
                        ETFSymbols.KODEX_INVERSE: inverse_ratio
                    },
                    "recommendation": comprehensive_analysis_json.get("recommendation", "추천 없음"),
                    "key_factors": comprehensive_analysis_json.get("key_factors", []),
                    "risks": comprehensive_analysis_json.get("risks", [])
                }
                logger.info(f"[3단계] 종합 분석 생성 완료: allocation={comprehensive_analysis['allocation']}")
        
        logger.info(f"[종합 분석 완료] {symbol1} + {symbol2}")
        
        return {
            "snapshot1": snapshot1,
            "snapshot2": snapshot2,
            "analysis1": analysis1 if analysis1 else {},
            "analysis2": analysis2 if analysis2 else {},
            "comprehensive_analysis": comprehensive_analysis
        }
    
    def _calculate_allocation(
        self,
        trend1: str,
        trend2: str,
        rsi1: Optional[float],
        rsi2: Optional[float],
        snapshot1: Dict[str, Any],
        snapshot2: Dict[str, Any]
    ) -> Dict[str, float]:
        """ETF 보유 비율 계산
        
        Returns:
            {"symbol1": float, "symbol2": float}  # 비율 (0-100)
        """
        # 기본 비율
        kodex200_ratio = 50.0
        inverse_ratio = 50.0
        
        # 트렌드 기반 조정
        if trend1 == "UPTREND":
            kodex200_ratio = 80.0
            inverse_ratio = 20.0
        elif trend1 == "DOWNTREND":
            kodex200_ratio = 20.0
            inverse_ratio = 80.0
        elif trend1 == "SIDEWAYS":
            # 횡보 시 RSI 기반 조정
            if rsi1 and rsi1 > 60:
                kodex200_ratio = 60.0
                inverse_ratio = 40.0
            elif rsi1 and rsi1 < 40:
                kodex200_ratio = 40.0
                inverse_ratio = 60.0
        
        # Order Block/FVG 상태 확인
        ob1 = snapshot1.get("order_blocks", [])
        fvg1 = snapshot1.get("fvg_zones", [])
        ob2 = snapshot2.get("order_blocks", [])
        fvg2 = snapshot2.get("fvg_zones", [])
        
        # 미채움 FVG가 많으면 해당 ETF 비율 증가
        unfilled_fvg1 = [fvg for fvg in fvg1 if not fvg.get("filled", True)]
        unfilled_fvg2 = [fvg for fvg in fvg2 if not fvg.get("filled", True)]
        
        if len(unfilled_fvg1) > len(unfilled_fvg2):
            kodex200_ratio += 10
            inverse_ratio -= 10
        elif len(unfilled_fvg2) > len(unfilled_fvg1):
            kodex200_ratio -= 10
            inverse_ratio += 10
        
        # 비율 정규화 (0-100 범위)
        kodex200_ratio = max(0, min(100, kodex200_ratio))
        inverse_ratio = max(0, min(100, inverse_ratio))
        
        # 합이 100이 되도록 조정
        total = kodex200_ratio + inverse_ratio
        if total > 0:
            kodex200_ratio = round((kodex200_ratio / total) * 100, 1)
            inverse_ratio = round((inverse_ratio / total) * 100, 1)
        
        return {
            ETFSymbols.KODEX_200: kodex200_ratio,
            ETFSymbols.KODEX_INVERSE: inverse_ratio
        }
    
    def _determine_market_condition(
        self,
        trend1: str,
        trend2: str,
        rsi1: Optional[float],
        rsi2: Optional[float]
    ) -> str:
        """시장 상황 판단"""
        if trend1 == "UPTREND":
            return "상승장"
        elif trend1 == "DOWNTREND":
            return "하락장"
        else:
            return "횡보장"
    
    def _generate_recommendation(
        self,
        trend1: str,
        trend2: str,
        allocation: Dict[str, float]
    ) -> str:
        """종합 추천 생성"""
        kodex200_ratio = allocation.get(ETFSymbols.KODEX_200, allocation.get("069500", 50.0))
        inverse_ratio = allocation.get(ETFSymbols.KODEX_INVERSE, allocation.get("114800", 50.0))
        
        if kodex200_ratio > 70:
            return f"상승 추세가 강하므로 KODEX 200에 {kodex200_ratio}% 비중을 두는 것을 권장합니다."
        elif inverse_ratio > 70:
            return f"하락 추세가 강하므로 KODEX 인버스에 {inverse_ratio}% 비중을 두는 것을 권장합니다."
        else:
            return f"횡보 구간이므로 KODEX 200 {kodex200_ratio}%, 인버스 {inverse_ratio}%로 분산 투자를 권장합니다."
    
    def _extract_key_factors(
        self,
        snapshot1: Dict[str, Any],
        snapshot2: Dict[str, Any],
        analysis1: Dict[str, Any],
        analysis2: Dict[str, Any]
    ) -> List[str]:
        """주요 요인 추출"""
        factors = []
        
        trend1 = snapshot1.get("trend", "")
        trend2 = snapshot2.get("trend", "")
        factors.append(f"KODEX 200 트렌드: {trend1}")
        factors.append(f"인버스 트렌드: {trend2}")
        
        rsi1 = snapshot1.get("rsi")
        rsi2 = snapshot2.get("rsi")
        if rsi1:
            factors.append(f"KODEX 200 RSI: {rsi1:.2f}")
        if rsi2:
            factors.append(f"인버스 RSI: {rsi2:.2f}")
        
        ob1_count = len(snapshot1.get("order_blocks", []))
        fvg1_count = len(snapshot1.get("fvg_zones", []))
        ob2_count = len(snapshot2.get("order_blocks", []))
        fvg2_count = len(snapshot2.get("fvg_zones", []))
        
        factors.append(f"KODEX 200 Order Blocks: {ob1_count}개, FVG: {fvg1_count}개")
        factors.append(f"인버스 Order Blocks: {ob2_count}개, FVG: {fvg2_count}개")
        
        return factors
    
    def _identify_risks(
        self,
        snapshot1: Dict[str, Any],
        snapshot2: Dict[str, Any]
    ) -> List[str]:
        """리스크 식별"""
        risks = []
        
        rsi1 = snapshot1.get("rsi")
        if rsi1 and rsi1 > 70:
            risks.append("KODEX 200 RSI 과매수 구간 - 단기 조정 가능성")
        elif rsi1 and rsi1 < 30:
            risks.append("KODEX 200 RSI 과매도 구간 - 반등 가능성")
        
        trend1 = snapshot1.get("trend", "")
        if trend1 == "SIDEWAYS":
            risks.append("횡보 구간 - 큰 움직임 제한적")
        
        return risks

