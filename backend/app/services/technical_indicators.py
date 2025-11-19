"""기술 지표 계산 모듈

pandas-ta를 사용하여 RSI, EMA, ATR 등의 기술 지표를 계산합니다.
"""
import pandas as pd
import pandas_ta as ta
import math
from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.candle import Candle
from app.constants import Timeframe
from app.services.candle_service import CandleService


class TechnicalIndicators:
    """기술 지표 계산 클래스"""
    
    def __init__(self, db: Session):
        self.db = db
        self.candle_service = CandleService(db)
    
    def _candles_to_dataframe(self, candles: List[Candle]) -> pd.DataFrame:
        """Candle 리스트를 pandas DataFrame으로 변환"""
        if not candles:
            return pd.DataFrame()
        
        data = {
            'timestamp': [c.timestamp for c in candles],
            'open': [float(c.open) for c in candles],
            'high': [float(c.high) for c in candles],
            'low': [float(c.low) for c in candles],
            'close': [float(c.close) for c in candles],
            'volume': [float(c.volume) for c in candles],
        }
        
        df = pd.DataFrame(data)
        df = df.sort_values('timestamp')
        df.set_index('timestamp', inplace=True)
        
        return df
    
    def calculate_rsi(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        period: int = 14,
        limit: int = 200
    ) -> Optional[float]:
        """RSI (Relative Strength Index) 계산
        
        Args:
            symbol_id: 종목 코드
            timeframe: 타임프레임
            period: RSI 기간 (기본값: 14)
            limit: 조회할 캔들 개수 (기본값: 200)
        
        Returns:
            최신 RSI 값 (0-100), 데이터 부족 시 None
        """
        candles, _, _ = self.candle_service.get_candles(
            symbol_id,
            timeframe,
            {"limit": limit, "order": "desc"}
        )
        
        if len(candles) < period + 1:
            return None
        
        # 최신순으로 정렬된 데이터를 시간순으로 변환
        candles = list(reversed(candles))
        df = self._candles_to_dataframe(candles)
        
        # pandas-ta로 RSI 계산
        rsi = ta.rsi(df['close'], length=period)
        
        if rsi is None or rsi.empty:
            return None
        
        # 최신 RSI 값 반환 (NaN 체크)
        rsi_value = rsi.iloc[-1]
        if pd.isna(rsi_value) or math.isnan(rsi_value):
            return None
        
        return float(rsi_value)
    
    def calculate_ema(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        period: int = 20,
        limit: int = 200
    ) -> Optional[float]:
        """EMA (Exponential Moving Average) 계산
        
        Args:
            symbol_id: 종목 코드
            timeframe: 타임프레임
            period: EMA 기간 (기본값: 20)
            limit: 조회할 캔들 개수 (기본값: 200)
        
        Returns:
            최신 EMA 값, 데이터 부족 시 None
        """
        candles, _, _ = self.candle_service.get_candles(
            symbol_id,
            timeframe,
            {"limit": limit, "order": "desc"}
        )
        
        if len(candles) < period:
            return None
        
        # 최신순으로 정렬된 데이터를 시간순으로 변환
        candles = list(reversed(candles))
        df = self._candles_to_dataframe(candles)
        
        # pandas-ta로 EMA 계산
        ema = ta.ema(df['close'], length=period)
        
        if ema is None or ema.empty:
            return None
        
        # 최신 EMA 값 반환 (NaN 체크)
        ema_value = ema.iloc[-1]
        if pd.isna(ema_value) or math.isnan(ema_value):
            return None
        
        return float(ema_value)
    
    def calculate_atr(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        period: int = 14,
        limit: int = 200
    ) -> Optional[float]:
        """ATR (Average True Range) 계산
        
        Args:
            symbol_id: 종목 코드
            timeframe: 타임프레임
            period: ATR 기간 (기본값: 14)
            limit: 조회할 캔들 개수 (기본값: 200)
        
        Returns:
            최신 ATR 값, 데이터 부족 시 None
        """
        candles, _, _ = self.candle_service.get_candles(
            symbol_id,
            timeframe,
            {"limit": limit, "order": "desc"}
        )
        
        if len(candles) < period + 1:
            return None
        
        # 최신순으로 정렬된 데이터를 시간순으로 변환
        candles = list(reversed(candles))
        df = self._candles_to_dataframe(candles)
        
        # pandas-ta로 ATR 계산
        atr = ta.atr(df['high'], df['low'], df['close'], length=period)
        
        if atr is None or atr.empty:
            return None
        
        # 최신 ATR 값 반환 (NaN 체크)
        atr_value = atr.iloc[-1]
        if pd.isna(atr_value) or math.isnan(atr_value):
            return None
        
        return float(atr_value)
    
    def calculate_ema_series(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        periods: List[int] = [20, 50, 200],
        limit: int = 200
    ) -> Dict[str, List[Optional[float]]]:
        """여러 기간의 EMA 시리즈를 계산
        
        Args:
            symbol_id: 종목 코드
            timeframe: 타임프레임
            periods: EMA 기간 리스트 (기본값: [20, 50, 200])
            limit: 조회할 캔들 개수
        
        Returns:
            {
                "ema_20": [float, ...],
                "ema_50": [float, ...],
                "ema_200": [float, ...],
            }
        """
        candles, _, _ = self.candle_service.get_candles(
            symbol_id,
            timeframe,
            {"limit": limit, "order": "desc"}
        )
        
        if not candles:
            return {}
        
        # 최신순으로 정렬된 데이터를 시간순으로 변환
        candles = list(reversed(candles))
        df = self._candles_to_dataframe(candles)
        
        result = {}
        for period in periods:
            if len(candles) >= period:
                ema = ta.ema(df['close'], length=period)
                if ema is not None and not ema.empty:
                    # NaN 값을 None으로 변환하여 리스트로 저장
                    ema_list = [
                        float(v) if not (pd.isna(v) or math.isnan(v)) else None
                        for v in ema.tolist()
                    ]
                    result[f"ema_{period}"] = ema_list
        
        return result
    
    def calculate_all_indicators(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        rsi_period: int = 14,
        ema_period: int = 20,
        atr_period: int = 14,
        limit: int = 200
    ) -> Dict[str, Optional[float]]:
        """모든 기술 지표를 한 번에 계산
        
        Args:
            symbol_id: 종목 코드
            timeframe: 타임프레임
            rsi_period: RSI 기간
            ema_period: EMA 기간
            atr_period: ATR 기간
            limit: 조회할 캔들 개수
        
        Returns:
            {
                "rsi": float | None,
                "ema": float | None,
                "atr": float | None,
                "current_price": float
            }
        """
        candles, _, _ = self.candle_service.get_candles(
            symbol_id,
            timeframe,
            {"limit": limit, "order": "desc"}
        )
        
        if not candles:
            return {
                "rsi": None,
                "ema": None,
                "atr": None,
                "current_price": None
            }
        
        current_price = float(candles[0].close)
        
        # 최신순으로 정렬된 데이터를 시간순으로 변환
        candles = list(reversed(candles))
        df = self._candles_to_dataframe(candles)
        
        result = {
            "current_price": current_price,
            "rsi": None,
            "ema": None,
            "atr": None
        }
        
        # RSI 계산
        if len(candles) >= rsi_period + 1:
            rsi = ta.rsi(df['close'], length=rsi_period)
            if rsi is not None and not rsi.empty:
                rsi_value = rsi.iloc[-1]
                if not (pd.isna(rsi_value) or math.isnan(rsi_value)):
                    result["rsi"] = float(rsi_value)
        
        # EMA 계산
        if len(candles) >= ema_period:
            ema = ta.ema(df['close'], length=ema_period)
            if ema is not None and not ema.empty:
                ema_value = ema.iloc[-1]
                if not (pd.isna(ema_value) or math.isnan(ema_value)):
                    result["ema"] = float(ema_value)
        
        # ATR 계산
        if len(candles) >= atr_period + 1:
            atr = ta.atr(df['high'], df['low'], df['close'], length=atr_period)
            if atr is not None and not atr.empty:
                atr_value = atr.iloc[-1]
                if not (pd.isna(atr_value) or math.isnan(atr_value)):
                    result["atr"] = float(atr_value)
        
        return result
    
    def calculate_all_indicators_for_candles(
        self,
        candles: List[Candle]
    ) -> List[Dict[str, Optional[float]]]:
        """캔들 리스트에 대한 모든 기술 지표 계산
        
        Args:
            candles: 시간순으로 정렬된 캔들 리스트
        
        Returns:
            각 캔들에 대한 지표 값 딕셔너리 리스트
            [
                {
                    "ema_5": float | None,
                    "ema_20": float | None,
                    "ema_50": float | None,
                    "rsi_14": float | None,
                    "atr_14": float | None,
                    "macd_line": float | None,
                    "macd_signal": float | None,
                    "macd_histogram": float | None,
                    "bb_upper": float | None,
                    "bb_middle": float | None,
                    "bb_lower": float | None,
                },
                ...
            ]
        """
        if not candles or len(candles) == 0:
            return []
        
        # DataFrame 변환
        df = self._candles_to_dataframe(candles)
        
        if df.empty:
            return [{}] * len(candles)
        
        # EMA 계산
        ema_10 = ta.ema(df['close'], length=10)
        ema_20 = ta.ema(df['close'], length=20)
        ema_50 = ta.ema(df['close'], length=50)
        
        # RSI 계산
        rsi_14 = ta.rsi(df['close'], length=14)
        
        # ATR 계산
        atr_14 = ta.atr(df['high'], df['low'], df['close'], length=14)
        
        # MACD 계산 (12, 26, 9)
        macd = ta.macd(df['close'], fast=12, slow=26, signal=9)
        
        # 볼린저 밴드 계산 (20, 2)
        bbands = ta.bbands(df['close'], length=20, std=2)
        
        # 결과 조합
        results = []
        for i in range(len(candles)):
            indicators = {}
            
            # EMA
            if ema_10 is not None and not ema_10.empty and i < len(ema_10):
                val = ema_10.iloc[i]
                indicators['ema_10'] = float(val) if not (pd.isna(val) or math.isnan(val)) else None
            else:
                indicators['ema_10'] = None
                
            if ema_20 is not None and not ema_20.empty and i < len(ema_20):
                val = ema_20.iloc[i]
                indicators['ema_20'] = float(val) if not (pd.isna(val) or math.isnan(val)) else None
            else:
                indicators['ema_20'] = None
                
            if ema_50 is not None and not ema_50.empty and i < len(ema_50):
                val = ema_50.iloc[i]
                indicators['ema_50'] = float(val) if not (pd.isna(val) or math.isnan(val)) else None
            else:
                indicators['ema_50'] = None
            
            # RSI
            if rsi_14 is not None and not rsi_14.empty and i < len(rsi_14):
                val = rsi_14.iloc[i]
                indicators['rsi_14'] = float(val) if not (pd.isna(val) or math.isnan(val)) else None
            else:
                indicators['rsi_14'] = None
            
            # ATR
            if atr_14 is not None and not atr_14.empty and i < len(atr_14):
                val = atr_14.iloc[i]
                indicators['atr_14'] = float(val) if not (pd.isna(val) or math.isnan(val)) else None
            else:
                indicators['atr_14'] = None
            
            # MACD
            if macd is not None and not macd.empty and i < len(macd):
                macd_line_val = macd.iloc[i].get(f'MACD_12_26_9', None)
                macd_signal_val = macd.iloc[i].get(f'MACDs_12_26_9', None)
                macd_hist_val = macd.iloc[i].get(f'MACDh_12_26_9', None)
                
                indicators['macd_line'] = float(macd_line_val) if macd_line_val is not None and not (pd.isna(macd_line_val) or math.isnan(macd_line_val)) else None
                indicators['macd_signal'] = float(macd_signal_val) if macd_signal_val is not None and not (pd.isna(macd_signal_val) or math.isnan(macd_signal_val)) else None
                indicators['macd_histogram'] = float(macd_hist_val) if macd_hist_val is not None and not (pd.isna(macd_hist_val) or math.isnan(macd_hist_val)) else None
            else:
                indicators['macd_line'] = None
                indicators['macd_signal'] = None
                indicators['macd_histogram'] = None
            
            # Bollinger Bands
            if bbands is not None and not bbands.empty and i < len(bbands):
                bb_upper_val = bbands.iloc[i].get(f'BBU_20_2.0_2.0', None)
                bb_middle_val = bbands.iloc[i].get(f'BBM_20_2.0_2.0', None)
                bb_lower_val = bbands.iloc[i].get(f'BBL_20_2.0_2.0', None)
                
                indicators['bb_upper'] = float(bb_upper_val) if bb_upper_val is not None and not (pd.isna(bb_upper_val) or math.isnan(bb_upper_val)) else None
                indicators['bb_middle'] = float(bb_middle_val) if bb_middle_val is not None and not (pd.isna(bb_middle_val) or math.isnan(bb_middle_val)) else None
                indicators['bb_lower'] = float(bb_lower_val) if bb_lower_val is not None and not (pd.isna(bb_lower_val) or math.isnan(bb_lower_val)) else None
            else:
                indicators['bb_upper'] = None
                indicators['bb_middle'] = None
                indicators['bb_lower'] = None
            
            results.append(indicators)
        
        return results

