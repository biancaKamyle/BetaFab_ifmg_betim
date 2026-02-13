from typing import List
from fastapi import WebSocket
import asyncio
import time

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.last_message: str | None = None
        self.last_message_time: float = 0.0
        self.new_message_event: asyncio.Event = asyncio.Event()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        try:
            self.active_connections.remove(websocket)
        except ValueError:
            pass

    async def broadcast(self, message: str):
        # store last message and notify any waiters
        self.last_message = message
        self.last_message_time = time.time()
        try:
            self.new_message_event.set()
        except Exception:
            pass

        for connection in list(self.active_connections):
            try:
                await connection.send_text(message)
            except Exception:
                # Handle disconnected clients that weren't properly removed
                try:
                    self.active_connections.remove(connection)
                except Exception:
                    pass

manager = ConnectionManager()
