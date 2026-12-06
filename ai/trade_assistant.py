"""AI Trade Assistant - real-time conversational insights for any stock."""
import math
from typing import Dict, Any, List
from data import fetcher, indicators


def get_trade_assistant(symbol: str) -> Dict[str, Any]:
    """Generate AI-powered trading insights for a stock."""
    try:
        df = fetcher.get_stock_data(symbol, period="3mo")
        if df is None or df.empty:
            return {"error": "No data available", "symbol": symbol}

        close = df["Close"].tolist()
        high = df["High"].tolist()
        low = df["Low"].tolist()
        volume = df["Volume"].tolist()
        n = len(close)
        if n < 10:
            return {"error": "Insufficient data", "symbol": symbol}

        current = close[-1]
        prev = close[-2] if n > 1 else current
        change_pct = ((current - prev) / prev) * 100 if prev else 0

        # Trend detection
        sma5 = sum(close[-5:]) / 5
        sma10 = sum(close[-10:]) / 10
        sma20 = sum(close[-20:]) / 20 if n >= 20 else sma10
        sma50 = sum(close[-50:]) / 50 if n >= 50 else sma20

        if current > sma5 > sma10 > sma20:
            trend = "strong_uptrend"
            trend_desc = "Strong Uptrend - all moving averages aligned bullish"
        elif current > sma20:
            trend = "uptrend"
            trend_desc = "Uptrend - price above 20-day average"
        elif current < sma5 < sma10 < sma20:
            trend = "strong_downtrend"
            trend_desc = "Strong Downtrend - all moving averages aligned bearish"
        elif current < sma20:
            trend = "downtrend"
            trend_desc = "Downtrend - price below 20-day average"
        else:
            trend = "sideways"
            trend_desc = "Sideways - price oscillating around averages"

        # Momentum (RSI approximation)
        gains, losses = [], []
        for i in range(max(1, n - 14), n):
            diff = close[i] - close[i - 1]
            gains.append(diff if diff > 0 else 0)
            losses.append(-diff if diff < 0 else 0)
        avg_gain = sum(gains) / 14
        avg_loss = sum(losses) / 14
        rs = avg_gain / avg_loss if avg_loss > 0 else 100
        rsi = 100 - (100 / (1 + rs))

        # Volatility
        returns = [(close[i] - close[i - 1]) / close[i - 1] for i in range(max(1, n - 20), n) if close[i - 1]]
        volatility = (sum(r ** 2 for r in returns) / max(len(returns), 1)) ** 0.5

        # Volume analysis
        avg_vol = sum(volume[-20:]) / min(20, n)
        vol_ratio = volume[-1] / avg_vol if avg_vol > 0 else 1

        # Support/Resistance
        recent_low = min(low[-20:]) if n >= 20 else min(low)
        recent_high = max(high[-20:]) if n >= 20 else max(high)
        support = round(recent_low, 2)
        resistance = round(recent_high, 2)

        # Generate insights
        insights = []
        signals = {"buy": 0, "sell": 0, "hold": 0}

        # Trend insight
        insights.append({"category": "Trend", "text": trend_desc, "importance": "high"})

        # RSI insight
        if rsi > 70:
            insights.append({"category": "Momentum", "text": f"RSI at {rsi:.0f} - Overbought zone. Consider booking profits or waiting for pullback.", "importance": "high"})
            signals["sell"] += 2
        elif rsi < 30:
            insights.append({"category": "Momentum", "text": f"RSI at {rsi:.0f} - Oversold zone. Potential buying opportunity.", "importance": "high"})
            signals["buy"] += 2
        elif rsi > 50:
            insights.append({"category": "Momentum", "text": f"RSI at {rsi:.0f} - Bullish momentum.", "importance": "medium"})
            signals["buy"] += 1
        else:
            insights.append({"category": "Momentum", "text": f"RSI at {rsi:.0f} - Bearish momentum.", "importance": "medium"})
            signals["sell"] += 1

        # Volume insight
        if vol_ratio > 2:
            insights.append({"category": "Volume", "text": f"Volume {vol_ratio:.1f}x average - unusual activity. Watch for breakout/breakdown.", "importance": "high"})
        elif vol_ratio > 1.5:
            insights.append({"category": "Volume", "text": f"Volume {vol_ratio:.1f}x average - above normal interest.", "importance": "medium"})

        # Price position insight
        price_range = recent_high - recent_low
        if price_range > 0:
            position = (current - recent_low) / price_range * 100
            if position > 80:
                insights.append({"category": "Position", "text": f"Price near 20-day high ({position:.0f}% of range). Watch for resistance at ₹{resistance}.", "importance": "medium"})
                signals["sell"] += 1
            elif position < 20:
                insights.append({"category": "Position", "text": f"Price near 20-day low ({position:.0f}% of range). Support at ₹{support}.", "importance": "medium"})
                signals["buy"] += 1

        # Volatility insight
        if volatility > 0.03:
            insights.append({"category": "Volatility", "text": f"High volatility ({volatility * 100:.1f}%) - use wider stop losses.", "importance": "medium"})
        elif volatility < 0.01:
            insights.append({"category": "Volatility", "text": f"Low volatility ({volatility * 100:.1f}%) - potential breakout setup.", "importance": "low"})

        # Trend alignment
        if trend == "strong_uptrend" and rsi < 70:
            insights.append({"category": "Setup", "text": "Trend + momentum aligned bullish. Consider buying on dips to SMA10.", "importance": "high"})
            signals["buy"] += 1
        elif trend == "strong_downtrend" and rsi > 30:
            insights.append({"category": "Setup", "text": "Trend + momentum aligned bearish. Consider selling on rallies.", "importance": "high"})
            signals["sell"] += 1

        # Overall signal
        total = signals["buy"] + signals["sell"] + signals["hold"]
        if signals["buy"] > signals["sell"] + 1:
            overall = "BUY"
            confidence = min(90, 50 + (signals["buy"] - signals["sell"]) * 10)
        elif signals["sell"] > signals["buy"] + 1:
            overall = "SELL"
            confidence = min(90, 50 + (signals["sell"] - signals["buy"]) * 10)
        else:
            overall = "HOLD"
            confidence = 50

        # Key levels
        stop_loss = round(current * 0.97, 2)
        target_1 = round(current * 1.03, 2)
        target_2 = round(current * 1.05, 2)

        return {
            "symbol": symbol,
            "current_price": round(current, 2),
            "change_pct": round(change_pct, 2),
            "overall_signal": overall,
            "confidence": confidence,
            "trend": trend,
            "rsi": round(rsi, 1),
            "volatility": round(volatility * 100, 2),
            "volume_ratio": round(vol_ratio, 1),
            "support": support,
            "resistance": resistance,
            "stop_loss": stop_loss,
            "target_1": target_1,
            "target_2": target_2,
            "insights": insights,
            "summary": _generate_summary(overall, trend, rsi, vol_ratio, support, resistance),
        }
    except Exception as e:
        return {"error": str(e), "symbol": symbol}


def _generate_summary(signal: str, trend: str, rsi: float, vol_ratio: float,
                      support: float, resistance: float) -> str:
    trend_word = trend.replace("_", " ")
    if signal == "BUY":
        return f"AI recommends BUYING. {trend_word.title()} with RSI at {rsi:.0f}. Support at ₹{support}, targets ₹{resistance}. Risk:reward favorable."
    elif signal == "SELL":
        return f"AI recommends SELLING. {trend_word.title()} with RSI at {rsi:.0f}. Resistance at ₹{resistance}, support at ₹{support}."
    else:
        return f"AI recommends HOLDING. {trend_word.title()} with RSI at {rsi:.0f}. Wait for clearer signal. Watch ₹{support} (support) and ₹{resistance} (resistance)."


trade_assistant = {"get_insights": get_trade_assistant}
