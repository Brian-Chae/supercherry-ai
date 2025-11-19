"""기존 캔들 데이터에 기술 지표를 계산하여 저장하는 스크립트

모든 심볼 및 타임프레임의 기존 캔들에 대해 기술 지표를 계산하고 DB에 저장합니다.
"""
import sys
import os

# 프로젝트 루트를 Python 경로에 추가
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from tqdm import tqdm
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.symbol import Symbol
from app.services.candle_service import CandleService
from app.services.technical_indicators import TechnicalIndicators
from app.constants import Timeframe


def calculate_indicators_for_symbol_timeframe(
    db: Session,
    symbol_id: str,
    timeframe: Timeframe
):
    """특정 심볼 및 타임프레임의 캔들에 기술 지표 계산
    
    Args:
        db: 데이터베이스 세션
        symbol_id: 심볼 코드
        timeframe: 타임프레임
    
    Returns:
        tuple: (성공 건수, 실패 건수)
    """
    candle_service = CandleService(db)
    tech_indicators = TechnicalIndicators(db)
    
    # 모든 캔들 조회 (시간순으로 정렬)
    candles, _, _ = candle_service.get_candles(
        symbol_id=symbol_id,
        timeframe=timeframe,
        query_params={"limit": 10000, "order": "asc"}  # 최대 10000개까지
    )
    
    if not candles or len(candles) < 5:
        return 0, 0
    
    # 기술 지표 계산
    indicators_list = tech_indicators.calculate_all_indicators_for_candles(candles)
    
    # 각 캔들에 지표 값 업데이트
    success_count = 0
    failure_count = 0
    
    for candle, indicators in zip(candles, indicators_list):
        try:
            if indicators:
                candle.ema_10 = indicators.get('ema_10')
                candle.ema_20 = indicators.get('ema_20')
                candle.ema_50 = indicators.get('ema_50')
                candle.rsi_14 = indicators.get('rsi_14')
                candle.atr_14 = indicators.get('atr_14')
                candle.macd_line = indicators.get('macd_line')
                candle.macd_signal = indicators.get('macd_signal')
                candle.macd_histogram = indicators.get('macd_histogram')
                candle.bb_upper = indicators.get('bb_upper')
                candle.bb_middle = indicators.get('bb_middle')
                candle.bb_lower = indicators.get('bb_lower')
                success_count += 1
        except Exception as e:
            failure_count += 1
            print(f"Error updating candle {candle.id}: {e}")
    
    # 배치 커밋 (모든 업데이트를 한 번에)
    try:
        db.commit()
        return success_count, failure_count
    except Exception as e:
        db.rollback()
        print(f"Error committing indicators for {symbol_id} {timeframe.value}: {e}")
        return 0, len(candles)


def main():
    """메인 실행 함수"""
    db = SessionLocal()
    
    try:
        # 모든 심볼 조회
        symbols = db.query(Symbol).all()
        
        if not symbols:
            print("No symbols found in database")
            return
        
        print(f"Found {len(symbols)} symbols")
        
        # 지원하는 모든 타임프레임
        timeframes = [
            Timeframe.ONE_MIN,
            Timeframe.FIVE_MIN,
            Timeframe.FIFTEEN_MIN,
            Timeframe.ONE_HOUR,
            Timeframe.ONE_DAY
        ]
        
        total_success = 0
        total_failure = 0
        
        # 심볼 및 타임프레임별로 처리
        for symbol in tqdm(symbols, desc="Symbols"):
            print(f"\nProcessing {symbol.symbol} ({symbol.name})")
            
            for timeframe in timeframes:
                try:
                    success, failure = calculate_indicators_for_symbol_timeframe(
                        db, symbol.symbol, timeframe
                    )
                    total_success += success
                    total_failure += failure
                    
                    if success > 0:
                        print(f"  {timeframe.value}: {success} candles updated")
                    elif failure > 0:
                        print(f"  {timeframe.value}: Failed to update {failure} candles")
                        
                except Exception as e:
                    print(f"  Error processing {timeframe.value}: {e}")
                    continue
        
        print(f"\n" + "="*50)
        print(f"Total: {total_success} candles updated successfully")
        if total_failure > 0:
            print(f"       {total_failure} candles failed")
        print("="*50)
        
    except Exception as e:
        print(f"Error in main: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()

