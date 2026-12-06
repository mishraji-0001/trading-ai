"""Live price streaming from yfinance."""
import threading
import time
from typing import Dict, List, Callable, Optional
from datetime import datetime

try:
    import yfinance as yf
    HAS_YF = True
except ImportError:
    HAS_YF = False


class PriceStreamer:
    """Streams live prices for watchlist symbols."""

    def __init__(self):
        self._symbols: List[str] = []
        self._callbacks: List[Callable] = []
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._interval = 30  # seconds
        self._last_prices: Dict[str, float] = {}

    def set_symbols(self, symbols: List[str]):
        self._symbols = list(set(symbols))

    def add_symbol(self, symbol: str):
        if symbol not in self._symbols:
            self._symbols.append(symbol)

    def remove_symbol(self, symbol: str):
        if symbol in self._symbols:
            self._symbols.remove(symbol)

    def on_price_update(self, callback: Callable):
        self._callbacks.append(callback)

    def start(self, interval: int = 30):
        if self._running:
            return
        self._interval = interval
        self._running = True
        self._thread = threading.Thread(target=self._stream_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)

    def _stream_loop(self):
        while self._running and self._symbols:
            try:
                self._fetch_prices()
            except Exception as e:
                print(f"[Streamer] Error: {e}")
            time.sleep(self._interval)

    def _fetch_prices(self):
        if not HAS_YF or not self._symbols:
            return

        for symbol in self._symbols:
            try:
                ticker = yf.Ticker(symbol)
                info = ticker.fast_info
                price = getattr(info, 'last_price', None)
                if price is None:
                    hist = ticker.history(period="1d", interval="1m")
                    if not hist.empty:
                        price = float(hist["Close"].iloc[-1])

                if price is not None:
                    old_price = self._last_prices.get(symbol)
                    change = 0
                    if old_price and old_price > 0:
                        change = ((price - old_price) / old_price) * 100

                    self._last_prices[symbol] = price
                    update = {
                        "symbol": symbol,
                        "price": float(price),
                        "change_pct": round(change, 2),
                        "timestamp": datetime.now().isoformat()
                    }
                    for cb in self._callbacks:
                        try:
                            cb(update)
                        except Exception:
                            pass
            except Exception:
                pass

    def get_price(self, symbol: str) -> Optional[Dict]:
        price = self._last_prices.get(symbol)
        if price:
            return {"symbol": symbol, "price": price, "timestamp": datetime.now().isoformat()}
        return None

    def get_all_prices(self) -> Dict[str, float]:
        return dict(self._last_prices)

    @property
    def is_running(self) -> bool:
        return self._running


streamer = PriceStreamer()
