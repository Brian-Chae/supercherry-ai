"""LLM 프롬프트 엔지니어링

트레이딩 의사결정을 위한 프롬프트 템플릿을 정의합니다.
"""
from typing import Dict, Any


def get_system_prompt() -> str:
    """시스템 프롬프트 반환"""
    return """당신은 금융 시장 데이터 분석 시스템입니다. 제공된 시장 데이터를 분석하여 
객관적인 시장 상황 정보를 제공합니다. 

역할:
- 시장 데이터를 분석하여 패턴과 트렌드를 파악합니다
- 기술적 지표와 시장 구조를 종합적으로 평가합니다
- 데이터 기반의 객관적인 분석 결과를 제공합니다

응답 형식:
- 반드시 유효한 JSON 형식으로만 응답합니다
- JSON 문법을 정확히 준수하세요 (쉼표, 따옴표, 중괄호 등)
- 추가 설명이나 마크다운 코드 블록은 포함하지 않습니다
- JSON 객체는 반드시 중괄호로 시작하고 끝나야 합니다
- 모든 문자열은 반드시 큰따옴표로 감싸야 합니다
- 마지막 속성 뒤에는 쉼표를 붙이지 마세요"""


def build_trading_decision_prompt(
    snapshot: Dict[str, Any],
    playbook_context: str
) -> str:
    """거래 결정 프롬프트 생성
    
    Args:
        snapshot: Market Snapshot 데이터
        playbook_context: RAG로 검색된 플레이북 컨텍스트
    
    Returns:
        완성된 프롬프트 문자열
    """
    # 스냅샷 요약 생성
    snapshot_summary = f"""
## 시장 스냅샷

**종목**: {snapshot.get('symbol', 'N/A')}
**타임프레임**: {snapshot.get('timeframe', 'N/A')}
**현재가**: {snapshot.get('price', 0):.2f}
**트렌드**: {snapshot.get('trend', 'UNKNOWN')}

### 기술 지표
- **RSI**: {snapshot.get('rsi', 'N/A')}
- **EMA (20)**: {snapshot.get('ema', 'N/A')}
- **ATR (14)**: {snapshot.get('atr', 'N/A')}

### 시장 구조
- **Higher Highs**: {snapshot.get('market_structure', {}).get('higher_highs', 0)}개
- **Higher Lows**: {snapshot.get('market_structure', {}).get('higher_lows', 0)}개
- **Lower Highs**: {snapshot.get('market_structure', {}).get('lower_highs', 0)}개
- **Lower Lows**: {snapshot.get('market_structure', {}).get('lower_lows', 0)}개

### 지지/저항선
- **지지선**: {snapshot.get('support', [])}
- **저항선**: {snapshot.get('resistance', [])}

### Order Blocks
- **개수**: {len(snapshot.get('order_blocks', []))}개

### Fair Value Gaps
- **개수**: {len(snapshot.get('fvg_zones', []))}개

### 요약
{snapshot.get('notes', 'N/A')}
"""
    
    prompt = f"""시장 데이터 분석:

{snapshot_summary}

위 데이터를 분석하여 다음 JSON 형식으로 응답:

{{"action": "BUY", "confidence": 0.75, "reasoning": "분석", "entry_price": 112.50, "stop_loss": 110.00, "take_profit": 115.00, "position_size_percent": 20, "risk_reward_ratio": 1.5, "key_factors": [], "warnings": []}}

action은 "BUY", "SELL", "FLAT" 중 하나입니다."""
    
    return prompt


def build_market_analysis_prompt(
    snapshot: Dict[str, Any],
    playbook_context: str,
    is_inverse: bool = False
) -> str:
    """시장 분석 프롬프트 생성 (의사결정 없이 분석만)
    
    Args:
        snapshot: Market Snapshot 데이터
        playbook_context: RAG로 검색된 플레이북 컨텍스트
        is_inverse: 인버스 ETF 여부 (기본값: False)
    
    Returns:
        완성된 프롬프트 문자열
    """
    # Order Block 상세 정보 생성
    order_blocks = snapshot.get('order_blocks', [])
    order_blocks_detail = []
    for ob in order_blocks[:5]:  # 최대 5개만 상세 표시
        ob_type = ob.get('type', 'UNKNOWN')
        ob_high = ob.get('high', 0)
        ob_low = ob.get('low', 0)
        filled = ob.get('filled', False)
        fill_ratio = ob.get('fill_ratio', 0) if 'fill_ratio' in ob else (1.0 if filled else 0.0)
        timestamp = ob.get('timestamp', 'N/A')
        order_blocks_detail.append(
            f"  - {ob_type} Order Block: {ob_low:.2f} ~ {ob_high:.2f}원, "
            f"채움 여부: {'채움' if filled else '미채움'}, "
            f"채움 비율: {fill_ratio*100:.1f}%, 시간: {timestamp}"
        )
    
    # FVG 상세 정보 생성
    fvg_zones = snapshot.get('fvg_zones', [])
    fvg_detail = []
    for fvg in fvg_zones[:5]:  # 최대 5개만 상세 표시
        fvg_type = fvg.get('type', 'UNKNOWN')
        fvg_high = fvg.get('high', 0)
        fvg_low = fvg.get('low', 0)
        filled = fvg.get('filled', False)
        fill_ratio = fvg.get('fill_ratio', 0)
        timestamp = fvg.get('timestamp', 'N/A')
        fvg_detail.append(
            f"  - {fvg_type} FVG: {fvg_low:.2f} ~ {fvg_high:.2f}원, "
            f"채움 여부: {'채움' if filled else '미채움'}, "
            f"채움 비율: {fill_ratio*100:.1f}%, 시간: {timestamp}"
        )
    
    # 인버스 ETF 특성 설명
    inverse_note = ""
    if is_inverse:
        inverse_note = """
**중요: 이 ETF는 인버스 ETF입니다.**
- 인버스 ETF는 기존 지수와 반대 방향으로 움직입니다
- 일반 시장이 하락할 때 인버스 ETF는 상승합니다
- 따라서 하락 추세나 RSI 과매수 구간에서 인버스 ETF 매수가 유리할 수 있습니다
- 상승 추세나 RSI 과매도 구간에서는 인버스 ETF가 불리할 수 있습니다
- 거래 전략 수립 시 이 특성을 반드시 고려해야 합니다
"""
    
    snapshot_summary = f"""
## 시장 스냅샷

**종목**: {snapshot.get('symbol', 'N/A')}
**타임프레임**: {snapshot.get('timeframe', 'N/A')}
**현재가**: {snapshot.get('price', 0):.2f}
**트렌드**: {snapshot.get('trend', 'UNKNOWN')}
{inverse_note}
### 기술 지표
- **RSI**: {snapshot.get('rsi', 'N/A')}
- **EMA (20)**: {snapshot.get('ema', 'N/A')}
- **ATR (14)**: {snapshot.get('atr', 'N/A')}

### 시장 구조
- **Higher Highs**: {snapshot.get('market_structure', {}).get('higher_highs', 0)}개
- **Higher Lows**: {snapshot.get('market_structure', {}).get('higher_lows', 0)}개
- **Lower Highs**: {snapshot.get('market_structure', {}).get('lower_highs', 0)}개
- **Lower Lows**: {snapshot.get('market_structure', {}).get('lower_lows', 0)}개

### 지지/저항선
- **지지선**: {snapshot.get('support', [])}
- **저항선**: {snapshot.get('resistance', [])}

### Order Blocks (상세)
{chr(10).join(order_blocks_detail) if order_blocks_detail else '  - 없음'}
- **총 개수**: {len(order_blocks)}개 (상승: {len([ob for ob in order_blocks if ob.get('type') == 'BULLISH'])}개, 하락: {len([ob for ob in order_blocks if ob.get('type') == 'BEARISH'])}개)

### Fair Value Gaps (상세)
{chr(10).join(fvg_detail) if fvg_detail else '  - 없음'}
- **총 개수**: {len(fvg_zones)}개 (상승: {len([fvg for fvg in fvg_zones if fvg.get('type') == 'BULLISH'])}개, 하락: {len([fvg for fvg in fvg_zones if fvg.get('type') == 'BEARISH'])}개)
- **미채움 FVG**: {len([fvg for fvg in fvg_zones if not fvg.get('filled', True)])}개

### 요약
{snapshot.get('notes', 'N/A')}
"""
    
    # 인버스 ETF에 대한 추가 지시사항
    inverse_instruction = ""
    if is_inverse:
        inverse_instruction = """
**인버스 ETF 분석 시 주의사항:**
- 거래 기회(opportunities)에서 인버스 ETF 특성을 반드시 고려하세요
- 하락 추세나 RSI 과매수 구간은 인버스 ETF 매수 기회일 수 있습니다
- 상승 추세나 RSI 과매도 구간은 인버스 ETF 매도 기회일 수 있습니다
- 종합 추천(recommendation)에서 인버스 ETF의 특성을 명확히 설명하세요
"""
    
    prompt = f"""다음 시장 스냅샷과 트레이딩 플레이북을 분석하여 시장 상황을 상세히 설명해주세요.

{snapshot_summary}

{playbook_context}
{inverse_instruction}
## 요구사항

위 정보를 종합하여 다음 JSON 형식으로 응답해주세요:

```json
{{
  "market_condition": "현재 시장 상황에 대한 상세한 요약 (현재가, 트렌드, RSI, EMA 위치 등을 종합적으로 설명)",
  "trend_analysis": "추세 분석 (HH/HL/LH/LL 패턴, 시장 구조, 추세 강도 등을 상세히 분석)",
  "key_levels": {{
    "support": "주요 지지선 분석 (지지선 위치, 강도, Order Block/FVG와의 관계 등)",
    "resistance": "주요 저항선 분석 (저항선 위치, 강도, Order Block/FVG와의 관계 등)"
  }},
  "opportunities": [
    "구체적인 거래 기회 1 (진입가, 목표가, 손절가, R/R 비율 포함)",
    "구체적인 거래 기회 2 (Order Block/FVG 기반 전략 상세 설명)",
    "추가 거래 기회 (트렌드, RSI, 지지/저항선 기반 전략)"
  ],
  "risks": [
    "주요 리스크 1 (구체적인 위험 요인과 대응 방안)",
    "주요 리스크 2 (시장 구조, 기술적 지표 기반 리스크)"
  ],
  "recommendation": "종합 추천 사항 (현재 시장 상황에 대한 최종 판단과 거래 전략 권장사항을 상세히 설명)"
}}
```

**중요:**
- 각 필드는 최소 2-3문장 이상으로 상세히 작성하세요
- 거래 기회는 구체적인 가격 레벨과 전략을 포함하세요
- 인버스 ETF인 경우 그 특성을 반드시 반영하세요
- JSON 형식으로만 응답하고, 추가 설명이나 마크다운 코드 블록은 포함하지 마세요
- JSON 문법을 정확히 준수하세요 (모든 속성은 쉼표로 구분, 마지막 속성 뒤에는 쉼표 없음)
- 모든 문자열은 큰따옴표로 감싸고, 숫자는 따옴표 없이 작성하세요"""
    
    return prompt


def build_comprehensive_analysis_prompt(
    analysis1: Dict[str, Any],
    analysis2: Dict[str, Any],
    snapshot1: Dict[str, Any],
    snapshot2: Dict[str, Any]
) -> str:
    """종합 분석 프롬프트 생성 (두 ETF 분석 결과를 기반으로)
    
    Args:
        analysis1: KODEX 200 상세 분석 결과
        analysis2: KODEX 200 인버스 상세 분석 결과
        snapshot1: KODEX 200 스냅샷 데이터
        snapshot2: KODEX 200 인버스 스냅샷 데이터
    
    Returns:
        완성된 프롬프트 문자열
    """
    # KODEX 200 분석 요약
    kodex200_summary = f"""
## KODEX 200 (069500) 분석 결과

### 기본 정보
- **현재가**: {snapshot1.get('price', 0):.2f}원
- **트렌드**: {snapshot1.get('trend', 'UNKNOWN')}
- **RSI**: {snapshot1.get('rsi', 'N/A')}
- **EMA (20)**: {snapshot1.get('ema', 'N/A')}

### 시장 상황
{analysis1.get('market_condition', '분석 데이터 없음')}

### 추세 분석
{analysis1.get('trend_analysis', '분석 데이터 없음')}

### 주요 레벨
- **지지선**: {analysis1.get('key_levels', {}).get('support', '분석 데이터 없음')}
- **저항선**: {analysis1.get('key_levels', {}).get('resistance', '분석 데이터 없음')}

### 거래 기회
{chr(10).join(['- ' + opp for opp in analysis1.get('opportunities', [])]) if analysis1.get('opportunities') else '- 거래 기회 없음'}

### 리스크
{chr(10).join(['- ' + risk for risk in analysis1.get('risks', [])]) if analysis1.get('risks') else '- 리스크 없음'}

### 추천
{analysis1.get('recommendation', '분석 데이터 없음')}
"""

    # KODEX 인버스 분석 요약
    inverse_summary = f"""
## KODEX 200 인버스 (114800) 분석 결과

### 기본 정보
- **현재가**: {snapshot2.get('price', 0):.2f}원
- **트렌드**: {snapshot2.get('trend', 'UNKNOWN')}
- **RSI**: {snapshot2.get('rsi', 'N/A')}
- **EMA (20)**: {snapshot2.get('ema', 'N/A')}

**중요: 이 ETF는 인버스 ETF입니다.**
- 인버스 ETF는 기존 지수와 반대 방향으로 움직입니다
- 일반 시장이 하락할 때 인버스 ETF는 상승합니다
- 하락 추세나 RSI 과매수 구간에서 인버스 ETF 매수가 유리할 수 있습니다

### 시장 상황
{analysis2.get('market_condition', '분석 데이터 없음')}

### 추세 분석
{analysis2.get('trend_analysis', '분석 데이터 없음')}

### 주요 레벨
- **지지선**: {analysis2.get('key_levels', {}).get('support', '분석 데이터 없음')}
- **저항선**: {analysis2.get('key_levels', {}).get('resistance', '분석 데이터 없음')}

### 거래 기회
{chr(10).join(['- ' + opp for opp in analysis2.get('opportunities', [])]) if analysis2.get('opportunities') else '- 거래 기회 없음'}

### 리스크
{chr(10).join(['- ' + risk for risk in analysis2.get('risks', [])]) if analysis2.get('risks') else '- 리스크 없음'}

### 추천
{analysis2.get('recommendation', '분석 데이터 없음')}
"""

    prompt = f"""위 두 ETF의 상세 분석 결과를 종합하여 전체 시장 상황을 평가하고 최적의 거래 전략을 제시해주세요.

{kodex200_summary}

{inverse_summary}

## 종합 분석 요구사항

위 두 ETF의 분석 결과를 종합하여 다음을 수행해주세요:

1. **전체 시장 상황 평가**: 두 ETF의 시장 상황을 종합하여 전체 시장이 상승장/하락장/횡보장 중 어디에 해당하는지 판단하세요.

2. **최적 보유 비율 계산**: 두 ETF의 분석 결과(트렌드, RSI, 거래 기회, 리스크)를 종합적으로 고려하여 최적의 보유 비율을 계산하세요.
   - KODEX 200 (069500)과 KODEX 200 인버스 (114800)의 보유 비율을 합산하여 100%가 되도록 계산하세요
   - 각 ETF의 트렌드 강도, RSI 수준, 거래 기회의 품질, 리스크 수준을 모두 고려하세요
   - 인버스 ETF의 특성(반대 방향 움직임)을 반드시 고려하세요

3. **종합 추천**: 두 ETF를 종합한 거래 전략을 제시하세요. 보유 비율 조정 이유를 명확히 설명하세요.

4. **주요 요인**: 두 ETF 분석에서 도출된 핵심 요인들을 정리하세요.

5. **리스크 분석**: 두 ETF를 종합했을 때의 주요 리스크를 식별하세요.

다음 JSON 형식으로 응답해주세요:

```json
{{
  "market_condition": "전체 시장 상황 요약 (상승장/하락장/횡보장 중 하나로 시작하고, 두 ETF 분석을 종합한 근거를 설명)",
  "allocation": {{
    "069500": 40.0,
    "114800": 60.0
  }},
  "recommendation": "종합 추천 사항 (보유 비율 조정 이유를 포함하여 상세히 설명)",
  "key_factors": [
    "주요 요인 1 (두 ETF 분석에서 도출된 핵심 요인)",
    "주요 요인 2",
    "주요 요인 3"
  ],
  "risks": [
    "종합 리스크 1 (두 ETF를 종합했을 때의 주요 위험 요인)",
    "종합 리스크 2"
  ]
}}
```

**중요:**
- allocation의 두 값 합계는 반드시 100.0이 되어야 합니다
- 각 필드는 최소 2-3문장 이상으로 상세히 작성하세요
- 보유 비율 계산 근거를 recommendation에 명확히 포함하세요
- 인버스 ETF의 특성을 반드시 고려하세요
- JSON 형식으로만 응답하고, 추가 설명이나 마크다운 코드 블록은 포함하지 마세요
- JSON 문법을 정확히 준수하세요 (모든 속성은 쉼표로 구분, 마지막 속성 뒤에는 쉼표 없음)
- 모든 문자열은 큰따옴표로 감싸고, 숫자는 따옴표 없이 작성하세요"""
    
    return prompt

