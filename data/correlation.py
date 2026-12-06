"""Correlation Matrix - cross-asset correlation analysis."""
import math
from typing import Dict, Any, List
from data import fetcher
from data.stock_directory import get_all_symbols


DEFAULT_CORRELATION_SYMBOLS = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS",
    "SBIN.NS", "ITC.NS", "BHARTIARTL.NS", "TATAMOTORS.NS", "LT.NS",
    "BAJFINANCE.NS", "SUNPHARMA.NS", "MARUTI.NS", "ONGC.NS", "NTPC.NS",
]


def get_correlation_matrix(symbols: List[str] = None, period: str = "3mo") -> Dict[str, Any]:
    if not symbols:
        symbols = DEFAULT_CORRELATION_SYMBOLS

    # Fetch close prices for all symbols
    all_close = {}
    for sym in symbols:
        try:
            df = fetcher.get_stock_data(sym, period=period)
            if df is not None and not df.empty:
                all_close[sym] = df["Close"].tolist()
        except Exception:
            pass

    valid = [s for s in symbols if s in all_close]
    if len(valid) < 2:
        return {"error": "Need at least 2 valid symbols", "matrix": [], "symbols": []}

    # Align lengths
    min_len = min(len(all_close[s]) for s in valid)
    aligned = {s: all_close[s][-min_len:] for s in valid}

    # Calculate returns
    returns = {}
    for s in valid:
        prices = aligned[s]
        returns[s] = [(prices[i] - prices[i - 1]) / prices[i - 1]
                       for i in range(1, len(prices))]

    # Build correlation matrix
    matrix = []
    for s1 in valid:
        row = []
        for s2 in valid:
            if s1 == s2:
                row.append(1.0)
            else:
                corr = _correlation(returns[s1], returns[s2])
                row.append(round(corr, 3))
        matrix.append(row)

    # Find highest/lowest correlations
    pairs = []
    for i in range(len(valid)):
        for j in range(i + 1, len(valid)):
            pairs.append({"s1": valid[i], "s2": valid[j], "correlation": matrix[i][j]})
    pairs.sort(key=lambda x: abs(x["correlation"]), reverse=True)

    return {
        "symbols": [s.replace(".NS", "") for s in valid],
        "matrix": matrix,
        "most_correlated": pairs[:5],
        "least_correlated": pairs[-5:],
        "hedge_candidates": [p for p in pairs if p["correlation"] < -0.3][:3],
    }


def _correlation(x: list, y: list) -> float:
    n = min(len(x), len(y))
    if n < 3:
        return 0
    mx = sum(x[:n]) / n
    my = sum(y[:n]) / n
    num = sum((x[i] - mx) * (y[i] - my) for i in range(n))
    dx = math.sqrt(sum((x[i] - mx) ** 2 for i in range(n)))
    dy = math.sqrt(sum((y[i] - my) ** 2 for i in range(n)))
    if dx == 0 or dy == 0:
        return 0
    return max(-1, min(1, num / (dx * dy)))


correlation_api = {"get_matrix": get_correlation_matrix}
