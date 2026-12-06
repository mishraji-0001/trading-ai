"""Market Regime Detector - identifies Bull/Bear/Sideways and suggests strategies."""
import math
from typing import Dict, Any, List
from data import fetcher


def detect_regime(symbol: str) -> Dict[str, Any]:
    """Detect current market regime for a stock."""
    try:
        df = fetcher.get_stock_data(symbol, period="6mo")
        if df is None or df.empty:
            return {"error": "No data"}

        close = df["Close"].tolist()
        high = df["High"].tolist()
        low = df["Low"].tolist()
        volume = df["Volume"].tolist()
        n = len(close)
        if n < 50:
            return {"error": "Need at least 50 data points"}

        current = close[-1]

        # Moving averages
        sma20 = sum(close[-20:]) / 20
        sma50 = sum(close[-50:]) / 50 if n >= 50 else sma20
        sma100 = sum(close[-100:]) / 100 if n >= 100 else sma50
        ema20 = _ema(close, 20)[-1]
        ema50 = _ema(close, 50)[-1] if n >= 50 else ema20

        # Trend strength via ADX approximation
        plus_dm, minus_dm = [], []
        tr_list = []
        for i in range(1, min(15, n)):
            up = high[-i] - high[-(i + 1)]
            down = low[-(i + 1)] - low[-i]
            plus_dm.append(max(up, 0) if up > down else 0)
            minus_dm.append(max(down, 0) if down > up else 0)
            tr_list.append(max(high[-i] - low[-i], abs(high[-i] - close[-(i + 1)]), abs(low[-i] - close[-(i + 1)])))

        avg_tr = sum(tr_list) / len(tr_list) if tr_list else 1
        avg_plus = sum(plus_dm) / len(plus_dm) if plus_dm else 0
        avg_minus = sum(minus_dm) / len(minus_dm) if minus_dm else 0
        di_plus = (avg_plus / avg_tr * 100) if avg_tr else 0
        di_minus = (avg_minus / avg_tr * 100) if avg_tr else 0
        dx = abs(di_plus - di_minus) / (di_plus + di_minus) * 100 if (di_plus + di_minus) else 0

        # Volatility regime
        returns = [(close[i] - close[i - 1]) / close[i - 1] for i in range(max(1, n - 20), n)]
        vol_20 = (sum(r ** 2 for r in returns) / len(returns)) ** 0.5 if returns else 0
        returns_60 = [(close[i] - close[i - 1]) / close[i - 1] for i in range(max(1, n - 60), n)]
        vol_60 = (sum(r ** 2 for r in returns_60) / len(returns_60)) ** 0.5 if returns_60 else 0

        vol_ratio = vol_20 / vol_60 if vol_60 > 0 else 1

        # Price position
        period_high = max(high[-50:])
        period_low = min(low[-50:])
        price_range = period_high - period_low
        price_position = (current - period_low) / price_range * 100 if price_range > 0 else 50

        # Detect regime
        ma_alignment = (current > sma20 > sma50) or (current < sma20 < sma50)
        strong_trend = dx > 25

        if current > sma20 > sma50 and strong_trend:
            regime = "BULL"
            confidence = min(95, 60 + dx)
            description = "Strong Bull Market"
        elif current > sma20 and price_position > 60:
            regime = "BULL"
            confidence = min(85, 50 + dx)
            description = "Moderate Bull"
        elif current < sma20 < sma50 and strong_trend:
            regime = "BEAR"
            confidence = min(95, 60 + dx)
            description = "Strong Bear Market"
        elif current < sma20 and price_position < 40:
            regime = "BEAR"
            confidence = min(85, 50 + dx)
            description = "Moderate Bear"
        else:
            regime = "SIDEWAYS"
            confidence = min(85, 60 + (100 - dx))
            description = "Range-bound / Consolidation"

        # Strategy suggestions per regime
        strategies = _get_strategies(regime, rsi_approx(close), vol_ratio, current, sma20, sma50)

        return {
            "symbol": symbol,
            "regime": regime,
            "confidence": round(confidence, 1),
            "description": description,
            "current_price": round(current, 2),
            "trend_strength": round(dx, 1),
            "volatility_regime": "HIGH" if vol_ratio > 1.5 else "NORMAL" if vol_ratio > 0.7 else "LOW",
            "volatility_ratio": round(vol_ratio, 2),
            "price_position": round(price_position, 1),
            "moving_averages": {
                "SMA20": round(sma20, 2),
                "SMA50": round(sma50, 2),
                "SMA100": round(sma100, 2),
                "EMA20": round(ema20, 2),
            },
            "di_plus": round(di_plus, 1),
            "di_minus": round(di_minus, 1),
            "strategies": strategies,
        }
    except Exception as e:
        return {"error": str(e)}


def _ema(data: list, period: int) -> list:
    ema = [data[0]]
    k = 2 / (period + 1)
    for i in range(1, len(data)):
        ema.append(data[i] * k + ema[-1] * (1 - k))
    return ema


def _rsi_approx(close: list) -> float:
    n = len(close)
    gains, losses = [], []
    for i in range(max(1, n - 14), n):
        d = close[i] - close[i - 1]
        gains.append(d if d > 0 else 0)
        losses.append(-d if d < 0 else 0)
    ag = sum(gains) / 14
    al = sum(losses) / 14
    rs = ag / al if al > 0 else 100
    return 100 - (100 / (1 + rs))


def _get_strategies(regime: str, rsi: float, vol_ratio: float,
                    price: float, sma20: float, sma50: float) -> List[Dict[str, str]]:
    if regime == "BULL":
        return [
            {"name": "Trend Following", "action": "Buy dips to SMA20/SMA50", "risk": "Use trailing stop at SMA20"},
            {"name": "Momentum", "action": "Buy breakout above recent high", "risk": "Exit if RSI > 80"},
            {"name": "Swing Trade", "action": "Buy near SMA20, target 5% above", "risk": "Stop loss below SMA50"},
        ]
    elif regime == "BEAR":
        return [
            {"name": "Short Selling", "action": "Short on rallies to SMA20", "risk": "Cover if price closes above SMA50"},
            {"name": "Put Options", "action": "Buy puts with 30-45 DTE", "risk": "Max loss = premium paid"},
            {"name": "Cash", "action": "Stay in cash, wait for regime change", "risk": "Miss potential bounce"},
        ]
    else:
        return [
            {"name": "Range Trading", "action": "Buy at support, sell at resistance", "risk": "Exit if breakout/breakdown"},
            {"name": "Mean Reversion", "action": "Buy when oversold (RSI < 30), sell when overbought", "risk": "Tight stop loss"},
            {"name": "Iron Condor (F&O)", "action": "Sell strangles near range boundaries", "risk": "Defined risk with options"},
        ]


regime_detector = {"detect": detect_regime}
