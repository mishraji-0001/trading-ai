"""Core AI analyzer - GPT-4 with local fallback when no API key."""
import json
from typing import Dict, Any, Optional, List
from datetime import datetime

try:
    import openai
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

from config import settings
from data import fetcher, indicators


def analyze_stock(symbol: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze a stock using GPT-4 or local fallback."""
    if settings.USE_OPENAI and HAS_OPENAI and settings.OPENAI_API_KEY:
        try:
            return _gpt_analysis(symbol, data)
        except Exception as e:
            return _local_analysis(symbol, data, error=str(e))
    return _local_analysis(symbol, data)


def _gpt_analysis(symbol: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """GPT-4 powered analysis."""
    client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)

    prices = data.get("prices", [])
    info = data.get("info", {})

    price_str = json.dumps(prices[-30:]) if prices else "No price data"
    info_str = json.dumps(info) if info else "No info"

    prompt = f"""Analyze Indian stock {symbol}:
Price history (last 30 days): {price_str}
Company info: {info_str}

Provide JSON with: rating (1-10), entry_price, stop_loss, target_1, target_2,
confidence (low/medium/high), reasons (list), strategy (string)"""

    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "You are a stock analyst for Indian markets."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.3,
        max_tokens=500
    )

    content = response.choices[0].message.content
    # Extract JSON from response
    try:
        start = content.index("{")
        end = content.rindex("}") + 1
        result = json.loads(content[start:end])
    except (ValueError, json.JSONDecodeError):
        result = _local_analysis(symbol, data)

    result["model_used"] = "gpt-4"
    result["analyzed_at"] = datetime.now().isoformat()
    return result


def _local_analysis(symbol: str, data: Dict[str, Any], error: str = None) -> Dict[str, Any]:
    """Local fallback analysis based on technical indicators."""
    prices = data.get("prices", [])
    if not prices or len(prices) < 20:
        return {
            "rating": 5,
            "confidence": "low",
            "reasons": ["Insufficient data for analysis"],
            "strategy": "HOLD - Need more data",
            "model_used": "local",
            "error": error
        }

    current_price = prices[-1]

    # Calculate basic indicators
    sma_20 = sum(prices[-20:]) / 20
    sma_50 = sum(prices[-50:]) / 50 if len(prices) >= 50 else sma_20
    rsi = _calc_rsi(prices)

    reasons = []
    rating = 5

    # Trend analysis
    if current_price > sma_20 > sma_50:
        reasons.append("Price above both SMAs - strong uptrend")
        rating += 2
    elif current_price > sma_20:
        reasons.append("Price above SMA20 - short-term bullish")
        rating += 1
    elif current_price < sma_20:
        reasons.append("Price below SMA20 - short-term bearish")
        rating -= 1

    # RSI analysis
    if rsi > 70:
        reasons.append(f"RSI {rsi:.0f} - Overbought zone")
        rating -= 1
    elif rsi < 30:
        reasons.append(f"RSI {rsi:.0f} - Oversold zone, potential bounce")
        rating += 1
    else:
        reasons.append(f"RSI {rsi:.0f} - Neutral zone")

    # Price momentum
    if len(prices) >= 5:
        week_change = ((current_price - prices[-5]) / prices[-5]) * 100
        if week_change > 5:
            reasons.append(f"Week change +{week_change:.1f}%")
            rating += 1
        elif week_change < -5:
            reasons.append(f"Week change {week_change:.1f}%")
            rating -= 1

    rating = max(1, min(10, rating))

    if rating >= 7:
        strategy = "BUY - Strong technical setup"
    elif rating >= 5:
        strategy = "HOLD - Wait for confirmation"
    else:
        strategy = "AVOID - Weak setup"

    entry = current_price
    stop_loss = round(current_price * 0.95, 2)
    target_1 = round(current_price * 1.05, 2)
    target_2 = round(current_price * 1.10, 2)

    return {
        "rating": rating,
        "entry_price": entry,
        "stop_loss": stop_loss,
        "target_1": target_1,
        "target_2": target_2,
        "confidence": "medium" if len(reasons) >= 3 else "low",
        "reasons": reasons,
        "strategy": strategy,
        "indicators": {
            "sma_20": round(sma_20, 2),
            "sma_50": round(sma_50, 2),
            "rsi": round(rsi, 2),
            "price": current_price
        },
        "model_used": "local",
        "analyzed_at": datetime.now().isoformat()
    }


def _calc_rsi(prices: List[float], period: int = 14) -> float:
    """Calculate RSI from price list."""
    if len(prices) < period + 1:
        return 50.0

    gains = []
    losses = []
    for i in range(1, len(prices)):
        diff = prices[i] - prices[i - 1]
        gains.append(max(0, diff))
        losses.append(max(0, -diff))

    gains = gains[-period:]
    losses = losses[-period:]

    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period

    if avg_loss == 0:
        return 100.0

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def analyze_portfolio(holdings: List[Dict]) -> Dict[str, Any]:
    """Analyze entire portfolio."""
    analyses = []
    for h in holdings:
        symbol = h.get("symbol")
        if symbol:
            try:
                df = fetcher.get_stock_data(symbol)
                if df is not None and not df.empty:
                    prices = df["Close"].tolist()
                    info = fetcher.get_stock_info(symbol) or {}
                    result = analyze_stock(symbol, {"prices": prices, "info": info})
                    result["symbol"] = symbol
                    analyses.append(result)
            except Exception as e:
                analyses.append({"symbol": symbol, "error": str(e)})

    return {
        "count": len(analyses),
        "analyses": analyses,
        "generated_at": datetime.now().isoformat()
    }
