"""배치 데이터 수집기

Timeframe별로 주기적으로 캔들 데이터를 수집하여 DB에 저장합니다.
"""
import logging
from datetime import datetime, timezone
from typing import List
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.symbol import Symbol
from app.models.trading_account import TradingAccount
from app.services.kis_api import KISAPIClient
from app.services.candle_service import CandleService
from app.services.symbol_service import SymbolService
from app.constants import Timeframe, TIMEFRAME_CONFIG
from app.schemas.market import CandleCreate

logger = logging.getLogger(__name__)


class BatchCollector:
    """배치 데이터 수집기"""
    
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.is_running = False
    
    def start(self):
        """스케줄러 시작"""
        if self.is_running:
            logger.warning("Batch collector is already running")
            return
        
        # Timeframe별 스케줄 등록
        self._register_schedules()
        
        self.scheduler.start()
        self.is_running = True
        logger.info("Batch collector started")
    
    def stop(self):
        """스케줄러 중지"""
        if not self.is_running:
            return
        
        self.scheduler.shutdown()
        self.is_running = False
        logger.info("Batch collector stopped")
    
    def _register_schedules(self):
        """Timeframe별 스케줄 등록"""
        # KIS API 분봉 차트 조회 API 수정 완료 (FHKST03010200)
        # 필수 파라미터: FID_ETC_CLS_CODE (분봉 주기), FID_INPUT_HOUR_1 (시간)
        
        # 1분봉: 1분마다 (당일 데이터만 제공됨)
        self.scheduler.add_job(
            self._collect_timeframe,
            IntervalTrigger(minutes=1),
            args=[Timeframe.ONE_MIN],
            id="collect_1m",
            replace_existing=True
        )
        
        # 5분봉: 5분마다
        self.scheduler.add_job(
            self._collect_timeframe,
            IntervalTrigger(minutes=5),
            args=[Timeframe.FIVE_MIN],
            id="collect_5m",
            replace_existing=True
        )
        
        # 15분봉: 15분마다
        self.scheduler.add_job(
            self._collect_timeframe,
            IntervalTrigger(minutes=15),
            args=[Timeframe.FIFTEEN_MIN],
            id="collect_15m",
            replace_existing=True
        )
        
        # 1시간봉: 1시간마다
        self.scheduler.add_job(
            self._collect_timeframe,
            IntervalTrigger(hours=1),
            args=[Timeframe.ONE_HOUR],
            id="collect_1h",
            replace_existing=True
        )
        
        # 일봉: 하루 1회 (장 마감 후 18:00)
        self.scheduler.add_job(
            self._collect_timeframe,
            CronTrigger(hour=18, minute=0),
            args=[Timeframe.ONE_DAY],
            id="collect_1d",
            replace_existing=True
        )
    
    def _collect_timeframe(self, timeframe: Timeframe):
        """특정 timeframe의 캔들 데이터 수집"""
        db = SessionLocal()
        try:
            logger.info(f"Starting collection for timeframe: {timeframe.value}")
            
            # 활성 Symbol 목록 조회
            symbol_service = SymbolService(db)
            symbols = symbol_service.list_symbols(is_active=True)
            
            if not symbols:
                logger.warning("No active symbols found")
                return
            
            # 사용자의 첫 번째 활성 계정 조회 (임시)
            # TODO: 여러 계정 지원 또는 설정 기반 계정 선택
            trading_account = db.query(TradingAccount).filter(
                TradingAccount.is_active == True
            ).first()
            
            if not trading_account:
                logger.warning("No active trading account found")
                return
            
            # 각 Symbol별로 최신 캔들 조회 및 업데이트
            candle_service = CandleService(db)
            kis_client = KISAPIClient(trading_account, db)
            
            for symbol in symbols:
                try:
                    # TEST 심볼은 KIS API에서 조회 불가능하므로 스킵
                    if symbol.symbol.startswith("TEST"):
                        logger.debug(f"Skipping test symbol: {symbol.symbol}")
                        continue
                    
                    # KIS API에서 캔들 조회
                    # 분봉의 경우: 당일의 모든 데이터를 수집하여 누적
                    # 일봉의 경우: 최신 1개만 수집
                    if timeframe in [Timeframe.ONE_MIN, Timeframe.FIVE_MIN, Timeframe.FIFTEEN_MIN, Timeframe.ONE_HOUR]:
                        # 분봉: 당일의 모든 데이터 수집 (장 시간 기준 최대 약 78개 = 390분 / 5분)
                        # 여유있게 200개 요청 (실제로는 당일 데이터만 반환됨)
                        count = 200
                    else:
                        # 일봉: 최신 1개만
                        count = 1
                    
                    candles_data = kis_client.get_candles(
                        symbol=symbol.symbol,
                        timeframe=timeframe,
                        count=count
                    )
                    
                    if not candles_data:
                        logger.warning(f"No candle data for {symbol.symbol} {timeframe.value}")
                        continue
                    
                    # DB에 저장 (각 심볼별로 트랜잭션 분리)
                    saved_count = 0
                    skipped_count = 0
                    
                    for candle_data in candles_data:
                        try:
                            candle_create = CandleCreate(
                                symbol_id=symbol.symbol,
                                timeframe=timeframe,
                                timestamp=candle_data["timestamp"],
                                open=candle_data["open"],
                                high=candle_data["high"],
                                low=candle_data["low"],
                                close=candle_data["close"],
                                volume=candle_data["volume"]
                            )
                            # upsert_candle은 중복 데이터를 자동으로 처리 (같은 symbol_id, timeframe, timestamp면 업데이트)
                            candle_service.upsert_candle(candle_create)
                            saved_count += 1
                        except Exception as candle_error:
                            # 개별 캔들 저장 실패 시 롤백하고 계속 진행
                            db.rollback()
                            logger.warning(
                                f"Failed to save candle for {symbol.symbol} {timeframe.value} "
                                f"at {candle_data.get('timestamp')}: {candle_error}"
                            )
                            skipped_count += 1
                            continue
                    
                    # 트랜잭션 커밋
                    db.commit()
                    
                    logger.info(
                        f"Collected {saved_count} candles for {symbol.symbol} {timeframe.value} "
                        f"(received: {len(candles_data)}, skipped: {skipped_count})"
                    )
                    
                except Exception as e:
                    # 상세한 에러 정보 로깅
                    error_msg = str(e) if str(e) else repr(e)
                    error_type = type(e).__name__
                    
                    # KIS API 빈 응답 에러는 TR_ID 문제일 수 있으므로 경고로 처리
                    if "빈 응답" in error_msg or "TR_ID" in error_msg:
                        logger.warning(
                            f"KIS API TR_ID 문제로 인한 수집 실패 ({symbol.symbol} {timeframe.value}): "
                            f"{error_msg}. 배치 수집기는 계속 실행됩니다."
                        )
                    else:
                        logger.error(
                            f"Error collecting candles for {symbol.symbol} {timeframe.value}: "
                            f"{error_type}: {error_msg}",
                            exc_info=True  # 전체 스택 트레이스 포함
                        )
                    continue
            
            logger.info(f"Completed collection for timeframe: {timeframe.value}")
            
        except Exception as e:
            logger.error(f"Error in batch collection: {e}")
        finally:
            db.close()


# 전역 인스턴스
_batch_collector = None


def get_batch_collector() -> BatchCollector:
    """배치 수집기 인스턴스 가져오기 (싱글톤)"""
    global _batch_collector
    if _batch_collector is None:
        _batch_collector = BatchCollector()
    return _batch_collector

