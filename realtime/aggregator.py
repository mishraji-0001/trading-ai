"""Aggregate live data from multiple sources."""
from typing import Dict, Any, List, Optional
from datetime import datetime

from realtime.streamer import streamer
from data import fetcher, indicators


def get_stock_snapshot(symbol: str) -> Dict[str, Any]:
    """Get complete snapshot for a stock."""
    result = {"symbol": symbol, "timestamp": datetime.now().isoformat()}

    live = streamer.get_price(symbol)
    if live:
        result["live_price"] = live["price"]
        result["change_pct"] = live.get("change_pct", 0)
    else:
        try:
            df = fetcher.get_stock_data(symbol, period="1d")
            if df is not None and not df.empty:
                result["live_price"] = float(df["Close"].iloc[-1])
                if len(df) > 1:
                    prev = float(df["Close"].iloc[-2])
                    result["change_pct"] = round(((result["live_price"] - prev) / prev) * 100, 2)
        except Exception:
            result["live_price"] = None

    try:
        df = fetcher.get_stock_data(symbol, period="1mo")
        if df is not None and not df.empty:
            closes = df["Close"].tolist()
            result["sma_20"] = round(sum(closes[-20:]) / min(20, len(closes[-20:])), 2)
            result["high_52w"] = round(float(df["High"].max()), 2)
            result["low_52w"] = round(float(df["Low"].min()), 2)
            result["volume"] = int(df["Volume"].iloc[-1]) if "Volume" in df.columns else 0
    except Exception:
        pass

    return result


def get_market_overview() -> Dict[str, Any]:
    """Get NIFTY/SENSEX overview."""
    indices = {
        "^NSEI": "NIFTY 50",
        "^BSESN": "SENSEX",
        "^NSEBANK": "NIFTY BANK"
    }

    result = {"indices": [], "timestamp": datetime.now().isoformat()}

    for symbol, name in indices.items():
        try:
            info = fetcher.get_stock_info(symbol)
            if info:
                result["indices"].append({
                    "symbol": symbol,
                    "name": name,
                    "price": info.get("currentPrice") or info.get("regularMarketPrice"),
                    "change_pct": info.get("regularMarketChangePercent", 0)
                })
        except Exception:
            result["indices"].append({"symbol": symbol, "name": name, "error": "unavailable"})

    return result


def get_batch_snapshots(symbols: List[str]) -> List[Dict]:
    """Get snapshots for multiple symbols."""
    return [get_stock_snapshot(s) for s in symbols[:50]]


aggregator = type('Aggregator', (), {
    'get_stock_snapshot': staticmethod(get_stock_snapshot),
    'get_market_overview': staticmethod(get_market_overview),
    'get_batch_snapshots': staticmethod(get_batch_snapshots)
})()
