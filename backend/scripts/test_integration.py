"""통합 테스트 스크립트 - 실제 기능 동작 확인"""
import sys
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.database import SessionLocal
from app.models.symbol import Symbol
from app.models.candle import Candle
from app.services.symbol_service import SymbolService
from app.services.candle_service import CandleService
from app.schemas.symbol import SymbolCreate
from app.schemas.market import CandleCreate
from app.constants import SymbolType, Timeframe
from datetime import datetime, timezone, timedelta

def test_symbol_service():
    """Symbol 서비스 테스트"""
    print("=" * 50)
    print("Symbol 서비스 테스트")
    print("=" * 50)
    
    db = SessionLocal()
    try:
        service = SymbolService(db)
        
        # Symbol 목록 조회
        symbols = service.list_symbols(is_active=True)
        print(f"✅ 활성 Symbol 개수: {len(symbols)}")
        for symbol in symbols[:5]:  # 최대 5개만 출력
            print(f"   - {symbol.symbol}: {symbol.name} ({symbol.symbol_type.value})")
        
        return True
    except Exception as e:
        print(f"❌ Symbol 서비스 테스트 실패: {e}")
        return False
    finally:
        db.close()


def test_candle_service():
    """Candle 서비스 테스트"""
    print("\n" + "=" * 50)
    print("Candle 서비스 테스트")
    print("=" * 50)
    
    db = SessionLocal()
    try:
        service = CandleService(db)
        
        # 기존 Symbol 확인
        symbol_service = SymbolService(db)
        symbols = symbol_service.list_symbols(is_active=True)
        if not symbols:
            print("⚠️  활성 Symbol이 없습니다. 테스트를 건너뜁니다.")
            return True
        
        test_symbol = symbols[0]
        
        # 캔들 데이터 조회
        candles, total_count, has_more = service.get_candles(
            test_symbol.symbol,
            Timeframe.FIVE_MIN,
            {"limit": 5, "order": "desc"}
        )
        
        print(f"✅ {test_symbol.symbol} ({test_symbol.name}) 캔들 데이터:")
        print(f"   - 조회된 캔들 개수: {len(candles)}")
        print(f"   - 전체 개수: {total_count}")
        
        if candles:
            latest = candles[0]
            print(f"   - 최신 캔들: {latest.timestamp} | Close: {latest.close}")
        
        # 최신 캔들 조회
        latest = service.get_latest_candle(test_symbol.symbol, Timeframe.FIVE_MIN)
        if latest:
            print(f"✅ 최신 캔들 조회 성공: {latest.timestamp} | Close: {latest.close}")
        else:
            print("ℹ️  최신 캔들 데이터가 없습니다.")
        
        return True
    except Exception as e:
        print(f"❌ Candle 서비스 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()


def test_database_connection():
    """데이터베이스 연결 테스트"""
    print("\n" + "=" * 50)
    print("데이터베이스 연결 테스트")
    print("=" * 50)
    
    db = SessionLocal()
    try:
        # 간단한 쿼리 실행
        symbol_count = db.query(Symbol).count()
        candle_count = db.query(Candle).count()
        
        print(f"✅ 데이터베이스 연결 성공")
        print(f"   - Symbol 개수: {symbol_count}")
        print(f"   - Candle 개수: {candle_count}")
        
        return True
    except Exception as e:
        print(f"❌ 데이터베이스 연결 실패: {e}")
        return False
    finally:
        db.close()


def main():
    """메인 테스트 실행"""
    print("\n" + "=" * 50)
    print("Supercherry-AI 통합 테스트")
    print("=" * 50)
    
    results = []
    
    # 데이터베이스 연결 테스트
    results.append(("데이터베이스 연결", test_database_connection()))
    
    # Symbol 서비스 테스트
    results.append(("Symbol 서비스", test_symbol_service()))
    
    # Candle 서비스 테스트
    results.append(("Candle 서비스", test_candle_service()))
    
    # 결과 요약
    print("\n" + "=" * 50)
    print("테스트 결과 요약")
    print("=" * 50)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")
    
    print(f"\n총 {total}개 테스트 중 {passed}개 통과 ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("\n🎉 모든 테스트 통과!")
        return 0
    else:
        print(f"\n⚠️  {total - passed}개 테스트 실패")
        return 1


if __name__ == "__main__":
    sys.exit(main())

