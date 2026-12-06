"""Report generation for stock analysis and alerts."""
from datetime import datetime
from typing import Dict, Any, List


def generate_analysis_report(symbol: str, analysis: Dict[str, Any], market_data: Dict = None) -> str:
    """Generate a text report for stock analysis."""
    rating = analysis.get("rating", 0)
    strategy = analysis.get("strategy", "UNKNOWN")
    reasons = analysis.get("reasons", [])
    model = analysis.get("model_used", "unknown")

    report = f"""
{'='*50}
  {symbol} ANALYSIS REPORT
{'='*50}
  Rating:    {rating}/10 {'*' * rating}
  Strategy:  {strategy}
  Model:     {model}
  Time:      {datetime.now().strftime('%Y-%m-%d %H:%M')}

  Price Levels:
    Entry:     ₹{analysis.get('entry_price', 'N/A')}
    Stop Loss: ₹{analysis.get('stop_loss', 'N/A')}
    Target 1:  ₹{analysis.get('target_1', 'N/A')}
    Target 2:  ₹{analysis.get('target_2', 'N/A')}

  Reasons:
"""
    for r in reasons:
        report += f"    • {r}\n"

    indicators = analysis.get("indicators", {})
    if indicators:
        report += "\n  Indicators:\n"
        for k, v in indicators.items():
            report += f"    {k}: {v}\n"

    report += f"\n{'='*50}\n"
    return report


def generate_portfolio_summary(analyses: List[Dict]) -> Dict[str, Any]:
    """Generate portfolio summary from multiple analyses."""
    if not analyses:
        return {"error": "No analyses provided"}

    valid = [a for a in analyses if "error" not in a]
    total = len(valid)

    if total == 0:
        return {"error": "No valid analyses", "count": 0}

    avg_rating = sum(a.get("rating", 0) for a in valid) / total
    buy_count = sum(1 for a in valid if a.get("rating", 0) >= 7)
    hold_count = sum(1 for a in valid if 4 <= a.get("rating", 0) < 7)
    sell_count = sum(1 for a in valid if a.get("rating", 0) < 4)

    return {
        "total_stocks": total,
        "avg_rating": round(avg_rating, 1),
        "buy_signals": buy_count,
        "hold_signals": hold_count,
        "sell_signals": sell_count,
        "top_picks": sorted(valid, key=lambda x: x.get("rating", 0), reverse=True)[:5],
        "generated_at": datetime.now().isoformat()
    }


def format_alert(alert_type: str, symbol: str, data: Dict[str, Any]) -> str:
    """Format an alert message."""
    timestamp = datetime.now().strftime("%H:%M:%S")

    if alert_type == "price":
        return f"[{timestamp}] {symbol}: ₹{data.get('price', 0):.2f} ({data.get('change', 0):+.1f}%)"
    elif alert_type == "rsi":
        return f"[{timestamp}] {symbol}: RSI {data.get('rsi', 0):.0f} - {data.get('status', 'Neutral')}"
    elif alert_type == "screener":
        return f"[{timestamp}] Screen Hit: {symbol} matched {data.get('screen', 'unknown')}"
    else:
        return f"[{timestamp}] {symbol}: {alert_type}"
