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
- 추가 설명이나 마크다운 코드 블록은 포함하지 않습니다"""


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
    playbook_context: str
) -> str:
    """시장 분석 프롬프트 생성 (의사결정 없이 분석만)
    
    Args:
        snapshot: Market Snapshot 데이터
        playbook_context: RAG로 검색된 플레이북 컨텍스트
    
    Returns:
        완성된 프롬프트 문자열
    """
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

### 요약
{snapshot.get('notes', 'N/A')}
"""
    
    prompt = f"""다음 시장 스냅샷과 트레이딩 플레이북을 분석하여 시장 상황을 설명해주세요.

{snapshot_summary}

{playbook_context}

## 요구사항

위 정보를 종합하여 다음 JSON 형식으로 응답해주세요:

```json
{{
  "market_condition": "시장 상황 요약",
  "trend_analysis": "추세 분석",
  "key_levels": {{
    "support": "주요 지지선 분석",
    "resistance": "주요 저항선 분석"
  }},
  "opportunities": [
    "거래 기회 1",
    "거래 기회 2"
  ],
  "risks": [
    "리스크 1",
    "리스크 2"
  ],
  "recommendation": "종합 추천 사항"
}}
```

JSON 형식으로만 응답해주세요."""
    
    return prompt

