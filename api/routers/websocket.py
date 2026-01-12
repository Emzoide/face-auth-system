"""
WebSocket Router
Real-time endpoints for live monitoring.
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.orm import Session
import json

from api.services.db_service import get_db
from api.websocket.manager import get_ws_manager
from api.services import stats_service

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/centro/{centro_id}")
async def websocket_centro(
    websocket: WebSocket,
    centro_id: int,
    token: str = Query(None)
):
    """
    WebSocket connection for a specific voting center.
    
    Receives real-time updates about:
    - New verifications
    - Statistics updates
    - Alerts
    """
    manager = get_ws_manager()
    
    # TODO: Validate token and get user info
    user_info = {
        "centro_id": centro_id,
        "nombre": f"Operador Centro {centro_id}"
    }
    
    channel = f"centro_{centro_id}"
    
    try:
        await manager.connect(websocket, channel, user_info)
        
        # Send initial stats
        try:
            from api.services.db_service import SessionLocal
            db = SessionLocal()
            stats = stats_service.get_centro_stats(db, centro_id)
            db.close()
            
            await manager.send_personal_message({
                "tipo": "STATS_UPDATE",
                "data": stats
            }, websocket)
        except Exception as e:
            print(f"Error sending initial stats: {e}")
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                # Handle ping/pong for keep-alive
                if message.get("tipo") == "PING":
                    await manager.send_personal_message({
                        "tipo": "PONG",
                        "timestamp": message.get("timestamp")
                    }, websocket)
                
            except WebSocketDisconnect:
                break
            except json.JSONDecodeError:
                pass
            except Exception as e:
                print(f"WebSocket error: {e}")
                break
    
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket, channel)


@router.websocket("/ws/global")
async def websocket_global(
    websocket: WebSocket,
    token: str = Query(None)
):
    """
    Global WebSocket connection for admins.
    
    Receives all events from all centers.
    """
    manager = get_ws_manager()
    
    # TODO: Validate admin token
    user_info = {
        "rol": "ADMIN",
        "nombre": "Administrador"
    }
    
    try:
        await manager.connect(websocket, "global", user_info)
        
        # Send initial global stats
        try:
            from api.services.db_service import SessionLocal
            db = SessionLocal()
            stats = stats_service.get_global_stats(db)
            db.close()
            
            await manager.send_personal_message({
                "tipo": "STATS_UPDATE",
                "data": stats
            }, websocket)
        except Exception as e:
            print(f"Error sending initial global stats: {e}")
        
        # Keep connection alive
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                if message.get("tipo") == "PING":
                    await manager.send_personal_message({
                        "tipo": "PONG"
                    }, websocket)
                
            except WebSocketDisconnect:
                break
            except Exception:
                break
    
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket, "global")


@router.get("/api/ws/status")
def get_websocket_status():
    """
    Get WebSocket connection status (for debugging).
    """
    manager = get_ws_manager()
    
    return {
        "global_connections": manager.get_active_connections_count("global"),
        "total_connections": manager.get_active_connections_count(),
        "connected_users": manager.get_connected_users()
    }
