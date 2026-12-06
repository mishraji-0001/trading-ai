"""Server-Sent Events for live streaming."""
import json
import queue
import threading
from typing import Dict, Set, Optional
from datetime import datetime


class SSEManager:
    """Manages Server-Sent Events connections."""

    def __init__(self):
        self._clients: Dict[str, queue.Queue] = {}
        self._lock = threading.Lock()

    def create_client(self, client_id: str) -> queue.Queue:
        q = queue.Queue(maxsize=100)
        with self._lock:
            self._clients[client_id] = q
        return q

    def remove_client(self, client_id: str):
        with self._lock:
            self._clients.pop(client_id, None)

    def broadcast(self, event: str, data: any):
        message = self._format_message(event, data)
        with self._lock:
            dead = []
            for cid, q in self._clients.items():
                try:
                    q.put_nowait(message)
                except queue.Full:
                    dead.append(cid)
            for d in dead:
                self._clients.pop(d, None)

    def send_to(self, client_id: str, event: str, data: any):
        with self._lock:
            q = self._clients.get(client_id)
        if q:
            try:
                q.put_nowait(self._format_message(event, data))
            except queue.Full:
                pass

    def _format_message(self, event: str, data: any) -> str:
        if isinstance(data, dict):
            data = json.dumps(data)
        return f"event: {event}\ndata: {data}\n\n"

    @property
    def client_count(self) -> int:
        return len(self._clients)

    def generate(self, client_id: str):
        """Generator for Flask streaming response."""
        q = self.create_client(client_id)
        try:
            while True:
                try:
                    message = q.get(timeout=30)
                    yield message
                except queue.Empty:
                    yield ": keepalive\n\n"
        except GeneratorExit:
            self.remove_client(client_id)

    def send_price_update(self, data: Dict):
        self.broadcast("price", data)

    def send_alert(self, data: Dict):
        self.broadcast("alert", data)

    def send_signal(self, data: Dict):
        self.broadcast("signal", data)


sse_manager = SSEManager()
