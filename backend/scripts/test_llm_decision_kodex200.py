"""
KODEX200 ETF에 대한 LLM 매수/매도 의견 테스트
"""
import sys
from pathlib import Path
import json
from datetime import datetime

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.database import SessionLocal
from app.services.llm_reasoner import LLMReasoner
from app.constants import Timeframe
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def format_decision(decision_data):
    """거래 결정 결과를 보기 좋게 포맷팅"""
    print("\n" + "=" * 70)
    print("🤖 LLM 거래 결정 결과")
    print("=" * 70)
    
    snapshot = decision_data.get('snapshot', {})
    decision = decision_data.get('decision', {})
    playbooks = decision_data.get('playbooks', {})
    
    # 기본 정보
    print(f"\n📊 종목: {snapshot.get('symbol', 'N/A')} (KODEX200)")
    print(f"📅 타임프레임: {snapshot.get('timeframe', 'N/A')}")
    print(f"💰 현재가: {snapshot.get('price', 0):,.2f}원")
    print(f"📈 트렌드: {snapshot.get('trend', 'N/A')}")
    
    # 기술 지표
    print(f"\n📊 기술 지표:")
    if snapshot.get('rsi'):
        rsi = snapshot['rsi']
        rsi_status = "과매수" if rsi > 70 else "과매도" if rsi < 30 else "정상"
        print(f"   RSI: {rsi:.2f} ({rsi_status})")
    if snapshot.get('ema'):
        print(f"   EMA(20): {snapshot['ema']:,.2f}원")
    if snapshot.get('atr'):
        print(f"   ATR(14): {snapshot['atr']:,.2f}원")
    
    # 시장 구조
    market_structure = snapshot.get('market_structure', {})
    print(f"\n🏗️  시장 구조:")
    print(f"   Higher Highs: {market_structure.get('higher_highs', 0)}개")
    print(f"   Higher Lows: {market_structure.get('higher_lows', 0)}개")
    print(f"   Lower Highs: {market_structure.get('lower_highs', 0)}개")
    print(f"   Lower Lows: {market_structure.get('lower_lows', 0)}개")
    
    # 지지/저항선
    support = snapshot.get('support', [])
    resistance = snapshot.get('resistance', [])
    if support:
        print(f"\n📉 주요 지지선: {', '.join([f'{s:,.0f}' for s in support[:3]])}원")
    if resistance:
        print(f"📈 주요 저항선: {', '.join([f'{r:,.0f}' for r in resistance[:3]])}원")
    
    # LLM 결정
    print("\n" + "=" * 70)
    print("🎯 LLM 거래 결정")
    print("=" * 70)
    
    action = decision.get('action', 'N/A')
    confidence = decision.get('confidence', 0)
    
    # Action에 따른 이모지
    action_emoji = {
        'BUY': '🟢',
        'SELL': '🔴',
        'FLAT': '⚪'
    }
    
    print(f"\n{action_emoji.get(action, '❓')} 결정: {action}")
    print(f"📊 신뢰도: {confidence:.1%}")
    
    # Reasoning
    reasoning = decision.get('reasoning', '')
    if reasoning:
        print(f"\n💭 판단 근거:")
        # 긴 텍스트는 줄바꿈 처리
        words = reasoning.split()
        lines = []
        current_line = ""
        for word in words:
            if len(current_line + word) < 70:
                current_line += word + " "
            else:
                lines.append(current_line.strip())
                current_line = word + " "
        if current_line:
            lines.append(current_line.strip())
        
        for line in lines:
            print(f"   {line}")
    
    # 거래 정보
    if decision.get('entry_price') or decision.get('stop_loss') or decision.get('take_profit'):
        print(f"\n💰 거래 정보:")
        if decision.get('entry_price'):
            print(f"   진입가: {decision['entry_price']:,.2f}원")
        if decision.get('stop_loss'):
            print(f"   손절가: {decision['stop_loss']:,.2f}원")
        if decision.get('take_profit'):
            print(f"   익절가: {decision['take_profit']:,.2f}원")
        if decision.get('position_size_percent'):
            print(f"   포지션 크기: {decision['position_size_percent']}%")
        if decision.get('risk_reward_ratio'):
            print(f"   Risk:Reward: 1:{decision['risk_reward_ratio']:.2f}")
    
    # 주요 고려사항
    key_factors = decision.get('key_factors', [])
    if key_factors:
        print(f"\n🔑 주요 고려사항:")
        for factor in key_factors[:5]:
            print(f"   • {factor}")
    
    # 주의사항
    warnings = decision.get('warnings', [])
    if warnings:
        print(f"\n⚠️  주의사항:")
        for warning in warnings[:5]:
            print(f"   • {warning}")
    
    # 플레이북 정보
    if playbooks.get('count', 0) > 0:
        print(f"\n📚 참고된 플레이북: {playbooks['count']}개")
        for i, pb in enumerate(playbooks.get('playbooks', [])[:3], 1):
            print(f"   {i}. {pb.get('title', 'Unknown')} (신뢰도: {pb.get('score', 0):.2f})")
    
    print("\n" + "=" * 70)


def main():
    """KODEX200 ETF에 대한 LLM 의견 생성"""
    print("=" * 70)
    print("KODEX200 ETF LLM 거래 의견 생성")
    print("=" * 70)
    print(f"\n⏰ 시작 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    db = SessionLocal()
    try:
        reasoner = LLMReasoner(db)
        
        print("\n🔄 Market Snapshot 생성 중...")
        print("🔄 LLM 분석 중...")
        print("   (이 작업은 몇 초 정도 소요될 수 있습니다)\n")
        
        # LLM 거래 결정 생성
        result = reasoner.make_decision(
            symbol_id='069500',  # KODEX200
            timeframe='5m',      # 5분봉
            limit=200
        )
        
        # 결과 포맷팅 및 출력
        format_decision(result)
        
        print(f"\n✅ 완료 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # JSON으로도 저장 (선택적)
        output_file = project_root / "scripts" / f"llm_decision_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2, default=str)
        print(f"\n💾 상세 결과가 저장되었습니다: {output_file.name}")
        
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    main()

