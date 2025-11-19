"""일일 분석 스케줄러

매일 설정된 시간에 KODEX 200과 인버스 ETF의 일봉 기준 분석을 자동으로 생성합니다.
"""
import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from typing import Optional
from sqlalchemy.orm import Session
from app.database import get_db_session
from app.services.llm_reasoner import LLMReasoner, is_market_closed
from app.services.system_settings_service import SystemSettingsService
from app.models.user import User
from app.constants import ETFSymbols

logger = logging.getLogger(__name__)


class DailyAnalysisScheduler:
    """일일 분석 스케줄러"""
    
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.is_running = False
        self._register_schedule()
    
    def _register_schedule(self):
        """스케줄 등록"""
        # 매일 설정된 시간에 실행
        # 기본값은 18:00이지만, SystemSettings에서 동적으로 가져옴
        self.scheduler.add_job(
            self._run_daily_analysis,
            CronTrigger(hour=18, minute=0),  # 기본값, 실제로는 동적으로 업데이트됨
            id="daily_analysis",
            replace_existing=True
        )
        logger.info("일일 분석 스케줄 등록 완료 (기본값: 매일 18:00)")
    
    def start(self):
        """스케줄러 시작"""
        if not self.is_running:
            self.scheduler.start()
            self.is_running = True
            logger.info("일일 분석 스케줄러 시작")
            
            # 스케줄 시간 업데이트
            self._update_schedule()
        else:
            logger.warning("일일 분석 스케줄러가 이미 실행 중입니다.")
    
    def stop(self):
        """스케줄러 중지"""
        if self.is_running:
            self.scheduler.shutdown()
            self.is_running = False
            logger.info("일일 분석 스케줄러 중지")
        else:
            logger.warning("일일 분석 스케줄러가 실행 중이 아닙니다.")
    
    def _update_schedule(self):
        """SystemSettings에서 스케줄 시간을 읽어서 업데이트"""
        with get_db_session() as db:
            try:
                settings_service = SystemSettingsService(db)
                hour = settings_service.get_daily_analysis_schedule_hour()
                minute = settings_service.get_daily_analysis_schedule_minute()
                
                # 기존 작업 제거 후 새로 등록
                self.scheduler.remove_job("daily_analysis")
                self.scheduler.add_job(
                    self._run_daily_analysis,
                    CronTrigger(hour=hour, minute=minute),
                    id="daily_analysis",
                    replace_existing=True
                )
                logger.info(f"일일 분석 스케줄 시간 업데이트: {hour:02d}:{minute:02d}")
            except Exception as e:
                logger.error(f"스케줄 시간 업데이트 실패: {e}", exc_info=True)
                raise
    
    def _run_daily_analysis(self):
        """일일 분석 실행"""
        with get_db_session() as db:
            try:
                logger.info("일일 분석 시작")
                
                # 첫 번째 사용자 조회 (임시 - 나중에 모든 사용자 또는 설정 기반으로 변경 가능)
                user = db.query(User).first()
                if not user:
                    logger.warning("사용자를 찾을 수 없어 일일 분석을 건너뜁니다.")
                    return
                
                reasoner = LLMReasoner(db)
                
                # KODEX 200 분석
                logger.info("KODEX 200 분석 시작")
                try:
                    result1 = reasoner.analyze_market(ETFSymbols.KODEX_200, "1d", limit=240)
                    decision1 = reasoner.save_daily_analysis(
                        user_id=user.id,
                        symbol_id=ETFSymbols.KODEX_200,
                        analysis_result=result1,
                        analysis_type="DAILY_AUTO"
                    )
                    if decision1:
                        logger.info(f"KODEX 200 분석 저장 완료: {decision1.id}")
                    else:
                        logger.info("KODEX 200 분석 저장 건너뜀 (장 마감 후 중복 방지)")
                except Exception as e:
                    logger.error(f"KODEX 200 분석 실패: {e}", exc_info=True)
                
                # KODEX 인버스 분석
                logger.info("KODEX 인버스 분석 시작")
                try:
                    result2 = reasoner.analyze_market(ETFSymbols.KODEX_INVERSE, "1d", limit=240)
                    decision2 = reasoner.save_daily_analysis(
                        user_id=user.id,
                        symbol_id=ETFSymbols.KODEX_INVERSE,
                        analysis_result=result2,
                        analysis_type="DAILY_AUTO"
                    )
                    if decision2:
                        logger.info(f"KODEX 인버스 분석 저장 완료: {decision2.id}")
                    else:
                        logger.info("KODEX 인버스 분석 저장 건너뜀 (장 마감 후 중복 방지)")
                except Exception as e:
                    logger.error(f"KODEX 인버스 분석 실패: {e}", exc_info=True)
                
                logger.info("일일 분석 완료")
                
            except Exception as e:
                logger.error(f"일일 분석 실행 중 오류 발생: {e}", exc_info=True)
                # 예외가 발생하면 컨텍스트 매니저가 자동으로 롤백
                raise


# 싱글톤 인스턴스
_daily_analysis_scheduler: Optional[DailyAnalysisScheduler] = None


def get_daily_analysis_scheduler() -> DailyAnalysisScheduler:
    """일일 분석 스케줄러 싱글톤 인스턴스 반환"""
    global _daily_analysis_scheduler
    if _daily_analysis_scheduler is None:
        _daily_analysis_scheduler = DailyAnalysisScheduler()
    return _daily_analysis_scheduler

