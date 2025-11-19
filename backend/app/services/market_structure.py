"""시장 구조 분석 모듈

HH/HL/LH/LL (Higher High, Higher Low, Lower High, Lower Low) 패턴,
지지/저항선, Order Block (OB), Fair Value Gap (FVG) 등을 분석합니다.
"""
import math
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.candle import Candle
from app.constants import Timeframe, TIMEFRAME_ANALYSIS_CONFIG
from app.services.candle_service import CandleService
from app.services.technical_indicators import TechnicalIndicators


class MarketStructure:
    """시장 구조 분석 클래스"""
    
    def __init__(self, db: Session):
        self.db = db
        self.candle_service = CandleService(db)
        self.technical_indicators = TechnicalIndicators(db)
    
    def _get_analysis_config(self, timeframe: Timeframe) -> Dict[str, Any]:
        """타임프레임별 분석 설정 가져오기"""
        return TIMEFRAME_ANALYSIS_CONFIG.get(timeframe, {
            "validity_days": None,
            "validity_candles": None,
            "lookback": 5
        })
    
    def _filter_by_validity(
        self,
        items: List[Dict[str, Any]],
        candles: List[Candle],
        timeframe: Timeframe,
        timestamp_key: str = "timestamp"
    ) -> List[Dict[str, Any]]:
        """시간 기반 유효성 필터링
        
        Args:
            items: 필터링할 항목 리스트 (지지/저항선, Order Block, FVG 등)
            candles: 전체 캔들 리스트 (시간순 정렬)
            timeframe: 타임프레임
            timestamp_key: 타임스탬프 키 이름
        
        Returns:
            유효 기간 내의 항목만 필터링된 리스트
        """
        if not items or not candles:
            return items
        
        config = self._get_analysis_config(timeframe)
        validity_days = config.get("validity_days")
        validity_candles = config.get("validity_candles")
        
        if validity_days is None and validity_candles is None:
            return items
        
        # 가장 최근 캔들의 타임스탬프
        latest_timestamp = candles[-1].timestamp if candles else datetime.now()
        
        filtered = []
        for item in items:
            item_timestamp = item.get(timestamp_key)
            if not item_timestamp:
                continue
            
            # 날짜 기반 필터링
            if validity_days is not None:
                days_diff = (latest_timestamp - item_timestamp).total_seconds() / 86400
                if days_diff > validity_days:
                    continue
            
            # 캔들 개수 기반 필터링
            if validity_candles is not None:
                # 해당 타임스탬프 이후의 캔들 개수 확인
                candles_after = sum(1 for c in candles if c.timestamp > item_timestamp)
                if candles_after > validity_candles:
                    continue
            
            filtered.append(item)
        
        return filtered
    
    def _calculate_time_weight(self, timestamp: datetime, latest_timestamp: datetime, half_life_days: float = 30.0) -> float:
        """시간 가중치 계산 (지수 감쇠)
        
        Args:
            timestamp: 항목의 타임스탬프
            latest_timestamp: 최신 타임스탬프
            half_life_days: 반감기 (일 단위)
        
        Returns:
            0.0 ~ 1.0 사이의 가중치 (최신일수록 높음)
        """
        days_diff = (latest_timestamp - timestamp).total_seconds() / 86400
        if days_diff <= 0:
            return 1.0
        
        # 지수 감쇠: exp(-days / half_life)
        weight = math.exp(-days_diff / half_life_days)
        return max(0.0, min(1.0, weight))
    
    def identify_swing_points(
        self,
        candles: List[Candle],
        lookback: int = 5
    ) -> List[Dict[str, Any]]:
        """스윙 포인트 (고점/저점) 식별
        
        Args:
            candles: 캔들 리스트 (시간순 정렬)
            lookback: 양쪽으로 확인할 캔들 개수
        
        Returns:
            [
                {
                    "index": int,
                    "timestamp": datetime,
                    "price": float,
                    "type": "high" | "low",
                    "is_higher": bool,  # 이전 고점보다 높은지
                    "is_lower": bool    # 이전 저점보다 낮은지
                },
                ...
            ]
        """
        if len(candles) < lookback * 2 + 1:
            return []
        
        swing_points = []
        
        for i in range(lookback, len(candles) - lookback):
            candle = candles[i]
            
            # 고점 확인
            is_high = True
            for j in range(i - lookback, i + lookback + 1):
                if j != i and candles[j].high >= candle.high:
                    is_high = False
                    break
            
            # 저점 확인
            is_low = True
            for j in range(i - lookback, i + lookback + 1):
                if j != i and candles[j].low <= candle.low:
                    is_low = False
                    break
            
            if is_high:
                # 이전 고점과 비교
                prev_highs = [sp for sp in swing_points if sp["type"] == "high"]
                is_higher = True
                if prev_highs:
                    is_higher = float(candle.high) > prev_highs[-1]["price"]
                
                swing_points.append({
                    "index": i,
                    "timestamp": candle.timestamp,
                    "price": float(candle.high),
                    "type": "high",
                    "is_higher": is_higher,
                    "is_lower": False
                })
            
            if is_low:
                # 이전 저점과 비교
                prev_lows = [sp for sp in swing_points if sp["type"] == "low"]
                is_lower = True
                if prev_lows:
                    is_lower = float(candle.low) < prev_lows[-1]["price"]
                
                swing_points.append({
                    "index": i,
                    "timestamp": candle.timestamp,
                    "price": float(candle.low),
                    "type": "low",
                    "is_higher": False,
                    "is_lower": is_lower
                })
        
        return swing_points
    
    def identify_trend(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        limit: int = 100
    ) -> Dict[str, Any]:
        """트렌드 식별 (HH/HL = 상승, LH/LL = 하락)
        
        Args:
            symbol_id: 종목 코드
            timeframe: 타임프레임
            limit: 조회할 캔들 개수
        
        Returns:
            {
                "trend": "UPTREND" | "DOWNTREND" | "SIDEWAYS",
                "swing_points": List[Dict],
                "higher_highs": int,
                "higher_lows": int,
                "lower_highs": int,
                "lower_lows": int
            }
        """
        candles, _, _ = self.candle_service.get_candles(
            symbol_id,
            timeframe,
            {"limit": limit, "order": "desc"}
        )
        
        if len(candles) < 20:
            return {
                "trend": "SIDEWAYS",
                "swing_points": [],
                "higher_highs": 0,
                "higher_lows": 0,
                "lower_highs": 0,
                "lower_lows": 0
            }
        
        # 시간순으로 정렬
        candles = list(reversed(candles))
        
        # 시간 기반 필터링: 유효 기간 내의 캔들만 사용
        config = self._get_analysis_config(timeframe)
        validity_candles = config.get("validity_candles")
        if validity_candles is not None and len(candles) > validity_candles:
            candles = candles[-validity_candles:]
        
        lookback = config.get("lookback", 5)
        swing_points = self.identify_swing_points(candles, lookback=lookback)
        
        # 시간 기반 필터링: 유효 기간 내의 스윙 포인트만 사용
        swing_points_filtered = self._filter_by_validity(
            swing_points,
            candles,
            timeframe,
            timestamp_key="timestamp"
        )
        
        # HH/HL/LH/LL 카운트 (필터링된 스윙 포인트 기준)
        higher_highs = sum(1 for sp in swing_points_filtered if sp["type"] == "high" and sp["is_higher"])
        higher_lows = sum(1 for sp in swing_points_filtered if sp["type"] == "low" and not sp["is_lower"])
        lower_highs = sum(1 for sp in swing_points_filtered if sp["type"] == "high" and not sp["is_higher"])
        lower_lows = sum(1 for sp in swing_points_filtered if sp["type"] == "low" and sp["is_lower"])
        
        # 트렌드 판단
        if higher_highs > lower_highs and higher_lows > lower_lows:
            trend = "UPTREND"
        elif lower_highs > higher_highs and lower_lows > higher_lows:
            trend = "DOWNTREND"
        else:
            trend = "SIDEWAYS"
        
        return {
            "trend": trend,
            "swing_points": swing_points_filtered,  # 필터링된 모든 스윙 포인트 반환
            "higher_highs": higher_highs,
            "higher_lows": higher_lows,
            "lower_highs": lower_highs,
            "lower_lows": lower_lows
        }
    
    def find_support_resistance(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        limit: int = 200,
        min_touches: int = 2,
        use_atr_tolerance: bool = True,
        use_volume_weight: bool = True
    ) -> Dict[str, List[float]]:
        """지지/저항선 찾기 (개선된 알고리즘)
        
        Args:
            symbol_id: 종목 코드
            timeframe: 타임프레임
            limit: 조회할 캔들 개수
            min_touches: 최소 터치 횟수
            use_atr_tolerance: ATR 기반 동적 tolerance 사용 여부
            use_volume_weight: 거래량 가중치 사용 여부
        
        Returns:
            {
                "support": [float, ...],  # 지지선 가격 리스트
                "resistance": [float, ...]  # 저항선 가격 리스트
            }
        """
        candles, _, _ = self.candle_service.get_candles(
            symbol_id,
            timeframe,
            {"limit": limit, "order": "desc"}
        )
        
        if len(candles) < 20:
            return {"support": [], "resistance": []}
        
        # 시간순으로 정렬
        candles = list(reversed(candles))
        
        # 시간 기반 필터링: 유효 기간 내의 캔들만 사용
        config = self._get_analysis_config(timeframe)
        validity_candles = config.get("validity_candles")
        if validity_candles is not None and len(candles) > validity_candles:
            candles = candles[-validity_candles:]
        
        lookback = config.get("lookback", 5)
        swing_points = self.identify_swing_points(candles, lookback=lookback)
        
        # 스윙 포인트에 메타데이터 추가 (timestamp, volume)
        swing_points_with_metadata = []
        for sp in swing_points:
            sp_idx = sp["index"]
            if sp_idx < len(candles):
                candle = candles[sp_idx]
                swing_points_with_metadata.append({
                    **sp,
                    "timestamp": candle.timestamp,
                    "volume": float(candle.volume)
                })
        
        # 시간 기반 필터링: 유효 기간 내의 스윙 포인트만 사용
        latest_timestamp = candles[-1].timestamp if candles else datetime.now()
        swing_points_filtered = self._filter_by_validity(
            swing_points_with_metadata,
            candles,
            timeframe,
            timestamp_key="timestamp"
        )
        
        # 현재 가격 범위 계산
        if candles:
            all_lows = [float(c.low) for c in candles]
            all_highs = [float(c.high) for c in candles]
            current_price = float(candles[-1].close)
            current_price_range = {
                "min": min(all_lows),
                "max": max(all_highs),
                "current": current_price
            }
        else:
            current_price_range = {"min": 0, "max": float('inf'), "current": 0}
        
        # ATR 기반 동적 tolerance 계산
        tolerance = 0.01  # 기본값 1%
        atr = self.technical_indicators.calculate_atr(symbol_id, timeframe, period=14, limit=limit)
        if atr and current_price_range["current"] > 0:
            atr_tolerance = (atr / current_price_range["current"]) * 2
            # 기본값과 ATR 기반 값 중 더 적절한 것 선택
            tolerance = max(0.005, min(0.02, atr_tolerance))  # 0.5% ~ 2% 범위
        
        # 거래량 가중치를 고려한 클러스터링
        support_levels = self._cluster_levels_with_weights(
            [sp for sp in swing_points_filtered if sp["type"] == "low"],
            tolerance=tolerance,
            latest_timestamp=latest_timestamp,
            use_volume_weight=True
        )
        resistance_levels = self._cluster_levels_with_weights(
            [sp for sp in swing_points_filtered if sp["type"] == "high"],
            tolerance=tolerance,
            latest_timestamp=latest_timestamp,
            use_volume_weight=True
        )
        
        # 최소 터치 횟수 필터링 (가중치 합계 기준)
        support = [level for level, data in support_levels.items() if data["weighted_count"] >= min_touches]
        resistance = [level for level, data in resistance_levels.items() if data["weighted_count"] >= max(1, min_touches - 1)]
        
        # 현재 가격 범위 내에서만 필터링
        price_buffer = current_price_range["current"] * 0.01
        
        support_filtered = [
            level for level in support 
            if level < current_price_range["current"] - price_buffer and
               level >= current_price_range["min"]
        ]
        
        resistance_filtered = [
            level for level in resistance 
            if level > current_price_range["current"] + price_buffer and
               level <= current_price_range["max"]
        ]
        
        # 저항선이 없으면 현재가보다 높은 고점 중 가장 가까운 것을 사용
        if not resistance_filtered:
            higher_highs = [sp["price"] for sp in swing_points_filtered 
                          if sp["type"] == "high" and sp["price"] > current_price_range["current"] + price_buffer]
            if higher_highs:
                resistance_filtered = [min(higher_highs)]
        
        # 강도 점수 기준으로 정렬 (가중치 합계 기준)
        support_with_scores = [
            (level, support_levels[level]["weighted_count"], support_levels[level]["score"])
            for level in support_filtered
        ]
        resistance_with_scores = [
            (level, resistance_levels[level]["weighted_count"], resistance_levels[level]["score"])
            for level in resistance_filtered
        ]
        
        # 점수 기준 정렬 (높은 순)
        support_sorted = sorted(support_with_scores, key=lambda x: (x[2], x[1]), reverse=True)[:5]
        resistance_sorted = sorted(resistance_with_scores, key=lambda x: (x[2], x[1]))[:5]
        
        return {
            "support": [level for level, _, _ in support_sorted],
            "resistance": [level for level, _, _ in resistance_sorted]
        }
    
    def _cluster_levels(self, prices: List[float], tolerance: float = 0.01) -> Dict[float, int]:
        """가격 레벨을 클러스터링하여 빈도 계산 (기존 호환성 유지)"""
        if not prices:
            return {}
        
        clusters: Dict[float, int] = {}
        
        for price in prices:
            # 기존 클러스터와 비교
            found = False
            for cluster_price in clusters.keys():
                if abs(price - cluster_price) / cluster_price <= tolerance:
                    clusters[cluster_price] += 1
                    found = True
                    break
            
            if not found:
                clusters[price] = 1
        
        return clusters
    
    def _cluster_levels_with_weights(
        self,
        swing_points: List[Dict[str, Any]],
        tolerance: float = 0.01,
        latest_timestamp: Optional[datetime] = None,
        use_volume_weight: bool = True
    ) -> Dict[float, Dict[str, Any]]:
        """가격 레벨을 클러스터링하여 빈도 및 가중치 계산
        
        Args:
            swing_points: 스윙 포인트 리스트 (price, timestamp, volume 포함)
            tolerance: 클러스터링 tolerance
            latest_timestamp: 최신 타임스탬프 (시간 가중치 계산용)
            use_volume_weight: 거래량 가중치 사용 여부
        
        Returns:
            {
                level: {
                    "count": int,  # 터치 횟수
                    "weighted_count": float,  # 가중치 합계
                    "score": float,  # 종합 점수
                    "prices": List[float],  # 포함된 가격들
                    "timestamps": List[datetime]  # 포함된 타임스탬프들
                },
                ...
            }
        """
        if not swing_points:
            return {}
        
        if latest_timestamp is None:
            latest_timestamp = datetime.now()
        
        # 평균 거래량 계산 (거래량 가중치 정규화용)
        avg_volume = 0.0
        if use_volume_weight:
            volumes = [sp.get("volume", 0.0) for sp in swing_points if sp.get("volume", 0.0) > 0]
            if volumes:
                avg_volume = sum(volumes) / len(volumes)
        
        clusters: Dict[float, Dict[str, Any]] = {}
        
        for sp in swing_points:
            price = sp["price"]
            timestamp = sp.get("timestamp", latest_timestamp)
            volume = sp.get("volume", 0.0)
            
            # 기존 클러스터와 비교
            found = False
            for cluster_price in clusters.keys():
                if abs(price - cluster_price) / cluster_price <= tolerance:
                    # 시간 가중치
                    time_weight = self._calculate_time_weight(timestamp, latest_timestamp)
                    
                    # 거래량 가중치 (평균 대비)
                    volume_weight = 1.0
                    if use_volume_weight and avg_volume > 0:
                        volume_weight = min(2.0, max(0.5, volume / avg_volume))  # 0.5 ~ 2.0 범위
                    
                    # 종합 가중치
                    weight = time_weight * volume_weight
                    
                    clusters[cluster_price]["count"] += 1
                    clusters[cluster_price]["weighted_count"] += weight
                    clusters[cluster_price]["score"] += weight * (1.0 + time_weight)  # 시간 가중치를 더 반영
                    clusters[cluster_price]["prices"].append(price)
                    clusters[cluster_price]["timestamps"].append(timestamp)
                    found = True
                    break
            
            if not found:
                # 시간 가중치
                time_weight = self._calculate_time_weight(timestamp, latest_timestamp)
                
                # 거래량 가중치
                volume_weight = 1.0
                if use_volume_weight and avg_volume > 0:
                    volume_weight = min(2.0, max(0.5, volume / avg_volume))
                
                weight = time_weight * volume_weight
                
                clusters[price] = {
                    "count": 1,
                    "weighted_count": weight,
                    "score": weight * (1.0 + time_weight),
                    "prices": [price],
                    "timestamps": [timestamp]
                }
        
        return clusters
    
    def identify_order_blocks(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Order Block (OB) 식별 (개선된 알고리즘)
        
        Order Block은 강한 매수/매도 캔들 이후의 반대 방향 캔들입니다.
        
        Args:
            symbol_id: 종목 코드
            timeframe: 타임프레임
            limit: 조회할 캔들 개수
        
        Returns:
            [
                {
                    "timestamp": datetime,
                    "type": "BULLISH" | "BEARISH",
                    "high": float,
                    "low": float,
                    "close": float,
                    "volume": float,
                    "filled": bool  # 채워졌는지 여부
                },
                ...
            ]
        """
        candles, _, _ = self.candle_service.get_candles(
            symbol_id,
            timeframe,
            {"limit": limit, "order": "desc"}
        )
        
        if len(candles) < 5:
            return []
        
        # 시간순으로 정렬
        candles = list(reversed(candles))
        
        # 시간 기반 필터링: 유효 기간 내의 캔들만 사용
        config = self._get_analysis_config(timeframe)
        validity_candles = config.get("validity_candles")
        if validity_candles is not None and len(candles) > validity_candles:
            candles = candles[-validity_candles:]
        
        # ATR 계산 (최소 크기 기준용)
        atr = self.technical_indicators.calculate_atr(symbol_id, timeframe, period=14, limit=limit)
        min_size = (atr * 0.5) if atr else 0  # ATR의 0.5배 이상
        
        # 평균 거래량 계산
        volumes = [float(c.volume) for c in candles if float(c.volume) > 0]
        avg_volume = sum(volumes) / len(volumes) if volumes else 0
        
        order_blocks = []
        
        for i in range(1, len(candles) - 3):  # 최소 3개 이후 캔들 확인 필요
            prev_candle = candles[i - 1]
            current_candle = candles[i]
            next_candle = candles[i + 1]
            
            candle_body = abs(float(current_candle.close) - float(current_candle.open))
            candle_range = float(current_candle.high) - float(current_candle.low)
            
            # 최소 크기 확인 (ATR 기반)
            if candle_range < min_size:
                continue
            
            # 거래량 확인 (평균의 0.8배 이상)
            if float(current_candle.volume) < avg_volume * 0.8:
                continue
            
            # 강한 매수 캔들 (몸통이 전체 범위의 70% 이상)
            if (float(current_candle.close) > float(current_candle.open) and
                candle_body > candle_range * 0.7):
                
                # 추세 확인: 이후 3개 캔들이 하락 추세인지 확인
                trend_confirmed = True
                for j in range(i + 1, min(i + 4, len(candles))):
                    if float(candles[j].close) >= float(current_candle.close):
                        trend_confirmed = False
                        break
                
                if trend_confirmed:
                    # 채움 여부 확인: 이후 캔들이 OB 구간을 통과했는지
                    filled = False
                    for j in range(i + 1, len(candles)):
                        check_candle = candles[j]
                        if (float(check_candle.low) <= float(current_candle.high) and
                            float(check_candle.high) >= float(current_candle.low)):
                            filled = True
                            break
                    
                    order_blocks.append({
                        "timestamp": current_candle.timestamp,
                        "type": "BEARISH",
                        "high": float(current_candle.high),
                        "low": float(current_candle.low),
                        "close": float(current_candle.close),
                        "volume": float(current_candle.volume),
                        "filled": filled
                    })
            
            # 강한 매도 캔들 (큰 음봉)
            elif (float(current_candle.close) < float(current_candle.open) and
                  candle_body > candle_range * 0.7):
                
                # 추세 확인: 이후 3개 캔들이 상승 추세인지 확인
                trend_confirmed = True
                for j in range(i + 1, min(i + 4, len(candles))):
                    if float(candles[j].close) <= float(current_candle.close):
                        trend_confirmed = False
                        break
                
                if trend_confirmed:
                    # 채움 여부 확인
                    filled = False
                    for j in range(i + 1, len(candles)):
                        check_candle = candles[j]
                        if (float(check_candle.low) <= float(current_candle.high) and
                            float(check_candle.high) >= float(current_candle.low)):
                            filled = True
                            break
                    
                    order_blocks.append({
                        "timestamp": current_candle.timestamp,
                        "type": "BULLISH",
                        "high": float(current_candle.high),
                        "low": float(current_candle.low),
                        "close": float(current_candle.close),
                        "volume": float(current_candle.volume),
                        "filled": filled
                    })
        
        # 시간 기반 필터링
        order_blocks_filtered = self._filter_by_validity(
            order_blocks,
            candles,
            timeframe,
            timestamp_key="timestamp"
        )
        
        return order_blocks_filtered[-5:]  # 최근 5개만 반환
    
    def identify_fvg_zones(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Fair Value Gap (FVG) 구간 식별 (개선된 알고리즘)
        
        FVG는 3개 캔들에서 가격이 뛰어넘은 구간입니다.
        
        Args:
            symbol_id: 종목 코드
            timeframe: 타임프레임
            limit: 조회할 캔들 개수
        
        Returns:
            [
                {
                    "timestamp": datetime,
                    "type": "BULLISH" | "BEARISH",
                    "high": float,
                    "low": float,
                    "filled": bool,  # 채워졌는지 여부
                    "fill_ratio": float  # 채움 비율 (0.0 ~ 1.0)
                },
                ...
            ]
        """
        candles, _, _ = self.candle_service.get_candles(
            symbol_id,
            timeframe,
            {"limit": limit, "order": "desc"}
        )
        
        if len(candles) < 3:
            return []
        
        # 시간순으로 정렬
        candles = list(reversed(candles))
        
        # 시간 기반 필터링: 유효 기간 내의 캔들만 사용
        config = self._get_analysis_config(timeframe)
        validity_candles = config.get("validity_candles")
        if validity_candles is not None and len(candles) > validity_candles:
            candles = candles[-validity_candles:]
        
        # ATR 계산 (최소 크기 기준용)
        atr = self.technical_indicators.calculate_atr(symbol_id, timeframe, period=14, limit=limit)
        min_fvg_size = (atr * 0.5) if atr else 0  # ATR의 0.5배 이상
        
        fvg_zones = []
        
        for i in range(1, len(candles) - 1):
            prev_candle = candles[i - 1]
            current_candle = candles[i]
            next_candle = candles[i + 1]
            
            # Bullish FVG: 이전 캔들의 고점 < 다음 캔들의 저점
            if float(prev_candle.high) < float(next_candle.low):
                fvg_high = float(next_candle.low)
                fvg_low = float(prev_candle.high)
                fvg_size = fvg_high - fvg_low
                
                # 최소 크기 필터링
                if fvg_size < min_fvg_size:
                    continue
                
                # 채움 여부 및 채움 비율 확인 (FVG 생성 이후 모든 캔들 확인)
                filled = False
                filled_size = 0.0
                
                for j in range(i + 1, len(candles)):
                    check_candle = candles[j]
                    check_low = float(check_candle.low)
                    check_high = float(check_candle.high)
                    
                    # FVG 구간과 겹치는 부분 계산
                    overlap_low = max(fvg_low, check_low)
                    overlap_high = min(fvg_high, check_high)
                    
                    if overlap_low < overlap_high:
                        filled_size = max(filled_size, overlap_high - overlap_low)
                        if overlap_low <= fvg_low and overlap_high >= fvg_high:
                            filled = True
                            break
                
                fill_ratio = min(1.0, filled_size / fvg_size) if fvg_size > 0 else 0.0
                
                fvg_zones.append({
                    "timestamp": current_candle.timestamp,
                    "type": "BULLISH",
                    "high": fvg_high,
                    "low": fvg_low,
                    "filled": filled,
                    "fill_ratio": fill_ratio
                })
            
            # Bearish FVG: 이전 캔들의 저점 > 다음 캔들의 고점
            elif float(prev_candle.low) > float(next_candle.high):
                fvg_high = float(prev_candle.low)
                fvg_low = float(next_candle.high)
                fvg_size = fvg_high - fvg_low
                
                # 최소 크기 필터링
                if fvg_size < min_fvg_size:
                    continue
                
                # 채움 여부 및 채움 비율 확인
                filled = False
                filled_size = 0.0
                
                for j in range(i + 1, len(candles)):
                    check_candle = candles[j]
                    check_low = float(check_candle.low)
                    check_high = float(check_candle.high)
                    
                    # FVG 구간과 겹치는 부분 계산
                    overlap_low = max(fvg_low, check_low)
                    overlap_high = min(fvg_high, check_high)
                    
                    if overlap_low < overlap_high:
                        filled_size = max(filled_size, overlap_high - overlap_low)
                        if overlap_low <= fvg_low and overlap_high >= fvg_high:
                            filled = True
                            break
                
                fill_ratio = min(1.0, filled_size / fvg_size) if fvg_size > 0 else 0.0
                
                fvg_zones.append({
                    "timestamp": current_candle.timestamp,
                    "type": "BEARISH",
                    "high": fvg_high,
                    "low": fvg_low,
                    "filled": filled,
                    "fill_ratio": fill_ratio
                })
        
        # 시간 기반 필터링
        fvg_zones_filtered = self._filter_by_validity(
            fvg_zones,
            candles,
            timeframe,
            timestamp_key="timestamp"
        )
        
        return fvg_zones_filtered[-5:]  # 최근 5개만 반환

