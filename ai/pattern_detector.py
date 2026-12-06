"""Candlestick pattern detection engine for Indian stocks."""
from typing import List, Dict, Any


def detect_patterns(o: List[float], h: List[float], l: List[float], c: List[float]) -> List[Dict[str, Any]]:
    """Detect candlestick patterns from OHLC data. Returns list of found patterns."""
    n = len(c)
    if n < 5:
        return []

    patterns = []
    body = [c[i] - o[i] for i in range(n)]
    abs_body = [abs(body[i]) for i in range(n)]
    upper_shadow = [h[i] - max(o[i], c[i]) for i in range(n)]
    lower_shadow = [min(o[i], c[i]) - l[i] for i in range(n)]
    avg_body = sum(abs_body) / max(n, 1)

    def is_bullish(i): return c[i] > o[i]
    def is_bearish(i): return c[i] < o[i]
    def body_range(i): return h[i] - l[i]

    for i in range(2, n):
        rng = body_range(i)
        if rng == 0:
            continue

        # Doji
        if abs_body[i] < rng * 0.1:
            patterns.append({
                "index": i, "name": "Doji", "type": "neutral",
                "signal": "NEUTRAL", "confidence": 70,
                "description": "Indecision candle with very small body"
            })

        # Hammer (bullish reversal)
        if (lower_shadow[i] > abs_body[i] * 2 and upper_shadow[i] < abs_body[i] * 0.3
                and rng > 0 and is_bearish(i - 1) if i > 0 else False):
            patterns.append({
                "index": i, "name": "Hammer", "type": "bullish",
                "signal": "BUY", "confidence": 65,
                "description": "Long lower shadow after downtrend suggests reversal"
            })

        # Inverted Hammer
        if (upper_shadow[i] > abs_body[i] * 2 and lower_shadow[i] < abs_body[i] * 0.3
                and is_bearish(i - 1) if i > 0 else False):
            patterns.append({
                "index": i, "name": "Inverted Hammer", "type": "bullish",
                "signal": "BUY", "confidence": 55,
                "description": "Long upper shadow after downtrend, potential reversal"
            })

        # Bullish Engulfing
        if i > 0 and is_bearish(i - 1) and is_bullish(i):
            if o[i] <= c[i - 1] and c[i] >= o[i - 1] and abs_body[i] > abs_body[i - 1]:
                patterns.append({
                    "index": i, "name": "Bullish Engulfing", "type": "bullish",
                    "signal": "BUY", "confidence": 72,
                    "description": "Bullish candle fully engulfs previous bearish candle"
                })

        # Bearish Engulfing
        if i > 0 and is_bullish(i - 1) and is_bearish(i):
            if o[i] >= c[i - 1] and c[i] <= o[i - 1] and abs_body[i] > abs_body[i - 1]:
                patterns.append({
                    "index": i, "name": "Bearish Engulfing", "type": "bearish",
                    "signal": "SELL", "confidence": 72,
                    "description": "Bearish candle fully engulfs previous bullish candle"
                })

        # Morning Star (3-candle bullish reversal)
        if i >= 2 and is_bearish(i - 2) and abs_body[i - 1] < avg_body * 0.3 and is_bullish(i):
            if c[i] > (o[i - 2] + c[i - 2]) / 2:
                patterns.append({
                    "index": i, "name": "Morning Star", "type": "bullish",
                    "signal": "BUY", "confidence": 78,
                    "description": "Three-candle bullish reversal pattern"
                })

        # Evening Star (3-candle bearish reversal)
        if i >= 2 and is_bullish(i - 2) and abs_body[i - 1] < avg_body * 0.3 and is_bearish(i):
            if c[i] < (o[i - 2] + c[i - 2]) / 2:
                patterns.append({
                    "index": i, "name": "Evening Star", "type": "bearish",
                    "signal": "SELL", "confidence": 78,
                    "description": "Three-candle bearish reversal pattern"
                })

        # Three White Soldiers (bullish)
        if i >= 2 and all(is_bullish(j) for j in range(i - 2, i + 1)):
            if c[i] > c[i - 1] > c[i - 2] and o[i] > o[i - 1] > o[i - 2]:
                patterns.append({
                    "index": i, "name": "Three White Soldiers", "type": "bullish",
                    "signal": "BUY", "confidence": 75,
                    "description": "Three consecutive strong bullish candles"
                })

        # Three Black Crows (bearish)
        if i >= 2 and all(is_bearish(j) for j in range(i - 2, i + 1)):
            if c[i] < c[i - 1] < c[i - 2] and o[i] < o[i - 1] < o[i - 2]:
                patterns.append({
                    "index": i, "name": "Three Black Crows", "type": "bearish",
                    "signal": "SELL", "confidence": 75,
                    "description": "Three consecutive strong bearish candles"
                })

        # Shooting Star
        if (upper_shadow[i] > abs_body[i] * 2 and lower_shadow[i] < abs_body[i] * 0.3
                and is_bullish(i - 1) if i > 0 else False):
            patterns.append({
                "index": i, "name": "Shooting Star", "type": "bearish",
                "signal": "SELL", "confidence": 65,
                "description": "Long upper shadow after uptrend suggests reversal"
            })

        # Hanging Man
        if (lower_shadow[i] > abs_body[i] * 2 and upper_shadow[i] < abs_body[i] * 0.3
                and is_bullish(i - 1) if i > 0 else False):
            patterns.append({
                "index": i, "name": "Hanging Man", "type": "bearish",
                "signal": "SELL", "confidence": 60,
                "description": "Long lower shadow at top of uptrend"
            })

        # Bullish Harami
        if (i > 0 and is_bearish(i - 1) and is_bullish(i)
                and o[i] > c[i - 1] and c[i] < o[i - 1]
                and abs_body[i] < abs_body[i - 1] * 0.6):
            patterns.append({
                "index": i, "name": "Bullish Harami", "type": "bullish",
                "signal": "BUY", "confidence": 58,
                "description": "Small bullish candle contained within previous large bearish candle"
            })

        # Bearish Harami
        if (i > 0 and is_bullish(i - 1) and is_bearish(i)
                and o[i] < c[i - 1] and c[i] > o[i - 1]
                and abs_body[i] < abs_body[i - 1] * 0.6):
            patterns.append({
                "index": i, "name": "Bearish Harami", "type": "bearish",
                "signal": "SELL", "confidence": 58,
                "description": "Small bearish candle contained within previous large bullish candle"
            })

        # Piercing Line
        if (i > 0 and is_bearish(i - 1) and is_bullish(i)
                and o[i] < l[i - 1] and c[i] > (o[i - 1] + c[i - 1]) / 2
                and c[i] < o[i - 1]):
            patterns.append({
                "index": i, "name": "Piercing Line", "type": "bullish",
                "signal": "BUY", "confidence": 64,
                "description": "Bullish candle opens below prior low, closes above midpoint"
            })

        # Dark Cloud Cover
        if (i > 0 and is_bullish(i - 1) and is_bearish(i)
                and o[i] > h[i - 1] and c[i] < (o[i - 1] + c[i - 1]) / 2
                and c[i] > o[i - 1]):
            patterns.append({
                "index": i, "name": "Dark Cloud Cover", "type": "bearish",
                "signal": "SELL", "confidence": 64,
                "description": "Bearish candle opens above prior high, closes below midpoint"
            })

    return patterns[-20:] if len(patterns) > 20 else patterns


def summarize_patterns(patterns: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Summarize detected patterns into a summary dict."""
    if not patterns:
        return {"total": 0, "bullish": 0, "bearish": 0, "neutral": 0,
                "dominant_signal": "NEUTRAL", "avg_confidence": 0, "patterns": []}

    bullish = sum(1 for p in patterns if p["type"] == "bullish")
    bearish = sum(1 for p in patterns if p["type"] == "bearish")
    neutral = sum(1 for p in patterns if p["type"] == "neutral")
    avg_conf = sum(p["confidence"] for p in patterns) / max(len(patterns), 1)

    if bullish > bearish:
        dominant = "BUY"
    elif bearish > bullish:
        dominant = "SELL"
    else:
        dominant = "NEUTRAL"

    return {
        "total": len(patterns),
        "bullish": bullish,
        "bearish": bearish,
        "neutral": neutral,
        "dominant_signal": dominant,
        "avg_confidence": round(avg_conf, 1),
        "patterns": patterns,
    }


pattern_detector = {"detect": detect_patterns, "summarize": summarize_patterns}
