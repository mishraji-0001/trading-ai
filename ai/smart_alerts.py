"""Smart Alerts - AI-powered alerts that fire based on significance, not just price."""
import math
from typing import Dict, Any, List
from data import fetcher


def check_smart_alerts(symbol: str) -> Dict[str, Any]:
    """Analyze and generate smart alerts based on AI conditions."""
    try:
        df = fetcher.get_stock_data(symbol, period="3mo")
        if df is None or df.empty:
            return {"error": "No data", "alerts": []}

        close = df["Close"].tolist()
        high = df["High"].tolist()
        low = df["Low"].tolist()
        volume = df["Volume"].tolist()
        n = len(close)
        if n < 20:
            return {"error": "Need more data", "alerts": []}

        current = close[-1]
        alerts = []

        # 1. Volume Spike Alert
        avg_vol = sum(volume[-20:]) / 20
        vol_ratio = volume[-1] / avg_vol if avg_vol > 0 else 1
        if vol_ratio > 3:
            alerts.append({
                "type": "VOLUME_SPIKE", "severity": "HIGH",
                "title": f"Extreme Volume: {vol_ratio:.1f}x average",
                "message": f"Volume is {vol_ratio:.1f}x the 20-day average. This is unusual activity that often precedes major moves.",
                "action": "Watch for breakout/breakdown confirmation"
            })
        elif vol_ratio > 2:
            alerts.append({
                "type": "VOLUME_SPIKE", "severity": "MEDIUM",
                "title": f"High Volume: {vol_ratio:.1f}x average",
                "message": f"Volume is {vol_ratio:.1f}x normal. Increased institutional interest.",
                "action": "Monitor for trend continuation"
            })

        # 2. Price Breakout/Breakdown
        high_20 = max(high[-20:])
        low_20 = min(low[-20:])
        if current > high_20 * 0.99:
            alerts.append({
                "type": "BREAKOUT", "severity": "HIGH",
                "title": f"20-Day High Breakout: ₹{current}",
                "message": f"Price broke above 20-day high of ₹{high_20:.2f}. Strong bullish signal.",
                "action": "Consider buying with stop below breakout level"
            })
        elif current < low_20 * 1.01:
            alerts.append({
                "type": "BREAKDOWN", "severity": "HIGH",
                "title": f"20-Day Low Breakdown: ₹{current}",
                "message": f"Price broke below 20-day low of ₹{low_20:.2f}. Bearish signal.",
                "action": "Consider selling or tightening stops"
            })

        # 3. RSI Extreme
        rsi = _rsi(close)
        if rsi > 80:
            alerts.append({
                "type": "OVERBOUGHT", "severity": "HIGH",
                "title": f"RSI Extremely Overbought: {rsi:.0f}",
                "message": "RSI above 80 indicates extreme overbought conditions. Historically, pullbacks often follow.",
                "action": "Take profits or reduce position size"
            })
        elif rsi > 70:
            alerts.append({
                "type": "OVERBOUGHT", "severity": "MEDIUM",
                "title": f"RSI Overbought: {rsi:.0f}",
                "message": "RSI entering overbought zone. Momentum strong but caution warranted.",
                "action": "Monitor for divergence"
            })
        elif rsi < 20:
            alerts.append({
                "type": "OVERSOLD", "severity": "HIGH",
                "title": f"RSI Extremely Oversold: {rsi:.0f}",
                "message": "RSI below 20 indicates extreme oversold. Potential bounce opportunity.",
                "action": "Look for reversal confirmation to buy"
            })
        elif rsi < 30:
            alerts.append({
                "type": "OVERSOLD", "severity": "MEDIUM",
                "title": f"RSI Oversold: {rsi:.0f}",
                "message": "RSI entering oversold zone. Selling pressure may be exhausting.",
                "action": "Prepare for potential entry"
            })

        # 4. Moving Average Cross
        sma10 = sum(close[-10:]) / 10
        sma20 = sum(close[-20:]) / 20
        sma10_prev = sum(close[-11:-1]) / 10
        sma20_prev = sum(close[-21:-1]) / 20 if n > 20 else sma20

        if sma10 > sma20 and sma10_prev <= sma20_prev:
            alerts.append({
                "type": "GOLDEN_CROSS", "severity": "HIGH",
                "title": "SMA10 crossed above SMA20",
                "message": "Short-term moving average crossed above long-term. Bullish momentum building.",
                "action": "Buy signal - enter or add to position"
            })
        elif sma10 < sma20 and sma10_prev >= sma20_prev:
            alerts.append({
                "type": "DEATH_CROSS", "severity": "HIGH",
                "title": "SMA10 crossed below SMA20",
                "message": "Short-term moving average crossed below long-term. Bearish momentum building.",
                "action": "Sell signal - reduce or exit position"
            })

        # 5. Big Move Alert (>3% in one day)
        if n >= 2:
            daily_return = (current - close[-2]) / close[-2] * 100
            if abs(daily_return) > 5:
                alerts.append({
                    "type": "BIG_MOVE", "severity": "HIGH",
                    "title": f"Extreme Move: {daily_return:+.1f}%",
                    "message": f"Price moved {daily_return:+.1f}% in one session. This is a significant event.",
                    "action": "Investigate cause (earnings/news) before trading"
                })
            elif abs(daily_return) > 3:
                alerts.append({
                    "type": "BIG_MOVE", "severity": "MEDIUM",
                    "title": f"Significant Move: {daily_return:+.1f}%",
                    "message": f"Price moved {daily_return:+.1f}%. Above average volatility.",
                    "action": "Check for catalyst"
                })

        # 6. Volatility Expansion
        returns_5 = [(close[i] - close[i - 1]) / close[i - 1] for i in range(-5, 0)]
        returns_20 = [(close[i] - close[i - 1]) / close[i - 1] for i in range(-20, 0)]
        vol_5 = (sum(r ** 2 for r in returns_5) / 5) ** 0.5
        vol_20 = (sum(r ** 2 for r in returns_20) / 20) ** 0.5
        if vol_5 > vol_20 * 2:
            alerts.append({
                "type": "VOL_EXPANSION", "severity": "MEDIUM",
                "title": "Volatility Expansion Detected",
                "message": "Short-term volatility doubled vs 20-day. Big move incoming.",
                "action": "Prepare for breakout - widen stops"
            })

        # Severity summary
        high_count = sum(1 for a in alerts if a["severity"] == "HIGH")
        medium_count = sum(1 for a in alerts if a["severity"] == "MEDIUM")

        return {
            "symbol": symbol,
            "current_price": round(current, 2),
            "total_alerts": len(alerts),
            "high_severity": high_count,
            "medium_severity": medium_count,
            "alerts": alerts,
            "overall_threat": "HIGH" if high_count >= 2 else "MEDIUM" if high_count >= 1 or medium_count >= 3 else "LOW",
        }
    except Exception as e:
        return {"error": str(e), "alerts": []}


def _rsi(close: list) -> float:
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


smart_alerts_api = {"check": check_smart_alerts}
