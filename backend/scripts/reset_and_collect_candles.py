"""캔들 데이터 초기화 및 최근 1주일 데이터 수집 스크립트

1. DB의 모든 캔들 데이터 삭제
2. 최근 1주일 5분봉 데이터를 KIS API에서 수집하여 DB에 저장
"""
import sys
import os
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from sqlalchemy import delete
from app.database import SessionLocal
from app.models.candle import Candle
from app.models.symbol import Symbol
from app.models.trading_account import TradingAccount
from app.services.kis_api import KISAPIClient
from app.services.candle_service import CandleService
from app.services.symbol_service import SymbolService
from app.constants import Timeframe
from app.schemas.market import CandleCreate

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def delete_all_candles(db: Session):
    """DB의 모든 캔들 데이터 삭제"""
    try:
        # 모든 캔들 삭제
        deleted_count = db.query(Candle).delete()
        db.commit()
        logger.info(f"Deleted {deleted_count} candles from database")
        return deleted_count
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete candles: {e}")
        raise


def collect_historical_candles(
    db: Session,
    symbol: str,
    timeframe: Timeframe,
    count: int = 200
):
    """과거 N개의 일봉 데이터 수집
    
    Args:
        db: 데이터베이스 세션
        symbol: 종목 코드
        timeframe: 타임프레임 (일봉만 지원)
        count: 수집할 캔들 개수 (기본값: 200)
    """
    if timeframe != Timeframe.ONE_DAY:
        raise ValueError(f"일봉(1d)만 지원됩니다. 요청된 타임프레임: {timeframe.value}")
    
    # TradingAccount 조회
    trading_account = db.query(TradingAccount).filter(
        TradingAccount.is_active == True
    ).first()
    
    if not trading_account:
        raise ValueError("No active trading account found")
    
    kis_client = KISAPIClient(trading_account, db)
    candle_service = CandleService(db)
    
    logger.info(f"Collecting {timeframe.value} candles for {symbol} (count: {count})")
    
    # 일봉 데이터 수집 (과거 200개)
    # KIS API는 한 번에 최대 약 30개만 반환하므로, 날짜 범위를 작게 나누어 여러 번 호출
    from datetime import timedelta
    import time
    
    all_candles = []
    max_per_request = 30  # KIS API 제한 (추정)
    requested_count = count
    
    # 오늘부터 과거로 날짜 범위를 지정하여 여러 번 호출
    end_date = datetime.now(timezone(timedelta(hours=9)))  # 한국 시간
    days_per_request = 30  # 한 번에 약 30일치 (KIS API 제한 고려)
    
    max_iterations = (requested_count // max_per_request) + 2  # 안전을 위해 여유있게
    iteration = 0
    
    while len(all_candles) < requested_count and iteration < max_iterations:
        iteration += 1
        remaining = requested_count - len(all_candles)
        days_to_collect = min(remaining, days_per_request)
        
        # 시작일 계산 (과거로)
        start_date = end_date - timedelta(days=days_to_collect)
        
        logger.info(f"[{iteration}] Requesting candles from {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')} (요청: {days_to_collect}일)")
        
        candles_data = kis_client.get_candles(
            symbol=symbol,
            timeframe=timeframe,
            count=max_per_request,  # KIS API가 count를 무시할 수 있으므로 max_per_request 사용
            start_date=start_date,
            end_date=end_date
        )
        
        if not candles_data:
            logger.warning(f"No more candle data for {symbol} {timeframe.value}")
            break
        
        logger.info(f"  → KIS API 반환: {len(candles_data)}개")
        
        # 중복 제거 (timestamp 기준)
        existing_timestamps = {c["timestamp"] for c in all_candles}
        new_candles = [c for c in candles_data if c["timestamp"] not in existing_timestamps]
        
        if not new_candles:
            logger.info(f"No new candles found. Total collected: {len(all_candles)}")
            # 더 과거로 이동
            end_date = start_date - timedelta(days=1)
            time.sleep(0.5)  # API 호출 제한 방지
            continue
        
        all_candles.extend(new_candles)
        logger.info(f"  → 새로 수집: {len(new_candles)}개, 누적: {len(all_candles)}개")
        
        # 다음 요청을 위한 end_date 업데이트 (가장 오래된 캔들 이전으로)
        if new_candles:
            oldest_timestamp = min(c["timestamp"] for c in new_candles)
            end_date = oldest_timestamp - timedelta(days=1)
        else:
            break
        
        # API 호출 제한 방지를 위한 짧은 대기
        time.sleep(0.3)
        
        # 더 이상 데이터가 없으면 중단
        if len(candles_data) < max_per_request:
            logger.info(f"KIS API가 요청한 개수보다 적게 반환. Total collected: {len(all_candles)}")
            # 더 과거로 이동 시도
            if len(all_candles) < requested_count:
                end_date = start_date - timedelta(days=1)
                continue
            else:
                break
    
    if not all_candles:
        logger.warning(f"No candle data for {symbol} {timeframe.value}")
        return 0
    
    # 최신순으로 정렬 (timestamp 내림차순)
    all_candles.sort(key=lambda x: x["timestamp"], reverse=True)
    
    logger.info(f"Received {len(all_candles)} candles from KIS API (requested: {count})")
    candles_data = all_candles[:count]  # 요청한 개수만큼만 사용
    
    # DB에 저장
    collected_count = 0
    for candle_data in candles_data:
        try:
            candle_create = CandleCreate(
                symbol_id=symbol,
                timeframe=timeframe,
                timestamp=candle_data["timestamp"],
                open=candle_data["open"],
                high=candle_data["high"],
                low=candle_data["low"],
                close=candle_data["close"],
                volume=candle_data["volume"]
            )
            candle_service.upsert_candle(candle_create)
            collected_count += 1
        except Exception as e:
            logger.warning(f"Failed to save candle at {candle_data.get('timestamp')}: {e}")
            db.rollback()
            continue
    
    db.commit()
    logger.info(f"Collected {collected_count} {timeframe.value} candles for {symbol}")
    return collected_count


def main():
    """메인 함수"""
    db = SessionLocal()
    
    try:
        # 1. 모든 캔들 데이터 삭제
        logger.info("=" * 60)
        logger.info("Step 1: Deleting all candles from database")
        logger.info("=" * 60)
        deleted_count = delete_all_candles(db)
        logger.info(f"✓ Deleted {deleted_count} candles")
        
        # 2. 활성 Symbol 목록 조회
        symbol_service = SymbolService(db)
        symbols = symbol_service.list_symbols(is_active=True)
        
        if not symbols:
            logger.warning("No active symbols found")
            return
        
        logger.info(f"Found {len(symbols)} active symbols")
        
        # 3. 각 Symbol별로 과거 200개 일봉 데이터 수집
        logger.info("=" * 60)
        logger.info("Step 2: Collecting daily candles (200 candles)")
        logger.info("=" * 60)
        
        total_collected = 0
        for symbol in symbols:
            # TEST 심볼은 스킵
            if symbol.symbol.startswith("TEST"):
                logger.debug(f"Skipping test symbol: {symbol.symbol}")
                continue
            
            try:
                logger.info(f"Collecting candles for {symbol.symbol} ({symbol.name})...")
                count = collect_historical_candles(
                    db=db,
                    symbol=symbol.symbol,
                    timeframe=Timeframe.ONE_DAY,
                    count=200
                )
                total_collected += count
                logger.info(f"✓ Collected {count} candles for {symbol.symbol}")
            except Exception as e:
                logger.error(f"✗ Failed to collect candles for {symbol.symbol}: {e}")
                continue
        
        logger.info("=" * 60)
        logger.info(f"Summary: Collected {total_collected} candles total")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"Error in main: {e}", exc_info=True)
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    main()

