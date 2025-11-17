"""
LLM 파이프라인 통합 테스트

1. LLMService 테스트 (Gemini API 호출)
2. RAG 서비스 테스트 (플레이북 검색)
3. LLMReasoner 테스트 (Market Snapshot 기반 판단)
4. API 엔드포인트 테스트
"""
import sys
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.database import SessionLocal
from app.services.llm_service import LLMService
from app.services.rag_service import RAGService
from app.services.snapshot_generator import SnapshotGenerator
from app.services.llm_reasoner import LLMReasoner
from app.constants import Timeframe
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_llm_service(db):
    """LLMService 기본 테스트"""
    print("\n" + "=" * 60)
    print("1. LLMService 테스트")
    print("=" * 60)
    
    llm = LLMService(db=db)
    
    if not llm.model:
        print("❌ LLM 모델이 초기화되지 않았습니다.")
        print("   💡 Gemini API Key가 설정되어 있는지 확인하세요.")
        return False
    
    print(f"✅ LLM 모델 초기화 성공: {llm._model_name}")
    
    # 간단한 텍스트 생성 테스트
    print("\n📝 간단한 텍스트 생성 테스트...")
    response = llm.generate(
        system_prompt="당신은 친절한 AI 어시스턴트입니다.",
        user_prompt="안녕하세요. 간단히 인사만 해주세요.",
        max_tokens=100,
        temperature=0.7
    )
    
    if response:
        print(f"✅ 응답 생성 성공: {response[:100]}...")
        return True
    else:
        print("❌ 응답 생성 실패")
        return False


def test_rag_service(db):
    """RAG 서비스 테스트"""
    print("\n" + "=" * 60)
    print("2. RAG 서비스 테스트")
    print("=" * 60)
    
    try:
        # Market Snapshot 생성
        generator = SnapshotGenerator(db)
        snapshot = generator.generate_snapshot('069500', Timeframe.FIVE_MIN, limit=200)
        
        print(f"✅ Market Snapshot 생성 성공")
        print(f"   Symbol: {snapshot['symbol']}")
        print(f"   Trend: {snapshot['trend']}")
        print(f"   RSI: {snapshot.get('rsi', 'N/A')}")
        
        # RAG 서비스 테스트
        rag = RAGService()
        playbooks = rag.retrieve_relevant_playbooks(snapshot, limit=3)
        
        print(f"\n📚 플레이북 검색 결과: {len(playbooks)}개")
        if playbooks:
            for i, pb in enumerate(playbooks, 1):
                title = pb.get('metadata', {}).get('section_title', 'Unknown')
                score = pb['score']
                print(f"   {i}. {title} (신뢰도: {score:.2f})")
            return True
        else:
            print("   ⚠️  플레이북을 찾을 수 없습니다 (Qdrant가 실행되지 않았을 수 있음)")
            print("   💡 Qdrant 실행: docker run -p 6333:6333 qdrant/qdrant")
            return False  # Qdrant 없이도 계속 진행
            
    except Exception as e:
        print(f"❌ RAG 서비스 테스트 실패: {e}")
        return False


def test_llm_reasoner_analysis(db):
    """LLMReasoner 시장 분석 테스트"""
    print("\n" + "=" * 60)
    print("3. LLMReasoner 시장 분석 테스트")
    print("=" * 60)
    
    try:
        reasoner = LLMReasoner(db)
        
        print("📊 시장 분석 생성 중...")
        result = reasoner.analyze_market(
            symbol_id='069500',
            timeframe='5m',
            limit=200
        )
        
        print("✅ 시장 분석 생성 성공")
        print(f"\n📋 분석 결과:")
        
        if result.get('analysis'):
            analysis = result['analysis']
            print(f"   시장 상황: {analysis.get('market_condition', 'N/A')[:100]}...")
            print(f"   추세 분석: {analysis.get('trend_analysis', 'N/A')[:100]}...")
            
            opportunities = analysis.get('opportunities', [])
            if opportunities:
                print(f"\n   거래 기회:")
                for opp in opportunities[:3]:
                    print(f"     - {opp}")
            
            risks = analysis.get('risks', [])
            if risks:
                print(f"\n   리스크:")
                for risk in risks[:3]:
                    print(f"     - {risk}")
        else:
            print("   ⚠️  분석 결과가 없습니다 (LLM 응답 실패 가능)")
        
        return True
        
    except Exception as e:
        print(f"❌ LLMReasoner 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_llm_reasoner_decision(db):
    """LLMReasoner 거래 결정 테스트"""
    print("\n" + "=" * 60)
    print("4. LLMReasoner 거래 결정 테스트")
    print("=" * 60)
    
    try:
        reasoner = LLMReasoner(db)
        
        print("🤔 거래 결정 생성 중...")
        result = reasoner.make_decision(
            symbol_id='069500',
            timeframe='5m',
            limit=200
        )
        
        print("✅ 거래 결정 생성 성공")
        
        decision = result.get('decision', {})
        print(f"\n📋 결정 결과:")
        print(f"   Action: {decision.get('action', 'N/A')}")
        print(f"   Confidence: {decision.get('confidence', 0):.2f}")
        print(f"   Reasoning: {decision.get('reasoning', 'N/A')[:150]}...")
        
        if decision.get('entry_price'):
            print(f"\n   거래 정보:")
            print(f"     Entry: {decision.get('entry_price')}")
            print(f"     Stop Loss: {decision.get('stop_loss', 'N/A')}")
            print(f"     Take Profit: {decision.get('take_profit', 'N/A')}")
            print(f"     Position Size: {decision.get('position_size_percent', 'N/A')}%")
            print(f"     Risk:Reward: {decision.get('risk_reward_ratio', 'N/A')}")
        
        key_factors = decision.get('key_factors', [])
        if key_factors:
            print(f"\n   주요 고려사항:")
            for factor in key_factors[:3]:
                print(f"     - {factor}")
        
        warnings = decision.get('warnings', [])
        if warnings:
            print(f"\n   ⚠️  주의사항:")
            for warning in warnings[:3]:
                print(f"     - {warning}")
        
        return True
        
    except Exception as e:
        print(f"❌ 거래 결정 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """전체 테스트 실행"""
    print("=" * 60)
    print("LLM 파이프라인 통합 테스트")
    print("=" * 60)
    
    db = SessionLocal()
    results = []
    
    try:
        # 1. LLMService 테스트
        results.append(("LLMService", test_llm_service(db)))
        
        # 2. RAG 서비스 테스트 (Qdrant 없어도 계속 진행)
        results.append(("RAG Service", test_rag_service(db)))
        
        # 3. LLMReasoner 시장 분석 테스트
        results.append(("LLMReasoner Analysis", test_llm_reasoner_analysis(db)))
        
        # 4. LLMReasoner 거래 결정 테스트
        results.append(("LLMReasoner Decision", test_llm_reasoner_decision(db)))
        
    finally:
        db.close()
    
    # 결과 요약
    print("\n" + "=" * 60)
    print("테스트 결과 요약")
    print("=" * 60)
    
    for name, success in results:
        status = "✅ 통과" if success else "❌ 실패"
        print(f"{name}: {status}")
    
    total = len(results)
    passed = sum(1 for _, success in results if success)
    
    print(f"\n총 {total}개 테스트 중 {passed}개 통과")
    
    if passed == total:
        print("🎉 모든 테스트 통과!")
    elif passed > 0:
        print("⚠️  일부 테스트 실패 (Qdrant 미실행 또는 API Key 문제 가능)")
    else:
        print("❌ 모든 테스트 실패")


if __name__ == "__main__":
    main()

