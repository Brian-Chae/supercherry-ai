"""Week 2 통합 테스트 - 실제 데이터로 테스트"""
import sys
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.database import SessionLocal
from app.services.technical_indicators import TechnicalIndicators
from app.services.market_structure import MarketStructure
from app.constants import Timeframe

def test_technical_indicators_real_data():
    """실제 데이터로 기술 지표 계산 테스트"""
    print("=" * 60)
    print("기술 지표 계산 테스트 (실제 데이터)")
    print("=" * 60)
    
    db = SessionLocal()
    try:
        ti = TechnicalIndicators(db)
        
        # 실제 Symbol 사용 (069500: KODEX 200)
        symbol_id = "069500"
        
        print(f"\n📊 Symbol: {symbol_id} (KODEX 200)")
        print(f"   Timeframe: 5분봉")
        
        # 모든 지표 계산
        indicators = ti.calculate_all_indicators(
            symbol_id,
            Timeframe.FIVE_MIN,
            rsi_period=14,
            ema_period=20,
            atr_period=14,
            limit=200
        )
        
        print(f"\n✅ 기술 지표 계산 결과:")
        print(f"   - 현재가: {indicators['current_price']:.2f}")
        
        if indicators['rsi']:
            rsi_status = "과매수" if indicators['rsi'] > 70 else ("과매도" if indicators['rsi'] < 30 else "정상")
            print(f"   - RSI (14): {indicators['rsi']:.2f} ({rsi_status})")
        else:
            print(f"   - RSI (14): 데이터 부족")
        
        if indicators['ema']:
            price_vs_ema = ((indicators['current_price'] - indicators['ema']) / indicators['ema']) * 100
            print(f"   - EMA (20): {indicators['ema']:.2f}")
            print(f"   - 가격 vs EMA: {price_vs_ema:+.2f}%")
        else:
            print(f"   - EMA (20): 데이터 부족")
        
        if indicators['atr']:
            print(f"   - ATR (14): {indicators['atr']:.2f}")
        else:
            print(f"   - ATR (14): 데이터 부족")
        
        return True
    except Exception as e:
        print(f"❌ 기술 지표 계산 실패: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()


def test_market_structure_real_data():
    """실제 데이터로 시장 구조 분석 테스트"""
    print("\n" + "=" * 60)
    print("시장 구조 분석 테스트 (실제 데이터)")
    print("=" * 60)
    
    db = SessionLocal()
    try:
        ms = MarketStructure(db)
        
        # 실제 Symbol 사용
        symbol_id = "069500"
        
        print(f"\n📊 Symbol: {symbol_id} (KODEX 200)")
        print(f"   Timeframe: 5분봉")
        
        # 트렌드 식별
        trend = ms.identify_trend(symbol_id, Timeframe.FIVE_MIN, limit=200)
        
        print(f"\n✅ 트렌드 분석:")
        print(f"   - 트렌드: {trend['trend']}")
        print(f"   - Higher Highs: {trend['higher_highs']}")
        print(f"   - Higher Lows: {trend['higher_lows']}")
        print(f"   - Lower Highs: {trend['lower_highs']}")
        print(f"   - Lower Lows: {trend['lower_lows']}")
        print(f"   - 스윙 포인트: {len(trend['swing_points'])}개")
        
        if trend['swing_points']:
            print(f"\n   최근 스윙 포인트:")
            for sp in trend['swing_points'][-3:]:
                print(f"     - {sp['type']}: {sp['price']:.2f} at {sp['timestamp']}")
        
        # 지지/저항선
        sr = ms.find_support_resistance(symbol_id, Timeframe.FIVE_MIN, limit=200)
        
        print(f"\n✅ 지지/저항선:")
        print(f"   - 지지선: {len(sr['support'])}개")
        if sr['support']:
            for level in sr['support'][:3]:
                print(f"     {level:.2f}")
        
        print(f"   - 저항선: {len(sr['resistance'])}개")
        if sr['resistance']:
            for level in sr['resistance'][:3]:
                print(f"     {level:.2f}")
        
        # Order Blocks
        ob = ms.identify_order_blocks(symbol_id, Timeframe.FIVE_MIN, limit=200)
        
        print(f"\n✅ Order Blocks: {len(ob)}개")
        if ob:
            for block in ob[:3]:
                print(f"   - {block['type']} OB: {block['low']:.2f} - {block['high']:.2f}")
        
        # FVG Zones
        fvg = ms.identify_fvg_zones(symbol_id, Timeframe.FIVE_MIN, limit=200)
        
        print(f"\n✅ FVG Zones: {len(fvg)}개")
        if fvg:
            for zone in fvg[:3]:
                filled_str = "채워짐" if zone['filled'] else "미채움"
                print(f"   - {zone['type']} FVG: {zone['low']:.2f} - {zone['high']:.2f} ({filled_str})")
        
        return True
    except Exception as e:
        print(f"❌ 시장 구조 분석 실패: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()


def main():
    """메인 테스트 실행"""
    print("\n" + "=" * 60)
    print("Week 2 통합 테스트 - 실제 데이터")
    print("=" * 60)
    
    results = []
    
    # 기술 지표 계산 테스트
    results.append(("기술 지표 계산", test_technical_indicators_real_data()))
    
    # 시장 구조 분석 테스트
    results.append(("시장 구조 분석", test_market_structure_real_data()))
    
    # 결과 요약
    print("\n" + "=" * 60)
    print("테스트 결과 요약")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")
    
    print(f"\n총 {total}개 테스트 중 {passed}개 통과 ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("\n🎉 Week 2 모든 테스트 통과!")
        return 0
    else:
        print(f"\n⚠️  {total - passed}개 테스트 실패")
        return 1


if __name__ == "__main__":
    sys.exit(main())

