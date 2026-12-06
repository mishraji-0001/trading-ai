"""Backtesting engine - test trading strategies against historical data."""
import os
from typing import Dict, List, Any, Optional


STRATEGIES = {
    "sma_crossover": {
        "name": "SMA Crossover",
        "description": "Buy when fast SMA crosses above slow SMA, sell on crossunder",
        "params": {"fast": 10, "slow": 30},
    },
    "rsi_reversal": {
        "name": "RSI Reversal",
        "description": "Buy when RSI < 30 (oversold), sell when RSI > 70 (overbought)",
        "params": {"period": 14, "oversold": 30, "overbought": 70},
    },
    "bollinger_breakout": {
        "name": "Bollinger Breakout",
        "description": "Buy on lower band touch, sell on upper band touch",
        "params": {"period": 20, "std": 2},
    },
    "macd_signal": {
        "name": "MACD Signal",
        "description": "Buy on MACD bullish crossover, sell on bearish crossover",
        "params": {"fast": 12, "slow": 26, "signal": 9},
    },
    "ema_momentum": {
        "name": "EMA Momentum",
        "description": "Buy when price > EMA20 and EMA20 > EMA50, sell on reverse",
        "params": {"fast": 20, "slow": 50},
    },
}


def _sma(closes: list, period: int) -> list:
    sma = []
    for i in range(len(closes)):
        if i < period - 1:
            sma.append(None)
        else:
            sma.append(sum(closes[i - period + 1: i + 1]) / period)
    return sma


def _ema(closes: list, period: int) -> list:
    ema = []
    k = 2 / (period + 1)
    prev = closes[0]
    for i, c in enumerate(closes):
        if i == 0:
            ema.append(c)
        else:
            prev = c * k + prev * (1 - k)
            ema.append(prev)
    return ema


def _rsi(closes: list, period: int = 14) -> list:
    rsi = [None] * period
    for i in range(period, len(closes)):
        gains, losses = 0, 0
        for j in range(i - period + 1, i + 1):
            diff = closes[j] - closes[j - 1]
            if diff > 0:
                gains += diff
            else:
                losses -= diff
        avg_gain = gains / period
        avg_loss = losses / period
        if avg_loss == 0:
            rsi.append(100)
        else:
            rs = avg_gain / avg_loss
            rsi.append(100 - (100 / (1 + rs)))
    return rsi


def _macd(closes: list, fast: int = 12, slow: int = 26, signal: int = 9):
    ema_f = _ema(closes, fast)
    ema_s = _ema(closes, slow)
    macd_line = [ema_f[i] - ema_s[i] for i in range(len(closes))]
    signal_line = _ema(macd_line, signal)
    return macd_line, signal_line


def _bollinger(closes: list, period: int = 20, std_mult: float = 2.0):
    upper, mid, lower = [], [], []
    for i in range(len(closes)):
        if i < period - 1:
            upper.append(None)
            mid.append(None)
            lower.append(None)
        else:
            window = closes[i - period + 1: i + 1]
            mean = sum(window) / period
            std = (sum((x - mean) ** 2 for x in window) / period) ** 0.5
            mid.append(mean)
            upper.append(mean + std_mult * std)
            lower.append(mean - std_mult * std)
    return upper, mid, lower


def run_backtest(symbol: str, strategy_name: str, closes: list,
                 initial_capital: float = 1000000,
                 params: Optional[Dict] = None) -> Dict[str, Any]:
    """Run a backtest on historical close prices."""
    if strategy_name not in STRATEGIES:
        return {"error": f"Unknown strategy. Available: {list(STRATEGIES.keys())}"}
    if len(closes) < 50:
        return {"error": "Need at least 50 data points"}

    strat = STRATEGIES[strategy_name]
    p = {**strat["params"], **(params or {})}
    capital = initial_capital
    shares = 0
    buy_price = 0
    trades = []
    equity_curve = []
    max_drawdown = 0
    peak_equity = initial_capital

    signals = _generate_signals(strategy_name, closes, p)

    for i, close in enumerate(closes):
        sig = signals[i] if i < len(signals) else "HOLD"

        if sig == "BUY" and shares == 0:
            shares = int(capital // close)
            buy_price = close
            capital -= shares * close
            trades.append({"index": i, "side": "BUY", "price": close, "shares": shares})

        elif sig == "SELL" and shares > 0:
            sell_price = close
            capital += shares * close
            pnl = (sell_price - buy_price) * shares
            pnl_pct = ((sell_price - buy_price) / buy_price) * 100
            trades.append({
                "index": i, "side": "SELL", "price": close, "shares": shares,
                "pnl": round(pnl, 2), "pnl_pct": round(pnl_pct, 2)
            })
            shares = 0
            buy_price = 0

        equity = capital + shares * close
        equity_curve.append(round(equity, 2))
        peak_equity = max(peak_equity, equity)
        dd = ((peak_equity - equity) / peak_equity) * 100
        max_drawdown = max(max_drawdown, dd)

    final_equity = capital + shares * closes[-1]
    total_return = ((final_equity - initial_capital) / initial_capital) * 100
    win_trades = [t for t in trades if t["side"] == "SELL" and t.get("pnl", 0) > 0]
    lose_trades = [t for t in trades if t["side"] == "SELL" and t.get("pnl", 0) <= 0]
    sell_trades = [t for t in trades if t["side"] == "SELL"]

    return {
        "symbol": symbol,
        "strategy": strat["name"],
        "strategy_key": strategy_name,
        "params": p,
        "initial_capital": initial_capital,
        "final_equity": round(final_equity, 2),
        "total_return_pct": round(total_return, 2),
        "total_trades": len(sell_trades),
        "win_trades": len(win_trades),
        "lose_trades": len(lose_trades),
        "win_rate": round(len(win_trades) / max(len(sell_trades), 1) * 100, 1),
        "max_drawdown_pct": round(max_drawdown, 2),
        "trades": trades[-30:],
        "equity_curve": equity_curve[-100:],
    }


def _generate_signals(strategy_name: str, closes: list, params: dict) -> list:
    n = len(closes)
    signals = ["HOLD"] * n

    if strategy_name == "sma_crossover":
        fast = _sma(closes, params["fast"])
        slow = _sma(closes, params["slow"])
        for i in range(1, n):
            if fast[i] and slow[i] and fast[i - 1] and slow[i - 1]:
                if fast[i] > slow[i] and fast[i - 1] <= slow[i - 1]:
                    signals[i] = "BUY"
                elif fast[i] < slow[i] and fast[i - 1] >= slow[i - 1]:
                    signals[i] = "SELL"

    elif strategy_name == "rsi_reversal":
        rsi = _rsi(closes, params["period"])
        for i in range(1, n):
            if rsi[i] and rsi[i - 1]:
                if rsi[i] < params["oversold"] and rsi[i - 1] >= params["oversold"]:
                    signals[i] = "BUY"
                elif rsi[i] > params["overbought"] and rsi[i - 1] <= params["overbought"]:
                    signals[i] = "SELL"

    elif strategy_name == "bollinger_breakout":
        upper, mid, lower = _bollinger(closes, params["period"], params["std"])
        for i in range(1, n):
            if lower[i] and upper[i]:
                if closes[i] <= lower[i] and closes[i - 1] > lower[i - 1]:
                    signals[i] = "BUY"
                elif closes[i] >= upper[i] and closes[i - 1] < upper[i - 1]:
                    signals[i] = "SELL"

    elif strategy_name == "macd_signal":
        macd_line, signal_line = _macd(closes, params["fast"], params["slow"], params["signal"])
        for i in range(1, n):
            if macd_line[i] > signal_line[i] and macd_line[i - 1] <= signal_line[i - 1]:
                signals[i] = "BUY"
            elif macd_line[i] < signal_line[i] and macd_line[i - 1] >= signal_line[i - 1]:
                signals[i] = "SELL"

    elif strategy_name == "ema_momentum":
        fast_ema = _ema(closes, params["fast"])
        slow_ema = _ema(closes, params["slow"])
        for i in range(1, n):
            if (closes[i] > fast_ema[i] and fast_ema[i] > slow_ema[i]
                    and not (closes[i - 1] > fast_ema[i - 1] and fast_ema[i - 1] > slow_ema[i - 1])):
                signals[i] = "BUY"
            elif (closes[i] < fast_ema[i] and fast_ema[i] < slow_ema[i]
                    and not (closes[i - 1] < fast_ema[i - 1] and fast_ema[i - 1] < slow_ema[i - 1])):
                signals[i] = "SELL"

    return signals


backtesting_engine = {
    "run_backtest": run_backtest,
    "get_strategies": lambda: {k: {"name": v["name"], "description": v["description"], "params": v["params"]}
                               for k, v in STRATEGIES.items()},
}
