"""
실시간 데이터 WebSocket API
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List
import json
import logging
import asyncio
from app.services.realtime_service import get_realtime_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/realtime", tags=["realtime"])


async def send_heartbeat(websocket: WebSocket):
    """
    30초마다 heartbeat 메시지 전송
    WebSocket 연결을 유지하기 위한 용도
    """
    try:
        while True:
            await asyncio.sleep(30)
            await websocket.send_json({"type": "heartbeat"})
            logger.debug("Heartbeat 전송")
    except Exception as e:
        logger.debug(f"Heartbeat 태스크 종료: {e}")


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket 엔드포인트
    실시간 가격 데이터를 수신합니다.
    
    메시지 형식:
    - 구독: {"action": "subscribe", "symbol": "069500"}
    - 구독 해제: {"action": "unsubscribe", "symbol": "069500"}
    - Ping: {"action": "ping"}
    """
    realtime_service = get_realtime_service()
    
    # 연결 수락
    await realtime_service.connect(websocket)
    
    # Heartbeat 태스크 시작
    heartbeat_task = asyncio.create_task(send_heartbeat(websocket))
    
    try:
        # 서비스가 실행 중이 아니면 시작
        if not realtime_service.is_running:
            realtime_service.start()
        
        # 메시지 수신 루프
        while True:
            try:
                # 클라이언트로부터 메시지 수신
                data = await websocket.receive_text()
                message = json.loads(data)

                action = message.get("action")
                symbol = message.get("symbol")

                # Ping 처리
                if action == "ping":
                    await websocket.send_json({"type": "pong"})
                    continue

                if action == "subscribe" and symbol:
                    await realtime_service.subscribe(symbol)
                    await websocket.send_json({
                        "type": "subscribed",
                        "symbol": symbol
                    })
                elif action == "unsubscribe" and symbol:
                    await realtime_service.unsubscribe(symbol)
                    await websocket.send_json({
                        "type": "unsubscribed",
                        "symbol": symbol
                    })
                else:
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Invalid action: {action}"
                    })

            except WebSocketDisconnect:
                # WebSocket 연결 해제 시 상위로 전파
                raise
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON format"
                })
            except Exception as e:
                logger.error(f"WebSocket 메시지 처리 에러: {e}", exc_info=True)
                try:
                    await websocket.send_json({
                        "type": "error",
                        "message": str(e)
                    })
                except Exception:
                    # WebSocket이 이미 닫힌 경우 무시
                    pass
                
    except WebSocketDisconnect:
        await realtime_service.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket 에러: {e}", exc_info=True)
        await realtime_service.disconnect(websocket)
    finally:
        # Heartbeat 태스크 취소
        heartbeat_task.cancel()
        try:
            await heartbeat_task
        except asyncio.CancelledError:
            pass


@router.get("/symbols")
async def get_subscribed_symbols():
    """현재 구독 중인 종목 목록 조회"""
    realtime_service = get_realtime_service()
    return {
        "symbols": list(realtime_service.subscribed_symbols),
        "connections": len(realtime_service.active_connections)
    }

