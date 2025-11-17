"""
KIS API 캔들 데이터 조회 테스트
"""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.database import SessionLocal
from app.models.trading_account import TradingAccount
from app.services.kis_api import KISAPIClient
from app.constants import Timeframe
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

db = SessionLocal()
try:
    trading_account = db.query(TradingAccount).filter(TradingAccount.is_active == True).first()
    if not trading_account:
        print('❌ 활성 거래 계정이 없습니다.')
        exit(1)
    
    print(f'✅ 테스트 계정: {trading_account.account_number}')
    
    kis_client = KISAPIClient(trading_account, db)
    
    # 5분봉으로 테스트 (1분봉보다 안정적)
    print('\n📊 5분봉 캔들 데이터 조회 테스트...')
    try:
        candles = kis_client.get_candles('069500', Timeframe.FIVE_MIN, count=1)
        print(f'✅ 성공: {len(candles)}개 캔들 조회')
        if candles:
            print(f'   첫 번째 캔들: {candles[0]}')
    except Exception as e:
        print(f'❌ 실패: {e}')
        import traceback
        traceback.print_exc()
    
    # 1분봉 테스트
    print('\n📊 1분봉 캔들 데이터 조회 테스트...')
    try:
        candles = kis_client.get_candles('069500', Timeframe.ONE_MIN, count=1)
        print(f'✅ 성공: {len(candles)}개 캔들 조회')
        if candles:
            print(f'   첫 번째 캔들: {candles[0]}')
    except Exception as e:
        print(f'❌ 실패: {e}')
        import traceback
        traceback.print_exc()
        
finally:
    db.close()

