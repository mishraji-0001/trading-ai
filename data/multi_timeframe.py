"""Multi-Timeframe Confluence - signals across 1D/1W/1M timeframes."""
from typing import Dict, Any, List
from data import fetcher, indicators


def get_confluence(symbol: str) -> Dict[str, Any]:
    """Analyze signals across multiple timeframes."""
    try:
        timeframes = {
            "1D": {"period": "3mo", "interval": "1d"},
            "1W": {"period": "6mo", "interval": "1wk"},
            "1M": {"period": "2y", "interval": "1mo"},
        }

        tf_signals = {}
        for tf, params in timeframes.items():
            try:
                df = fetcher.get_stock_data(symbol, period=params["period"], interval=params["interval"])
                if df is None or df.empty or len(df) < 10:
                    continue

                close = df["Close"].tolist()
                high = df["High"].tolist()
                low = df["Low"].tolist()
                n = len(close)

                # Calculate signals
                signal = _analyze_timeframe(close, high, low, n)
                tf_signals[tf] = signal
            except Exception:
                continue

        if not tf_signals:
            return {"error": "No data available", "symbol": symbol}

        # Calculate confluence score
        buy_count = sum(1 for s in tf_signals.values() if s["signal"] == "BUY")
        sell_count = sum(1 for s in tf_signals.values() if s["signal"] == "SELL")
        total = len(tf_signals)

        if buy_count > sell_count and buy_count >= 2:
            confluence = "STRONG_BUY"
            score = buy_count / total * 100
        elif buy_count > sell_count:
            confluence = "BUY"
            score = buy_count / total * 100
        elif sell_count > buy_count and sell_count >= 2:
            confluence = "STRONG_SELL"
            score = sell_count / total * 100
        elif sell_count > buy_count:
            confluence = "SELL"
            score = sell_count / total * 100
        else:
            confluence = "NEUTRAL"
            score = 50

        # Find agreement level
        signals_list = [s["signal"] for s in tf_signals.values()]
        agreement = max(signals_list.count("BUY"), signals_list.count("SELL"), signals_list.count("HOLD")) / total * 100

        return {
            "symbol": symbol,
            "confluence": confluence,
            "score": round(score, 1),
            "agreement": round(agreement, 1),
            "timeframes": tf_signals,
            "summary": _generate_confluence_summary(confluence, tf_signals, agreement),
        }
    except Exception as e:
        return {"error": str(e), "symbol": symbol}


def _analyze_timeframe(close: list, high: list, low: list, n: int) -> Dict[str, Any]:
    """Analyze a single timeframe and return signal."""
    current = close[-1]

    # Moving averages
    sma10 = sum(close[-10:]) / 10
    sma20 = sum(close[-20:]) / 20 if n >= 20 else sma10
    ema12 = _ema(close, 12)[-1]

    # RSI
    gains, losses = [], []
    for i in range(max(1, n - 14), n):
        d = close[i] - close[i - 1]
        gains.append(d if d > 0 else 0)
        losses.append(-d if d < 0 else 0)
    ag = sum(gains) / 14
    al = sum(losses) / 14
    rs = ag / al if al > 0 else 100
    rsi = 100 - (100 / (1 + rs))

    # MACD
    ema12_arr = _ema(close, 12)
    ema26_arr = _ema(close, 26) if n >= 26 else ema12_arr
    macd_line = [ema12_arr[i] - ema26_arr[i] for i in range(n)]
    signal_line = _ema(macd_line, 9)[-1]
    macd_current = macd_line[-1]
    macd_prev = macd_line[-2] if n > 1 else macd_current

    # Trend
    trend_up = current > sma10 > sma20
    trend_down = current < sma10 < sma20

    # Signal generation
    buy_score = 0
    sell_score = 0

    if current > sma10: buy_score += 1
    else: sell_score += 1
    if current > sma20: buy_score += 1
    else: sell_score += 1
    if current > ema12: buy_score += 1
    else: sell_score += 1
    if rsi < 70: buy_score += 1
    else: sell_score += 1
    if rsi < 30: buy_score += 1
    if rsi > 70: sell_score += 1
    if macd_current > signal_line: buy_score += 1
    else: sell_score += 1
    if macd_current > macd_prev: buy_score += 1
    else: sell_score += 1

    if buy_score >= 5:
        signal = "BUY"
    elif sell_score >= 5:
        signal = "SELL"
    else:
        signal = "HOLD"

    return {
        "signal": signal,
        "rsi": round(rsi, 1),
        "macd": round(macd_current, 2),
        "macd_signal": round(signal_line, 2),
        "sma10": round(sma10, 2),
        "sma20": round(sma20, 2),
        "trend": "UP" if trend_up else "DOWN" if trend_down else "FLAT",
        "buy_score": buy_score,
        "sell_score": sell_score,
    }


def _ema(data: list, period: int) -> list:
    ema = [data[0]]
    k = 2 / (period + 1)
    for i in range(1, len(data)):
        ema.append(data[i] * k + ema[-1] * (1 - k))
    return ema


def _generate_confluence_summary(confluence: str, tf_signals: Dict, agreement: float) -> str:
    tfs = list(tf_signals.keys())
    signals = [tf_signals[t]["signal"] for t in tfs]

    if "STRONG_BUY" in confluence:
        return f"All timeframes aligned BULLISH ({agreement:.0f}% agreement). Strong conviction to buy."
    elif "STRONG_SELL" in confluence:
        return f"All timeframes aligned BEARISH ({agreement:.0f}% agreement). Strong conviction to sell."
    elif confluence == "BUY":
        return f"Mostly bullish across timeframes. {', '.join(tfs)} show BUY. Moderate conviction."
    elif confluence == "SELL":
        return f"Mostly bearish across timeframes. {', '.join(tfs)} show SELL. Moderate conviction."
    else:
        return f"Mixed signals across timeframes ({agreement:.0f}% agreement). Wait for clearer alignment."


multi_timeframe = {"get_confluence": get_confluence}
