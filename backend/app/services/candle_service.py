from typing import Optional, List, Tuple, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, and_
from app.models.candle import Candle
from app.constants import Timeframe, Limits
from app.schemas.market import CandleCreate


class CandleService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_candle(self, candle_data: CandleCreate) -> Candle:
        """단일 캔들 생성"""
        candle = Candle(**candle_data.model_dump())
        self.db.add(candle)
        self.db.commit()
        self.db.refresh(candle)
        return candle
    
    def create_candles_bulk(self, candles_data: List[CandleCreate]) -> List[Candle]:
        """배치 캔들 생성"""
        candles = [Candle(**candle.model_dump()) for candle in candles_data]
        self.db.bulk_save_objects(candles)
        self.db.commit()
        return candles
    
    def upsert_candle(self, candle_data: CandleCreate) -> Candle:
        """캔들 업서트 (중복 방지)"""
        try:
            existing = self.db.query(Candle).filter(
                Candle.symbol_id == candle_data.symbol_id,
                Candle.timeframe == candle_data.timeframe,
                Candle.timestamp == candle_data.timestamp
            ).first()
            
            if existing:
                # 업데이트
                update_data = candle_data.model_dump(exclude={'symbol_id', 'timeframe', 'timestamp'})
                for key, value in update_data.items():
                    setattr(existing, key, value)
                self.db.commit()
                self.db.refresh(existing)
                return existing
            else:
                # 생성
                return self.create_candle(candle_data)
        except Exception as e:
            # 트랜잭션 롤백 후 재시도
            self.db.rollback()
            # 롤백 후 다시 조회
            existing = self.db.query(Candle).filter(
                Candle.symbol_id == candle_data.symbol_id,
                Candle.timeframe == candle_data.timeframe,
                Candle.timestamp == candle_data.timestamp
            ).first()
            
            if existing:
                # 업데이트
                update_data = candle_data.model_dump(exclude={'symbol_id', 'timeframe', 'timestamp'})
                for key, value in update_data.items():
                    setattr(existing, key, value)
                self.db.commit()
                self.db.refresh(existing)
                return existing
            else:
                # 재시도: 생성
                candle = Candle(**candle_data.model_dump())
                self.db.add(candle)
                self.db.commit()
                self.db.refresh(candle)
                return candle
    
    def upsert_candles_bulk(self, candles_data: List[CandleCreate]) -> List[Candle]:
        """배치 업서트"""
        result = []
        for candle_data in candles_data:
            result.append(self.upsert_candle(candle_data))
        return result
    
    def get_candles(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        query_params: Dict[str, Any]
    ) -> Tuple[List[Candle], int, bool]:
        """
        통합 조회 메서드 - 조건에 따라 적절한 메서드 호출
        
        Returns:
            (candles: List[Candle], total_count: int, has_more: bool)
        """
        limit = query_params.get('limit')
        base_date = query_params.get('base_date')
        tick_count = query_params.get('tick_count')
        start_date = query_params.get('start_date')
        end_date = query_params.get('end_date')
        order = query_params.get('order', 'desc')
        offset = query_params.get('offset', 0)
        
        # 조건 분기
        if limit and not (base_date or start_date):
            # Case 1: 최신 N개 조회
            return self._get_candles_by_limit(symbol_id, timeframe, limit, order)
        elif base_date and tick_count:
            # Case 2: 특정일 기준 tick 수 조회
            return self._get_candles_by_tick_count(symbol_id, timeframe, base_date, tick_count, order)
        elif start_date and end_date:
            # Case 3: 기간 조회
            return self._get_candles_by_date_range(symbol_id, timeframe, start_date, end_date, limit, offset, order)
        else:
            # 기본: 최신 100개
            return self._get_candles_by_limit(symbol_id, timeframe, Limits.DEFAULT_CANDLE_LIMIT, order)
    
    def _get_candles_by_limit(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        limit: int,
        order: str = "desc"
    ) -> Tuple[List[Candle], int, bool]:
        """최신 N개 조회"""
        query = self.db.query(Candle).filter(
            Candle.symbol_id == symbol_id,
            Candle.timeframe == timeframe
        )
        
        # 정렬
        if order == "desc":
            query = query.order_by(desc(Candle.timestamp))
        else:
            query = query.order_by(asc(Candle.timestamp))
        
        # LIMIT
        candles = query.limit(limit).all()
        
        # total_count는 limit과 동일 (정확한 개수는 불필요)
        # has_more는 다음 쿼리로 확인 가능하지만, 성능상 생략
        return candles, len(candles), False
    
    def _get_candles_by_tick_count(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        base_date: datetime,
        tick_count: int,
        order: str = "asc"
    ) -> Tuple[List[Candle], int, bool]:
        """특정일 기준 tick 수 조회"""
        query = self.db.query(Candle).filter(
            Candle.symbol_id == symbol_id,
            Candle.timeframe == timeframe,
            Candle.timestamp >= base_date
        )
        
        # 정렬 (기본값 asc - base_date 이후 순서대로)
        if order == "desc":
            query = query.order_by(desc(Candle.timestamp))
        else:
            query = query.order_by(asc(Candle.timestamp))
        
        candles = query.limit(tick_count).all()
        
        return candles, len(candles), False
    
    def _get_candles_by_date_range(
        self,
        symbol_id: str,
        timeframe: Timeframe,
        start_date: datetime,
        end_date: datetime,
        limit: Optional[int] = None,
        offset: int = 0,
        order: str = "desc"
    ) -> Tuple[List[Candle], int, bool]:
        """기간 조회"""
        base_query = self.db.query(Candle).filter(
            Candle.symbol_id == symbol_id,
            Candle.timeframe == timeframe,
            Candle.timestamp >= start_date,
            Candle.timestamp <= end_date
        )
        
        # 전체 개수 조회 (페이징용)
        total_count = base_query.count()
        
        # 정렬
        if order == "desc":
            query = base_query.order_by(desc(Candle.timestamp))
        else:
            query = base_query.order_by(asc(Candle.timestamp))
        
        # LIMIT & OFFSET
        if limit:
            query = query.limit(limit).offset(offset)
        
        candles = query.all()
        
        # has_more 계산
        has_more = (offset + len(candles)) < total_count if limit else False
        
        return candles, total_count, has_more
    
    def get_latest_candle(self, symbol_id: str, timeframe: Timeframe) -> Optional[Candle]:
        """최신 캔들 1개 조회"""
        return self.db.query(Candle).filter(
            Candle.symbol_id == symbol_id,
            Candle.timeframe == timeframe
        ).order_by(desc(Candle.timestamp)).first()

