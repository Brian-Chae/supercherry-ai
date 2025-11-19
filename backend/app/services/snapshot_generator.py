"""Market Snapshot Generator

기술 지표와 시장 구조 분석을 통합하여 시장 스냅샷을 생성합니다.
"""
import math
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.constants import Timeframe
from app.services.technical_indicators import TechnicalIndicators
from app.services.market_structure import MarketStructure
from app.services.candle_service import CandleService


class SnapshotGenerator:
    """Market Snapshot 생성 클래스"""
    
    def __init__(self, db: Session):
        self.db = db
        self.technical_indicators = TechnicalIndicators(db)
        self.market_structure = MarketStructure(db)
        self.candle_service = CandleService(db)
    
    def generate_snapshot(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        limit: int = 200
    ) -> Dict[str, Any]:
        """시장 스냅샷 생성
        
        Args:
            symbol_id: 종목 코드
            timeframe: 타임프레임
            limit: 조회할 캔들 개수
        
        Returns:
            {
                "symbol": str,
                "timeframe": str,
                "timestamp": datetime,
                "price": float,
                "trend": str,
                "rsi": float | None,
                "ema": float | None,
                "atr": float | None,
                "support": List[float],
                "resistance": List[float],
                "market_structure": {
                    "higher_highs": int,
                    "higher_lows": int,
                    "lower_highs": int,
                    "lower_lows": int
                },
                "order_blocks": List[Dict],
                "fvg_zones": List[Dict],
                "notes": str
            }
        """
        # 최신 캔들 조회
        latest_candle = self.candle_service.get_latest_candle(symbol_id, timeframe)
        if not latest_candle:
            raise ValueError(f"No candle data found for {symbol_id} {timeframe.value}")
        
        current_price = float(latest_candle.close)
        timestamp = latest_candle.timestamp
        
        # 기술 지표 계산
        indicators = self.technical_indicators.calculate_all_indicators(
            symbol_id,
            timeframe,
            rsi_period=14,
            ema_period=20,
            atr_period=14,
            limit=limit
        )
        
        # EMA 시리즈 계산 (20, 50, 200)
        ema_series = self.technical_indicators.calculate_ema_series(
            symbol_id,
            timeframe,
            periods=[20, 50, 200],
            limit=limit
        )
        
        # 시장 구조 분석
        trend_data = self.market_structure.identify_trend(symbol_id, timeframe, limit=limit)
        sr = self.market_structure.find_support_resistance(symbol_id, timeframe, limit=limit)
        ob = self.market_structure.identify_order_blocks(symbol_id, timeframe, limit=limit)
        fvg = self.market_structure.identify_fvg_zones(symbol_id, timeframe, limit=limit)
        
        # 텍스트 요약 생성
        notes = self._generate_notes(
            current_price,
            indicators,
            trend_data,
            sr,
            ob,
            fvg
        )
        
        # 스윙 포인트를 직렬화 가능한 형태로 변환
        swing_points_serialized = []
        for sp in trend_data.get("swing_points", []):
            # HH/HL/LH/LL 분류
            pattern = None
            if sp["type"] == "high":
                if sp.get("is_higher", False):
                    pattern = "HH"  # Higher High - 이전 고점보다 높음
                else:
                    pattern = "LH"  # Lower High - 이전 고점보다 낮거나 같음
            elif sp["type"] == "low":
                if sp.get("is_lower", False):
                    pattern = "LL"  # Lower Low - 이전 저점보다 낮음
                else:
                    pattern = "HL"  # Higher Low - 이전 저점보다 높거나 같음
            
            swing_points_serialized.append({
                "timestamp": sp["timestamp"].isoformat() if isinstance(sp["timestamp"], datetime) else sp["timestamp"],
                "price": float(sp["price"]),
                "type": sp["type"],
                "pattern": pattern,  # HH, HL, LH, LL
                "index": sp.get("index", 0)
            })
        
        # NaN 값 필터링 헬퍼 함수
        def filter_nan(value):
            """NaN 값을 None으로 변환"""
            if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
                return None
            return value
        
        def filter_nan_list(lst):
            """리스트에서 NaN 값 필터링"""
            return [filter_nan(v) for v in lst if not (isinstance(v, float) and (math.isnan(v) or math.isinf(v)))]
        
        def filter_nan_dict(d):
            """딕셔너리에서 NaN 값 필터링"""
            result = {}
            for k, v in d.items():
                if isinstance(v, float):
                    result[k] = filter_nan(v)
                elif isinstance(v, list):
                    result[k] = filter_nan_list(v)
                elif isinstance(v, dict):
                    result[k] = filter_nan_dict(v)
                else:
                    result[k] = v
            return result
        
        # 지지/저항선에서 NaN 필터링
        support_filtered = filter_nan_list(sr["support"][:5])
        resistance_filtered = filter_nan_list(sr["resistance"][:5])
        
        # Order Blocks와 FVG Zones에서 NaN 필터링
        ob_filtered = [filter_nan_dict(block) for block in ob[:5]]
        fvg_filtered = [filter_nan_dict(zone) for zone in fvg[:5]]
        
        snapshot = {
            "symbol": symbol_id,
            "timeframe": timeframe.value,
            "timestamp": timestamp,
            "price": current_price,
            "trend": trend_data["trend"],
            "rsi": filter_nan(indicators.get("rsi")),
            "ema": filter_nan(indicators.get("ema")),
            "atr": filter_nan(indicators.get("atr")),
            "ema_series": ema_series,  # EMA 시리즈 추가 (ema_20, ema_50, ema_200)
            "support": support_filtered,  # 최대 5개
            "resistance": resistance_filtered,  # 최대 5개
            "market_structure": {
                "higher_highs": trend_data["higher_highs"],
                "higher_lows": trend_data["higher_lows"],
                "lower_highs": trend_data["lower_highs"],
                "lower_lows": trend_data["lower_lows"]
            },
            "swing_points": swing_points_serialized,  # 스윙 포인트 추가
            "order_blocks": ob_filtered,  # 최대 5개
            "fvg_zones": fvg_filtered,  # 최대 5개
            "notes": notes
        }
        
        return snapshot
    
    def _generate_notes(
        self,
        price: float,
        indicators: Dict[str, Any],
        trend_data: Dict[str, Any],
        sr: Dict[str, list],
        ob: list,
        fvg: list
    ) -> str:
        """시장 상황 텍스트 요약 생성"""
        notes_parts = []
        
        # 가격 및 트렌드
        notes_parts.append(f"현재가: {price:.2f}")
        notes_parts.append(f"트렌드: {trend_data['trend']}")
        
        # 기술 지표
        if indicators.get("rsi"):
            rsi = indicators["rsi"]
            if rsi > 70:
                notes_parts.append(f"RSI {rsi:.1f} (과매수)")
            elif rsi < 30:
                notes_parts.append(f"RSI {rsi:.1f} (과매도)")
            else:
                notes_parts.append(f"RSI {rsi:.1f} (정상)")
        
        if indicators.get("ema"):
            ema = indicators["ema"]
            price_vs_ema = ((price - ema) / ema) * 100
            if price_vs_ema > 2:
                notes_parts.append(f"가격이 EMA({ema:.2f}) 위 {price_vs_ema:.1f}%")
            elif price_vs_ema < -2:
                notes_parts.append(f"가격이 EMA({ema:.2f}) 아래 {abs(price_vs_ema):.1f}%")
            else:
                notes_parts.append(f"가격이 EMA({ema:.2f}) 근처")
        
        # 시장 구조
        if trend_data["higher_highs"] > 0 or trend_data["higher_lows"] > 0:
            notes_parts.append(f"상승 구조: HH {trend_data['higher_highs']}개, HL {trend_data['higher_lows']}개")
        
        if trend_data["lower_highs"] > 0 or trend_data["lower_lows"] > 0:
            notes_parts.append(f"하락 구조: LH {trend_data['lower_highs']}개, LL {trend_data['lower_lows']}개")
        
        # 지지/저항선
        if sr["support"]:
            nearest_support = max([s for s in sr["support"] if s < price], default=None)
            if nearest_support:
                distance = ((price - nearest_support) / nearest_support) * 100
                notes_parts.append(f"가장 가까운 지지선: {nearest_support:.2f} (거리: {distance:.1f}%)")
        
        if sr["resistance"]:
            nearest_resistance = min([r for r in sr["resistance"] if r > price], default=None)
            if nearest_resistance:
                distance = ((nearest_resistance - price) / price) * 100
                notes_parts.append(f"가장 가까운 저항선: {nearest_resistance:.2f} (거리: {distance:.1f}%)")
        
        # Order Blocks
        if ob:
            bullish_ob = [b for b in ob if b["type"] == "BULLISH"]
            bearish_ob = [b for b in ob if b["type"] == "BEARISH"]
            if bullish_ob:
                notes_parts.append(f"Bullish OB {len(bullish_ob)}개")
            if bearish_ob:
                notes_parts.append(f"Bearish OB {len(bearish_ob)}개")
        
        # FVG Zones
        if fvg:
            unfilled_fvg = [z for z in fvg if not z["filled"]]
            if unfilled_fvg:
                notes_parts.append(f"미채움 FVG {len(unfilled_fvg)}개")
        
        return " | ".join(notes_parts) if notes_parts else "데이터 부족"

