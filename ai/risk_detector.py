"""Risk Detection - predicts risks BEFORE they occur."""
import math
from datetime import datetime
from typing import Dict, List, Optional


class RiskDetector:
    """Detects and alerts on risks before they fully materialize."""

    def __init__(self):
        self._risk_history: Dict[str, List[Dict]] = {}

    def analyze(self, symbol: str, prices: List[float],
                volumes: List[int] = None) -> Dict:
        """Comprehensive risk analysis returning alerts and risk scores."""
        risks = []
        risk_score = 0  # 0=safe, 100=extreme danger

        if len(prices) < 10:
            return {"risk_score": 0, "risks": [], "status": "insufficient_data"}

        # 1. Volatility spike detection
        vol_risk = self._check_volatility_spike(prices)
        if vol_risk:
            risks.append(vol_risk)
            risk_score += vol_risk["severity"]

        # 2. Momentum divergence
        div_risk = self._check_momentum_divergence(prices)
        if div_risk:
            risks.append(div_risk)
            risk_score += div_risk["severity"]

        # 3. Support breakdown warning
        supp_risk = self._check_support_breakdown(prices)
        if supp_risk:
            risks.append(supp_risk)
            risk_score += supp_risk["severity"]

        # 4. Volume anomaly
        if volumes:
            vol_anom = self._check_volume_anomaly(prices, volumes)
            if vol_anom:
                risks.append(vol_anom)
                risk_score += vol_anom["severity"]

        # 5. Overextension risk (price too far from mean)
        ext_risk = self._check_overextension(prices)
        if ext_risk:
            risks.append(ext_risk)
            risk_score += ext_risk["severity"]

        # 6. Sharp reversal pattern
        rev_risk = self._check_reversal_pattern(prices)
        if rev_risk:
            risks.append(rev_risk)
            risk_score += rev_risk["severity"]

        risk_score = min(100, risk_score)

        # Determine overall status
        if risk_score >= 80:
            status = "critical"
        elif risk_score >= 60:
            status = "high"
        elif risk_score >= 40:
            status = "moderate"
        elif risk_score >= 20:
            status = "low"
        else:
            status = "safe"

        result = {
            "symbol": symbol,
            "risk_score": risk_score,
            "status": status,
            "risks": risks,
            "timestamp": datetime.now().isoformat(),
            "price": prices[-1],
            "checked_at": datetime.now().isoformat()
        }

        self._risk_history.setdefault(symbol, []).append(result)
        if len(self._risk_history[symbol]) > 100:
            self._risk_history[symbol] = self._risk_history[symbol][-50:]

        return result

    def _check_volatility_spike(self, prices: List[float]) -> Optional[Dict]:
        """Detect sudden volatility increase."""
        n = len(prices)
        if n < 20:
            return None

        recent_returns = [abs(prices[i] - prices[i-1]) / prices[i-1]
                          for i in range(n-5, n)]
        older_returns = [abs(prices[i] - prices[i-1]) / prices[i-1]
                         for i in range(n-20, n-5)]

        recent_avg = sum(recent_returns) / len(recent_returns) if recent_returns else 0
        older_avg = sum(older_returns) / len(older_returns) if older_returns else 0.001

        ratio = recent_avg / older_avg if older_avg > 0 else 1

        if ratio > 2.5:
            severity = min(30, int((ratio - 2.5) * 15))
            return {
                "type": "volatility_spike",
                "severity": severity,
                "message": f"Volatility {ratio:.1f}x normal - sudden price swings expected",
                "action": "Consider reducing position size or tightening stops",
                "data": {"current_vol": round(recent_avg * 100, 2), "normal_vol": round(older_avg * 100, 2), "ratio": round(ratio, 2)}
            }
        return None

    def _check_momentum_divergence(self, prices: List[float]) -> Optional[Dict]:
        """Price making new highs but momentum weakening (bearish divergence)."""
        n = len(prices)
        if n < 20:
            return None

        # Simple momentum: price change over last 5 periods
        price_trend = prices[-1] - prices[-5]
        momentum_now = prices[-1] - prices[-3]
        momentum_prev = prices[-3] - prices[-5]

        # Bearish divergence: price rising but momentum slowing
        if price_trend > 0 and momentum_now < momentum_prev * 0.5:
            return {
                "type": "momentum_divergence",
                "severity": 20,
                "message": "Price rising but momentum slowing - potential bearish divergence",
                "action": "Watch for reversal, consider taking partial profits",
                "data": {"trend": round(price_trend, 2),
                         "momentum_now": round(momentum_now, 2),
                         "momentum_prev": round(momentum_prev, 2)}
            }

        # Bullish divergence: price falling but momentum improving
        if price_trend < 0 and momentum_now > momentum_prev * 0.5 and momentum_now > 0:
            return {
                "type": "bullish_divergence",
                "severity": 10,
                "message": "Price falling but momentum improving - potential reversal up",
                "action": "Prepare for possible bounce, look for entry",
                "data": {"trend": round(price_trend, 2),
                         "momentum_now": round(momentum_now, 2),
                         "momentum_prev": round(momentum_prev, 2)}
            }
        return None

    def _check_support_breakdown(self, prices: List[float]) -> Optional[Dict]:
        """Detect price approaching or breaking support."""
        n = len(prices)
        if n < 20:
            return None

        support = min(prices[-20:])
        current = prices[-1]
        buffer = (max(prices[-20:]) - support) * 0.1

        if current < support + buffer and current > support:
            return {
                "type": "support_warning",
                "severity": 15,
                "message": f"Price approaching support at {support:.2f}",
                "action": "Set stop loss below support level",
                "data": {"support": round(support, 2), "current": round(current, 2),
                         "distance_pct": round((current - support) / current * 100, 2)}
            }

        if current < support:
            return {
                "type": "support_breakdown",
                "severity": 30,
                "message": f"BREAKDOWN: Price broke support at {support:.2f}",
                "action": "Exit long positions, consider short",
                "data": {"support": round(support, 2), "current": round(current, 2)}
            }
        return None

    def _check_volume_anomaly(self, prices: List[float], volumes: List[int]) -> Optional[Dict]:
        """Detect unusual volume with price drop."""
        n = len(prices)
        if n < 10 or not volumes or len(volumes) < 10:
            return None

        avg_vol = sum(volumes[-20:]) / min(20, len(volumes))
        current_vol = volumes[-1]
        vol_ratio = current_vol / avg_vol if avg_vol > 0 else 1

        price_change = (prices[-1] - prices[-2]) / prices[-2] * 100 if len(prices) >= 2 else 0

        if vol_ratio > 3 and price_change < -1:
            return {
                "type": "volume_anomaly_down",
                "severity": 25,
                "message": f"High volume ({vol_ratio:.1f}x avg) with price drop - smart money selling",
                "action": "Exit or reduce position",
                "data": {"vol_ratio": round(vol_ratio, 2), "price_change": round(price_change, 2)}
            }

        if vol_ratio > 3 and price_change > 1:
            return {
                "type": "volume_anomaly_up",
                "severity": 5,
                "message": f"High volume ({vol_ratio:.1f}x avg) with price rise - strong buying",
                "action": "Momentum opportunity, watch for continuation",
                "data": {"vol_ratio": round(vol_ratio, 2), "price_change": round(price_change, 2)}
            }
        return None

    def _check_overextension(self, prices: List[float]) -> Optional[Dict]:
        """Price too far from moving average - likely to revert."""
        n = len(prices)
        if n < 20:
            return None

        sma20 = sum(prices[-20:]) / 20
        deviation = (prices[-1] - sma20) / sma20 * 100

        if deviation > 8:
            return {
                "type": "overbought_extension",
                "severity": 20,
                "message": f"Price {deviation:.1f}% above SMA20 - overextended, expect mean reversion",
                "action": "Don't chase, wait for pullback to SMA",
                "data": {"sma20": round(sma20, 2), "deviation_pct": round(deviation, 2)}
            }
        if deviation < -8:
            return {
                "type": "oversold_extension",
                "severity": 15,
                "message": f"Price {abs(deviation):.1f}% below SMA20 - oversold, potential bounce",
                "action": "Watch for reversal entry, oversold bounce possible",
                "data": {"sma20": round(sma20, 2), "deviation_pct": round(deviation, 2)}
            }
        return None

    def _check_reversal_pattern(self, prices: List[float]) -> Optional[Dict]:
        """Detect sharp reversal patterns."""
        n = len(prices)
        if n < 10:
            return None

        # Check for sudden direction change
        short_trend = prices[-1] - prices[-3]
        medium_trend = prices[-3] - prices[-6]

        if medium_trend > 0 and short_trend < 0 and abs(short_trend) > abs(medium_trend) * 0.5:
            return {
                "type": "bearish_reversal",
                "severity": 20,
                "message": "Sharp reversal detected - price reversing recent uptrend",
                "action": "Protect gains, tighten stops",
                "data": {"short_move": round(short_trend, 2), "medium_move": round(medium_trend, 2)}
            }

        if medium_trend < 0 and short_trend > 0 and abs(short_trend) > abs(medium_trend) * 0.5:
            return {
                "type": "bullish_reversal",
                "severity": 10,
                "message": "Reversal detected - price reversing recent downtrend",
                "action": "Potential entry opportunity",
                "data": {"short_move": round(short_trend, 2), "medium_move": round(medium_trend, 2)}
            }
        return None

    def get_risk_trend(self, symbol: str) -> Dict:
        """Get risk score trend over time."""
        history = self._risk_history.get(symbol, [])
        if len(history) < 2:
            return {"trend": "unknown", "data_points": len(history)}

        recent = history[-5:]
        scores = [h["risk_score"] for h in recent]

        avg_recent = sum(scores) / len(scores)
        avg_older = sum(h["risk_score"] for h in history[-10:-5]) / min(5, max(1, len(history[-10:-5]))) if len(history) >= 10 else avg_recent

        if avg_recent > avg_older * 1.2:
            trend = "increasing"
        elif avg_recent < avg_older * 0.8:
            trend = "decreasing"
        else:
            trend = "stable"

        return {
            "trend": trend,
            "current_score": scores[-1] if scores else 0,
            "avg_recent": round(avg_recent, 1),
            "data_points": len(history)
        }


risk_detector = RiskDetector()
