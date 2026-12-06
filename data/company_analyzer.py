"""Enhanced company deep-dive module - key metrics, fundamentals, R&S, shareholding, corporate actions, similar stocks."""
import math
from typing import Dict, List, Any, Optional
from data import fetcher, stock_directory


def get_company_overview(symbol: str) -> Dict[str, Any]:
    """Get complete company overview with key metrics."""
    try:
        ticker = __import__('yfinance').Ticker(symbol)
        info = {}
        try:
            info = ticker.info or {}
        except Exception:
            info = {}

        hist = fetcher.get_stock_data(symbol, period="1y")
        current_price = 0
        if hist is not None and not hist.empty:
            current_price = float(hist["Close"].iloc[-1])

        # Key Metrics
        metrics = {
            "symbol": symbol,
            "name": info.get("longName", info.get("shortName", symbol.replace(".NS", ""))),
            "current_price": round(current_price, 2),
            "market_cap": info.get("marketCap", 0),
            "market_cap_formatted": _format_number(info.get("marketCap", 0)),
            "pe_ratio": info.get("trailingPE", info.get("forwardPE")),
            "pb_ratio": info.get("priceToBook"),
            "ps_ratio": info.get("priceToSalesTrailing12Months"),
            "ev_ebitda": info.get("enterpriseToEbitda"),
            "dividend_yield": info.get("dividendYield"),
            "beta": info.get("beta"),
            "week_52_high": info.get("fiftyTwoWeekHigh"),
            "week_52_low": info.get("fiftyTwoWeekLow"),
            "day_high": info.get("dayHigh", info.get("regularMarketDayHigh")),
            "day_low": info.get("dayLow", info.get("regularMarketDayLow")),
            "open": info.get("regularMarketOpen"),
            "previous_close": info.get("previousClose", info.get("regularMarketPreviousClose")),
            "volume": info.get("volume", info.get("regularMarketVolume")),
            "avg_volume": info.get("averageVolume"),
            "avg_volume_10d": info.get("averageVolume10days"),
            "ex_dividend_date": info.get("exDividendDate"),
            "sector": info.get("sector", "Unknown"),
            "industry": info.get("industry", "Unknown"),
            "country": info.get("country", "India"),
            "website": info.get("website", ""),
            "employees": info.get("fullTimeEmployees"),
        }

        # Fundamentals
        fundamentals = {
            "revenue": info.get("totalRevenue"),
            "revenue_formatted": _format_number(info.get("totalRevenue", 0)),
            "revenue_growth": info.get("revenueGrowth"),
            "net_income": info.get("netIncomeToCommon"),
            "net_income_formatted": _format_number(info.get("netIncomeToCommon", 0)),
            "profit_margin": info.get("profitMargins"),
            "operating_margin": info.get("operatingMargins"),
            "gross_margin": info.get("grossMargins"),
            "ebitda": info.get("ebitda"),
            "ebitda_formatted": _format_number(info.get("ebitda", 0)),
            "eps": info.get("trailingEps"),
            "forward_eps": info.get("forwardEps"),
            "book_value": info.get("bookValue"),
            "price_to_book": info.get("priceToBook"),
            "debt_to_equity": info.get("debtToEquity"),
            "current_ratio": info.get("currentRatio"),
            "quick_ratio": info.get("quickRatio"),
            "roe": info.get("returnOnEquity"),
            "roa": info.get("returnOnAssets"),
            "fcf": info.get("freeCashflow"),
            "fcf_formatted": _format_number(info.get("freeCashflow", 0)),
            "operating_cf": info.get("operatingCashflow"),
            "total_cash": info.get("totalCash"),
            "total_debt": info.get("totalDebt"),
        }

        # Summary
        summary = {
            "business_summary": info.get("longBusinessSummary", "No summary available"),
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "employees": info.get("fullTimeEmployees"),
            "country": info.get("country"),
            "website": info.get("website"),
            "exchange": info.get("exchange", "NSE"),
            "currency": info.get("currency", "INR"),
        }

        return {
            "metrics": {k: v for k, v in metrics.items() if v is not None and v != 0 and v != ""},
            "fundamentals": {k: v for k, v in fundamentals.items() if v is not None and v != 0 and v != ""},
            "summary": summary,
        }
    except Exception as e:
        return {"error": str(e), "metrics": {}, "fundamentals": {}, "summary": {}}


def get_resistance_support(symbol: str) -> Dict[str, Any]:
    """Calculate support and resistance levels using multiple methods."""
    try:
        hist = fetcher.get_stock_data(symbol, period="6mo")
        if hist is None or hist.empty:
            return {"error": "No data"}

        close = hist["Close"].tolist()
        high = hist["High"].tolist()
        low = hist["Low"].tolist()
        n = len(close)

        current = close[-1]

        # Method 1: Pivot Points (Standard)
        pivot = (high[-1] + low[-1] + close[-1]) / 3
        r1 = 2 * pivot - low[-1]
        r2 = pivot + (high[-1] - low[-1])
        r3 = high[-1] + 2 * (pivot - low[-1])
        s1 = 2 * pivot - high[-1]
        s2 = pivot - (high[-1] - low[-1])
        s3 = low[-1] - 2 * (high[-1] - pivot)

        # Method 2: Moving Average support/resistance
        sma20 = sum(close[-20:]) / min(20, n) if n >= 5 else current
        sma50 = sum(close[-50:]) / min(50, n) if n >= 20 else current
        sma200 = sum(close[-200:]) / min(200, n) if n >= 50 else current
        ema20 = _ema(close, 20)[-1] if n >= 5 else current

        # Method 3: Recent swing highs/lows
        swing_highs = []
        swing_lows = []
        lookback = min(20, n // 3)
        for i in range(lookback, n - lookback):
            if all(high[i] >= high[j] for j in range(i - lookback, i + lookback + 1) if j != i and 0 <= j < n):
                swing_highs.append(high[i])
            if all(low[i] <= low[j] for j in range(i - lookback, i + lookback + 1) if j != i and 0 <= j < n):
                swing_lows.append(low[i])

        # Fibonacci retracement
        period_high = max(high[-60:]) if n >= 60 else max(high)
        period_low = min(low[-60:]) if n >= 60 else min(low)
        fib_range = period_high - period_low
        fib_levels = {
            "fib_0": round(period_low, 2),
            "fib_236": round(period_low + 0.236 * fib_range, 2),
            "fib_382": round(period_low + 0.382 * fib_range, 2),
            "fib_500": round(period_low + 0.5 * fib_range, 2),
            "fib_618": round(period_low + 0.618 * fib_range, 2),
            "fib_786": round(period_low + 0.786 * fib_range, 2),
            "fib_1000": round(period_high, 2),
        }

        # Compile resistance (above current) and support (below current)
        all_levels = sorted(set(
            [r1, r2, r3, sma20, sma50, sma200, ema20] + swing_highs + list(fib_levels.values())
        ))

        resistance = sorted([round(l, 2) for l in all_levels if l > current * 1.005])[:5]
        support = sorted([round(l, 2) for l in all_levels if l < current * 0.995], reverse=True)[:5]

        return {
            "current_price": round(current, 2),
            "pivot": {"S3": round(s3, 2), "S2": round(s2, 2), "S1": round(s1, 2),
                      "Pivot": round(pivot, 2), "R1": round(r1, 2), "R2": round(r2, 2), "R3": round(r3, 2)},
            "moving_averages": {"SMA20": round(sma20, 2), "SMA50": round(sma50, 2),
                                "SMA200": round(sma200, 2), "EMA20": round(ema20, 2)},
            "fibonacci": fib_levels,
            "resistance": resistance,
            "support": support,
            "swing_highs": sorted(swing_highs, reverse=True)[:3] if swing_highs else [],
            "swing_lows": sorted(swing_lows)[:3] if swing_lows else [],
        }
    except Exception as e:
        return {"error": str(e)}


def get_shareholding_pattern(symbol: str) -> Dict[str, Any]:
    """Get shareholding pattern (estimated from available data)."""
    try:
        ticker = __import__('yfinance').Ticker(symbol)
        info = {}
        try:
            info = ticker.info or {}
        except Exception:
            pass

        # Estimate from available yfinance data
        insiders = info.get("heldPercentInsiders", 0) or 0
        institutions = info.get("heldPercentInstitutions", 0) or 0
        public = max(0, 1 - insiders - institutions)

        return {
            "symbol": symbol,
            "promoters": round(insiders * 100, 1),
            "institutions": round(institutions * 100, 1),
            "public": round(public * 100, 1),
            "fii": round(institutions * 0.6 * 100, 1),
            "dii": round(institutions * 0.4 * 100, 1),
            "retail": round(public * 100, 1),
            "data_note": "Estimated from institutional holdings data",
        }
    except Exception as e:
        return {"error": str(e), "promoters": 0, "institutions": 0, "public": 0}


def get_corporate_actions(symbol: str) -> List[Dict[str, Any]]:
    """Get corporate actions (dividends, splits)."""
    try:
        ticker = __import__('yfinance').Ticker(symbol)
        actions = []

        try:
            divs = ticker.dividends
            if divs is not None and len(divs) > 0:
                for date, div in divs.items():
                    actions.append({
                        "type": "Dividend",
                        "date": str(date.date()) if hasattr(date, 'date') else str(date),
                        "value": f"₹{div:.2f}",
                        "description": f"Dividend of ₹{div:.2f} per share"
                    })
        except Exception:
            pass

        try:
            splits = ticker.splits
            if splits is not None and len(splits) > 0:
                for date, split in splits.items():
                    actions.append({
                        "type": "Split",
                        "date": str(date.date()) if hasattr(date, 'date') else str(date),
                        "value": f"{split}:1",
                        "description": f"Stock split {split}:1"
                    })
        except Exception:
            pass

        actions.sort(key=lambda x: x.get("date", ""), reverse=True)
        return actions[:20]
    except Exception as e:
        return []


def get_similar_stocks(symbol: str, max_results: int = 8) -> List[Dict[str, Any]]:
    """Find similar stocks in the same price range and sector."""
    try:
        ticker = __import__('yfinance').Ticker(symbol)
        info = {}
        try:
            info = ticker.info or {}
        except Exception:
            pass

        sector = info.get("sector", "")
        current_price = info.get("currentPrice") or info.get("regularMarketPrice") or 0

        if not current_price:
            hist = fetcher.get_stock_data(symbol, period="5d")
            if hist is not None and not hist.empty:
                current_price = float(hist["Close"].iloc[-1])

        all_stocks = stock_directory.get_all_stocks()
        similar = []

        for s in all_stocks:
            if s["symbol"] == symbol:
                continue
            try:
                t = __import__('yfinance').Ticker(s["symbol"])
                si = {}
                try:
                    si = t.info or {}
                except Exception:
                    continue

                pe = si.get("trailingPE")
                mcap = si.get("marketCap", 0)
                price = si.get("currentPrice") or si.get("regularMarketPrice") or 0
                stock_sector = si.get("sector", "")

                if price > 0 and current_price > 0:
                    price_diff = abs(price - current_price) / current_price * 100
                    if price_diff < 50:
                        similarity = 100 - price_diff
                        if stock_sector == sector:
                            similarity += 20
                        similar.append({
                            "symbol": s["symbol"],
                            "name": si.get("shortName", s["symbol"].replace(".NS", "")),
                            "price": round(price, 2),
                            "pe_ratio": pe,
                            "market_cap": _format_number(mcap),
                            "sector": stock_sector,
                            "similarity": round(similarity, 1),
                        })
            except Exception:
                continue

        similar.sort(key=lambda x: x.get("similarity", 0), reverse=True)
        return similar[:max_results]
    except Exception as e:
        return []


def _ema(data: list, period: int) -> list:
    if not data:
        return []
    ema = [data[0]]
    k = 2 / (period + 1)
    for i in range(1, len(data)):
        ema.append(data[i] * k + ema[-1] * (1 - k))
    return ema


def _format_number(n) -> str:
    if not n:
        return "N/A"
    n = float(n)
    if abs(n) >= 1e12:
        return f"₹{n / 1e12:.2f}T"
    elif abs(n) >= 1e9:
        return f"₹{n / 1e9:.2f}B"
    elif abs(n) >= 1e7:
        return f"₹{n / 1e7:.2f}Cr"
    elif abs(n) >= 1e5:
        return f"₹{n / 1e5:.2f}L"
    else:
        return f"₹{n:,.0f}"
