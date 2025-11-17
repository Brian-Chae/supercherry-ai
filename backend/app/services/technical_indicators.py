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

