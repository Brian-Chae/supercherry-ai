"""
실시간 데이터 업데이트 서비스
KIS API를 통해 실시간 가격 데이터를 수집하고 WebSocket 클라이언트에 브로드캐스트합니다.
"""
import asyncio
import logging
from typing import Dict, Set, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.trading_account import TradingAccount
from app.models.symbol import Symbol
from app.services.kis_api import KISAPIClient

logger = logging.getLogger(__name__)


class RealtimeService:
    """실시간 데이터 업데이트 서비스"""
    
    def __init__(self):
        self.active_connections: Set = set()  # WebSocket 연결 관리
        self.subscribed_symbols: Set[str] = set()  # 구독 중인 종목 코드
        self.price_cache: Dict[str, Dict] = {}  # 가격 캐시
        self.is_running = False
        self._task: Optional[asyncio.Task] = None
    
    async def connect(self, websocket):
        """WebSocket 연결 추가"""
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"WebSocket 연결 추가. 현재 연결 수: {len(self.active_connections)}")
        
        # 현재 캐시된 가격 데이터 전송
        if self.price_cache:
            await websocket.send_json({
                "type": "initial_data",
                "data": self.price_cache
            })
    
    async def disconnect(self, websocket):
        """WebSocket 연결 제거"""
        self.active_connections.discard(websocket)
        logger.info(f"WebSocket 연결 제거. 현재 연결 수: {len(self.active_connections)}")
    
    async def subscribe(self, symbol: str):
        """종목 구독"""
        self.subscribed_symbols.add(symbol)
        logger.info(f"종목 구독: {symbol}. 총 구독 종목: {len(self.subscribed_symbols)}")
        
        # 즉시 가격 조회
        await self._fetch_price(symbol)
    
    async def unsubscribe(self, symbol: str):
        """종목 구독 해제"""
        self.subscribed_symbols.discard(symbol)
        logger.info(f"종목 구독 해제: {symbol}. 총 구독 종목: {len(self.subscribed_symbols)}")
    
    async def _fetch_price(self, symbol: str) -> Optional[Dict]:
        """KIS API를 통해 현재가 조회"""
        try:
            db = SessionLocal()
            try:
                # 활성 계정 조회
                account = db.query(TradingAccount).filter(
                    TradingAccount.is_active == True
                ).first()
                
                if not account:
                    logger.warning("활성 거래 계정이 없습니다.")
                    return None
                
                # KIS API 클라이언트 생성
                client = KISAPIClient(account, db)
                
                # 현재가 조회 (ETF는 보통 주식 시장 코드 "J" 사용)
                result = client.get_current_price(symbol, market_code="J")
                
                if result.get("rt_cd") != "0":
                    error_msg = result.get("msg1", "Unknown error")
                    logger.warning(f"KIS API 에러 ({symbol}): {error_msg}")
                    return None
                
                # 응답 파싱 (KIS API 응답 형식에 맞게)
                output = result.get("output", {})
                
                # 가격 데이터 파싱 (문자열을 숫자로 변환)
                def safe_float(value, default=None):
                    if value is None or value == "":
                        return default
                    try:
                        return float(value)
                    except (ValueError, TypeError):
                        return default
                
                def safe_int(value, default=None):
                    if value is None or value == "":
                        return default
                    try:
                        return int(value)
                    except (ValueError, TypeError):
                        return default
                
                price_data = {
                    "symbol": symbol,
                    "current_price": safe_float(output.get("stck_prpr")),
                    "change": safe_float(output.get("prdy_vrss")),
                    "change_rate": safe_float(output.get("prdy_ctrt")),  # 전일대비율
                    "volume": safe_int(output.get("acml_vol")),
                    "high": safe_float(output.get("stck_hgpr")),
                    "low": safe_float(output.get("stck_lwpr")),
                    "open": safe_float(output.get("stck_oprc")),
                    "timestamp": datetime.now().isoformat(),
                }
                
                # 캐시 업데이트
                self.price_cache[symbol] = price_data
                
                return price_data
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"가격 조회 실패 ({symbol}): {e}", exc_info=True)
            return None
    
    async def _broadcast_price_update(self, price_data: Dict):
        """가격 업데이트를 모든 연결된 클라이언트에 브로드캐스트"""
        if not self.active_connections:
            return
        
        message = {
            "type": "price_update",
            "data": price_data
        }
        
        # 모든 연결에 메시지 전송
        disconnected = set()
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.warning(f"메시지 전송 실패: {e}")
                disconnected.add(connection)
        
        # 연결 끊어진 클라이언트 제거
        for connection in disconnected:
            await self.disconnect(connection)
    
    async def _update_loop(self):
        """주기적으로 가격 업데이트"""
        while self.is_running:
            try:
                if self.subscribed_symbols:
                    # 모든 구독 종목의 가격 조회
                    for symbol in list(self.subscribed_symbols):
                        price_data = await self._fetch_price(symbol)
                        if price_data:
                            await self._broadcast_price_update(price_data)
                    
                    # 1초마다 업데이트 (KIS API 제한 고려)
                    await asyncio.sleep(1)
                else:
                    # 구독 종목이 없으면 5초 대기
                    await asyncio.sleep(5)
                    
            except Exception as e:
                logger.error(f"업데이트 루프 에러: {e}", exc_info=True)
                await asyncio.sleep(5)
    
    def start(self):
        """서비스 시작"""
        if self.is_running:
            logger.warning("RealtimeService가 이미 실행 중입니다.")
            return
        
        self.is_running = True
        self._task = asyncio.create_task(self._update_loop())
        logger.info("RealtimeService 시작됨")
    
    def stop(self):
        """서비스 중지"""
        if not self.is_running:
            return
        
        self.is_running = False
        if self._task:
            self._task.cancel()
        logger.info("RealtimeService 중지됨")


# 싱글톤 인스턴스
_realtime_service: Optional[RealtimeService] = None


def get_realtime_service() -> RealtimeService:
    """RealtimeService 싱글톤 인스턴스 반환"""
    global _realtime_service
    if _realtime_service is None:
        _realtime_service = RealtimeService()
    return _realtime_service

