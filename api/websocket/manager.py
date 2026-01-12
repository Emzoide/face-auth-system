"""
WebSocket Manager
Handles real-time connections for live monitoring.
"""
from typing import Dict, List, Set
from fastapi import WebSocket
import asyncio
import json
from datetime import datetime


class ConnectionManager:
    """
    Manages WebSocket connections organized by channels (centers).
    """
    
    def __init__(self):
        # Active connections by channel
        self.active_connections: Dict[str, List[WebSocket]] = {
            "global": []  # Global channel for admins
        }
        # Track connected user info
        self.connection_info: Dict[WebSocket, dict] = {}
    
    async def connect(self, websocket: WebSocket, channel: str, user_info: dict = None):
        """
        Accept a new WebSocket connection and add to channel.
        """
        await websocket.accept()
        
        if channel not in self.active_connections:
            self.active_connections[channel] = []
        
        self.active_connections[channel].append(websocket)
        
        if user_info:
            self.connection_info[websocket] = {
                **user_info,
                "connected_at": datetime.utcnow().isoformat(),
                "channel": channel
            }
        
        # Notify global channel about new connection
        if channel != "global":
            await self.broadcast_to_channel("global", {
                "tipo": "OPERADOR_CONECTADO",
                "data": {
                    "canal": channel,
                    "usuario": user_info.get("nombre") if user_info else "Unknown",
                    "timestamp": datetime.utcnow().isoformat()
                }
            })
    
    def disconnect(self, websocket: WebSocket, channel: str):
        """
        Remove a WebSocket connection from channel.
        """
        if channel in self.active_connections:
            if websocket in self.active_connections[channel]:
                self.active_connections[channel].remove(websocket)
        
        user_info = self.connection_info.pop(websocket, None)
        
        # Notify about disconnection (fire and forget)
        if channel != "global" and user_info:
            asyncio.create_task(self.broadcast_to_channel("global", {
                "tipo": "OPERADOR_DESCONECTADO",
                "data": {
                    "canal": channel,
                    "usuario": user_info.get("nombre", "Unknown"),
                    "timestamp": datetime.utcnow().isoformat()
                }
            }))
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """
        Send message to a specific connection.
        """
        try:
            await websocket.send_json(message)
        except Exception:
            pass  # Connection might be closed
    
    async def broadcast_to_channel(self, channel: str, message: dict):
        """
        Broadcast message to all connections in a channel.
        """
        if channel not in self.active_connections:
            return
        
        disconnected = []
        for connection in self.active_connections[channel]:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)
        
        # Clean up disconnected
        for conn in disconnected:
            self.disconnect(conn, channel)
    
    async def broadcast_global(self, message: dict):
        """
        Broadcast to global channel (admins).
        """
        await self.broadcast_to_channel("global", message)
    
    async def broadcast_verificacion(self, centro_id: int, verificacion_data: dict):
        """
        Broadcast a new verification event.
        """
        message = {
            "tipo": "NUEVA_VERIFICACION",
            "data": verificacion_data,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Send to specific center channel
        channel = f"centro_{centro_id}"
        await self.broadcast_to_channel(channel, message)
        
        # Also send to global
        await self.broadcast_global(message)
    
    async def broadcast_stats_update(self, centro_id: int, stats: dict):
        """
        Broadcast updated statistics.
        """
        message = {
            "tipo": "STATS_UPDATE",
            "data": stats,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        channel = f"centro_{centro_id}"
        await self.broadcast_to_channel(channel, message)
        await self.broadcast_global(message)
    
    async def broadcast_alerta(self, alerta_data: dict, centro_id: int = None):
        """
        Broadcast an alert.
        """
        message = {
            "tipo": "ALERTA",
            "data": alerta_data,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if centro_id:
            channel = f"centro_{centro_id}"
            await self.broadcast_to_channel(channel, message)
        
        await self.broadcast_global(message)
    
    def get_active_connections_count(self, channel: str = None) -> int:
        """
        Get count of active connections.
        """
        if channel:
            return len(self.active_connections.get(channel, []))
        return sum(len(conns) for conns in self.active_connections.values())
    
    def get_connected_users(self, channel: str = None) -> List[dict]:
        """
        Get info about connected users.
        """
        users = []
        connections = self.active_connections.get(channel, []) if channel else []
        
        if not channel:
            for ch_conns in self.active_connections.values():
                connections.extend(ch_conns)
        
        for conn in connections:
            if conn in self.connection_info:
                users.append(self.connection_info[conn])
        
        return users


# Global instance
manager = ConnectionManager()


def get_ws_manager() -> ConnectionManager:
    """
    Get the WebSocket connection manager instance.
    """
    return manager
