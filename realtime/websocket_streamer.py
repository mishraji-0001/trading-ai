"""
WebSocket real-time streaming - replaces SSE with bidirectional WS.
Falls back to SSE for clients that don't support WebSocket.
"""
import json
import time
import threading
from datetime import datetime
from typing import Dict, Set, Callable, Optional
try:
    from flask_sock import Sock
    HAS_SOCK = True
except ImportError:
    HAS_SOCK = False
from data.fetcher import get_stock_data


class WebSocketStreamer:
    def __init__(self):
        self.clients: Dict[str, Set] = {}
        self.subscriptions: Dict[str, Set[str]] = {}
        self._running = False
        self._thread = None
        self._lock = threading.Lock()
        self._update_interval = 3.579 / 1000  # 0.003579s
        self._callbacks: Dict[str, Callable] = {}

    def register_client(self, client_id: str, ws=None):
        with self._lock:
            self.clients[client_id] = {'ws': ws, 'connected': True, 'last_seen': time.time()}
            if client_id not in self.subscriptions:
                self.subscriptions[client_id] = set()

    def unregister_client(self, client_id: str):
        with self._lock:
            self.clients.pop(client_id, None)
            self.subscriptions.pop(client_id, None)

    def subscribe(self, client_id: str, symbols: list):
        with self._lock:
            if client_id not in self.subscriptions:
                self.subscriptions[client_id] = set()
            self.subscriptions[client_id].update(symbols)

    def unsubscribe(self, client_id: str, symbols: list):
        with self._lock:
            if client_id in self.subscriptions:
                self.subscriptions[client_id] -= set(symbols)

    def broadcast(self, channel: str, data: dict):
        msg = json.dumps({'channel': channel, 'data': data, 'ts': datetime.now().isoformat()})
        dead = []
        with self._lock:
            for cid, client in self.clients.items():
                if not client['connected']:
                    continue
                ws = client.get('ws')
                if ws:
                    try:
                        ws.send(msg)
                    except Exception:
                        dead.append(cid)
                else:
                    if not hasattr(client, 'queue'):
                        client['queue'] = []
                    client['queue'].append(msg)
                    if len(client['queue']) > 100:
                        client['queue'] = client['queue'][-50:]
        for cid in dead:
            self.unregister_client(cid)

    def send_to_client(self, client_id: str, channel: str, data: dict):
        msg = json.dumps({'channel': channel, 'data': data, 'ts': datetime.now().isoformat()})
        with self._lock:
            client = self.clients.get(client_id)
            if client and client.get('ws'):
                try:
                    client['ws'].send(msg)
                except Exception:
                    self.unregister_client(client_id)

    def get_client_count(self):
        with self._lock:
            return len([c for c in self.clients.values() if c.get('connected')])

    def get_subscriptions_count(self):
        with self._lock:
            return sum(len(s) for s in self.subscriptions.values())

    def start_streaming(self, interval=None):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._stream_loop, args=(interval or self._update_interval,), daemon=True)
        self._thread.start()

    def stop_streaming(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)

    def _stream_loop(self, interval):
        while self._running:
            try:
                with self._lock:
                    all_symbols = set()
                    for subs in self.subscriptions.values():
                        all_symbols.update(subs)

                for symbol in all_symbols:
                    try:
                        hist = get_stock_data(symbol, period='1d', interval='1m')
                        if hist is not None and len(hist) > 0:
                            last = hist.iloc[-1]
                            data = {
                                'symbol': symbol,
                                'price': round(float(last['Close']), 2),
                                'volume': int(last['Volume']),
                                'open': round(float(last['Open']), 2),
                                'high': round(float(last['High']), 2),
                                'low': round(float(last['Low']), 2),
                                'change': round(float(last['Close'] - hist.iloc[0]['Open']), 2),
                                'change_pct': round(float((last['Close'] - hist.iloc[0]['Open']) / hist.iloc[0]['Open'] * 100), 2),
                            }
                            self.broadcast(f'quote:{symbol}', data)
                    except Exception:
                        pass

                self.broadcast('heartbeat', {
                    'clients': self.get_client_count(),
                    'subscriptions': self.get_subscriptions_count(),
                    'uptime': time.time(),
                })
            except Exception:
                pass
            time.sleep(interval)


ws_streamer = WebSocketStreamer()


def setup_websocket(app):
    if not HAS_SOCK:
        return ws_streamer

    sock = Sock(app)

    @sock.route('/ws')
    def ws_handler(ws):
        import uuid
        client_id = str(uuid.uuid4())[:8]
        ws_streamer.register_client(client_id, ws)
        try:
            ws.send(json.dumps({
                'type': 'connected',
                'client_id': client_id,
                'message': 'Connected to Trading AI WebSocket',
                'channels': ['heartbeat'],
            }))
            while True:
                msg = ws.receive(timeout=1)
                if msg is None:
                    continue
                try:
                    data = json.loads(msg)
                    action = data.get('action', '')
                    if action == 'subscribe':
                        symbols = data.get('symbols', [])
                        ws_streamer.subscribe(client_id, symbols)
                        ws.send(json.dumps({'type': 'subscribed', 'symbols': symbols}))
                    elif action == 'unsubscribe':
                        symbols = data.get('symbols', [])
                        ws_streamer.unsubscribe(client_id, symbols)
                        ws.send(json.dumps({'type': 'unsubscribed', 'symbols': symbols}))
                    elif action == 'ping':
                        ws.send(json.dumps({'type': 'pong', 'ts': datetime.now().isoformat()}))
                    elif action == 'get_quote':
                        symbol = data.get('symbol', '')
                        hist = get_stock_data(symbol, period='5d')
                        if hist is not None and len(hist) > 0:
                            last = hist.iloc[-1]
                            ws.send(json.dumps({
                                'type': 'quote',
                                'data': {
                                    'symbol': symbol,
                                    'price': round(float(last['Close']), 2),
                                    'volume': int(last['Volume']),
                                    'open': round(float(last['Open']), 2),
                                    'high': round(float(last['High']), 2),
                                    'low': round(float(last['Low']), 2),
                                }
                            }))
                except json.JSONDecodeError:
                    pass
        except Exception:
            pass
        finally:
            ws_streamer.unregister_client(client_id)

    ws_streamer.start_streaming()
    return ws_streamer


def get_ws_stats():
    return {
        'connected_clients': ws_streamer.get_client_count(),
        'total_subscriptions': ws_streamer.get_subscriptions_count(),
        'streaming_active': ws_streamer._running,
        'update_interval_ms': ws_streamer._update_interval * 1000,
        'protocol': 'WebSocket (flask-sock)',
        'fallback': 'SSE (/api/stream)',
    }
