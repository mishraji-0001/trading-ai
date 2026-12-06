"""Volume Profile + VWAP - institutional-grade volume analysis."""
import math
from typing import Dict, Any, List
from data import fetcher


def get_volume_analysis(symbol: str, period: str = "1mo") -> Dict[str, Any]:
    """Get volume profile and VWAP analysis."""
    try:
        df = fetcher.get_stock_data(symbol, period=period)
        if df is None or df.empty:
            return {"error": "No data"}

        close = df["Close"].tolist()
        high = df["High"].tolist()
        low = df["Low"].tolist()
        volume = df["Volume"].tolist()
        n = len(close)
        if n < 5:
            return {"error": "Insufficient data"}

        current = close[-1]

        # Volume Profile (Price-Volume distribution)
        min_price = min(low)
        max_price = max(high)
        price_range = max_price - min_price
        num_bins = min(30, max(10, n // 3))
        bin_size = price_range / num_bins if num_bins > 0 else 1

        profile = []
        for i in range(num_bins):
            bin_low = min_price + i * bin_size
            bin_high = bin_low + bin_size
            bin_mid = (bin_low + bin_high) / 2
            vol_in_bin = 0
            for j in range(n):
                if low[j] <= bin_high and high[j] >= bin_low:
                    vol_in_bin += volume[j]
            profile.append({
                "price": round(bin_mid, 2),
                "volume": vol_in_bin,
                "pct": 0,
            })

        total_volume = sum(p["volume"] for p in profile) or 1
        for p in profile:
            p["pct"] = round(p["volume"] / total_volume * 100, 1)

        # Point of Control (POC) - highest volume price
        poc = max(profile, key=lambda x: x["volume"])

        # Value Area (70% of volume)
        sorted_profile = sorted(profile, key=lambda x: x["volume"], reverse=True)
        cumulative = 0
        value_area_prices = []
        for p in sorted_profile:
            cumulative += p["volume"]
            value_area_prices.append(p["price"])
            if cumulative >= total_volume * 0.7:
                break

        value_area_high = max(value_area_prices) if value_area_prices else max_price
        value_area_low = min(value_area_prices) if value_area_prices else min_price

        # VWAP (Volume Weighted Average Price)
        cumvol = 0
        cumvol_price = 0
        vwap_prices = []
        for i in range(n):
            typical_price = (high[i] + low[i] + close[i]) / 3
            cumvol_price += typical_price * volume[i]
            cumvol += volume[i]
            vwap = cumvol_price / cumvol if cumvol > 0 else typical_price
            vwap_prices.append(vwap)

        current_vwap = vwap_prices[-1] if vwap_prices else current

        # Volume trends
        vol_5 = sum(volume[-5:]) / 5
        vol_20 = sum(volume[-20:]) / min(20, n)
        vol_trend = vol_5 / vol_20 if vol_20 > 0 else 1

        # Price vs VWAP
        price_vs_vwap = ((current - current_vwap) / current_vwap * 100) if current_vwap else 0

        # Support/Resistance from volume profile
        high_vol_levels = sorted(profile, key=lambda x: x["volume"], reverse=True)[:3]
        volume_resistance = sorted([p["price"] for p in high_vol_levels if p["price"] > current])[:2]
        volume_support = sorted([p["price"] for p in high_vol_levels if p["price"] < current], reverse=True)[:2]

        return {
            "symbol": symbol,
            "current_price": round(current, 2),
            "vwap": round(current_vwap, 2),
            "price_vs_vwap": round(price_vs_vwap, 2),
            "vwap_signal": "ABOVE" if current > current_vwap else "BELOW",
            "poc": round(poc["price"], 2),
            "poc_volume": poc["volume"],
            "value_area_high": round(value_area_high, 2),
            "value_area_low": round(value_area_low, 2),
            "volume_support": [round(v, 2) for v in volume_support],
            "volume_resistance": [round(v, 2) for v in volume_resistance],
            "volume_trend": round(vol_trend, 2),
            "vol_trend_label": "INCREASING" if vol_trend > 1.2 else "DECREASING" if vol_trend < 0.8 else "STABLE",
            "profile": profile,
            "vwap_history": [{"price": round(v, 2)} for v in vwap_prices[-20:]],
        }
    except Exception as e:
        return {"error": str(e)}


volume_analysis_api = {"get_analysis": get_volume_analysis}
