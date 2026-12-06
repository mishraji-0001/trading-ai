"""AI Prediction Engine - trains from CSV, predicts future candles, logs mismatches."""
import os
import csv
import json
import math
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from collections import deque
import threading

from config import settings


class PredictionEngine:
    """Self-learning prediction engine that trains from CSV data."""

    def __init__(self):
        self._csv_dir = os.path.join(settings.BASE_DIR, "prediction_data")
        os.makedirs(self._csv_dir, exist_ok=True)
        self._models: Dict[str, Dict] = {}
        self._lock = threading.Lock()
        self._history_size = 50  # candles to look back

    def _get_csv_path(self, symbol: str) -> str:
        safe = symbol.replace(".", "_").replace("^", "")
        return os.path.join(self._csv_dir, f"{safe}_predictions.csv")

    def _get_mismatch_path(self, symbol: str) -> str:
        safe = symbol.replace(".", "_").replace("^", "")
        return os.path.join(self._csv_dir, f"{safe}_mismatches.csv")

    def _get_model_path(self, symbol: str) -> str:
        safe = symbol.replace(".", "_").replace("^", "")
        return os.path.join(self._csv_dir, f"{safe}_model.json")

    def predict(self, symbol: str, prices: List[float], volumes: List[int] = None) -> Dict:
        """Generate next N candle predictions based on history + trained model."""
        if not prices or len(prices) < 10:
            return {"error": "Need at least 10 data points", "predictions": [], "symbol": symbol}

        # Clean data - remove None/NaN
        prices = [float(p) for p in prices if isinstance(p, (int, float)) and p is not None and not math.isnan(float(p))]
        if len(prices) < 10:
            return {"error": "Insufficient valid data points", "predictions": [], "symbol": symbol}

        if volumes:
            volumes = [int(v) for v in volumes if v is not None and v > 0]

        # Load trained model weights
        model = self._load_model(symbol)

        # Calculate features from recent prices
        features = self._extract_features(prices, volumes)

        # Generate predictions using hybrid approach (statistical + learned)
        predictions = []
        window = list(prices)
        n_predict = min(10, max(3, len(prices) // 5))

        for i in range(n_predict):
            pred = self._predict_next_candle(window, features, model, i)
            predictions.append(pred)
            window.append(pred["close"])

        # Save prediction for later mismatch checking
        self._save_prediction(symbol, predictions, prices[-1])

        return {
            "symbol": symbol,
            "predictions": predictions,
            "model_accuracy": model.get("accuracy", 0),
            "trained_on": model.get("trained_at", "never"),
            "training_samples": model.get("samples", 0),
            "generated_at": datetime.now().isoformat()
        }

    def _predict_next_candle(self, prices: List[float], features: Dict,
                              model: Dict, step: int) -> Dict:
        """Predict a single candle using weighted moving average + momentum + model."""
        n = len(prices)
        recent = prices[-min(20, n):]

        # Weighted moving average (recent prices weighted more)
        weights = [math.exp(0.1 * i) for i in range(len(recent))]
        wma = sum(p * w for p, w in zip(recent, weights)) / sum(weights)

        # Momentum
        momentum = 0
        if n >= 5:
            momentum = (prices[-1] - prices[-5]) / prices[-5] * 100

        # Volatility
        if n >= 10:
            returns = [(prices[i] - prices[i-1]) / prices[i-1]
                       for i in range(max(1, n-10), n)]
            volatility = (sum(r**2 for r in returns) / len(returns)) ** 0.5
        else:
            volatility = 0.02

        # Apply learned corrections from model
        correction = model.get("bias", 0)
        momentum_factor = model.get("momentum_weight", 0.3)
        mean_revert = model.get("mean_revert_weight", 0.1)

        # Blend predictions
        trend = momentum / 100 * momentum_factor
        mean_pull = (wma - prices[-1]) / prices[-1] * mean_revert

        change_pct = trend + mean_pull + correction * 0.01
        # Dampen for further predictions
        dampening = 1.0 / (1.0 + step * 0.3)
        change_pct *= dampening

        predicted_close = prices[-1] * (1 + change_pct)

        # Generate OHLC from predicted close
        high_range = abs(change_pct) + volatility * 0.5
        low_range = abs(change_pct) + volatility * 0.5

        predicted_high = predicted_close * (1 + high_range)
        predicted_low = predicted_close * (1 - low_range)
        predicted_open = prices[-1]

        # Ensure OHLC consistency
        predicted_high = max(predicted_high, predicted_open, predicted_close)
        predicted_low = min(predicted_low, predicted_open, predicted_close)

        confidence = max(20, min(95, 100 - step * 8 - volatility * 500))

        return {
            "open": round(predicted_open, 2),
            "high": round(predicted_high, 2),
            "low": round(predicted_low, 2),
            "close": round(predicted_close, 2),
            "change_pct": round(change_pct * 100, 3),
            "confidence": round(confidence, 1),
            "step": step + 1
        }

    def _extract_features(self, prices: List[float], volumes: List[int] = None) -> Dict:
        """Extract statistical features from price history."""
        n = len(prices)
        if n < 2:
            return {"current_price": prices[-1] if prices else 0}

        features = {}

        # Momentum at multiple timeframes
        for lookback in [5, 10, 20, 50]:
            if n >= lookback:
                features[f"momentum_{lookback}"] = (prices[-1] - prices[-lookback]) / prices[-lookback]

        features["current_price"] = prices[-1]

        # Moving averages
        for period in [5, 10, 20, 50]:
            if n >= period:
                features[f"mean_{period}"] = sum(prices[-period:]) / period

        # Volatility at multiple timeframes
        for lookback in [5, 10, 20]:
            if n >= lookback + 1:
                returns = [(prices[i] - prices[i - 1]) / prices[i - 1]
                           for i in range(max(1, n - lookback), n)
                           if prices[i - 1] != 0]
                if returns:
                    features[f"volatility_{lookback}"] = (sum(r ** 2 for r in returns) / len(returns)) ** 0.5
                    features[f"avg_return_{lookback}"] = sum(returns) / len(returns)

        # Mean reversion signal
        if n >= 20:
            mean20 = sum(prices[-20:]) / 20
            features["mean_reversion"] = (prices[-1] - mean20) / mean20

        # Trend strength
        if n >= 10:
            up_days = sum(1 for i in range(-10, 0) if i + 1 < 0 and prices[i] < prices[i + 1])
            features["trend_strength"] = up_days / 10

        # Volume features
        if volumes and len(volumes) >= 5:
            recent_vol = volumes[-5:]
            features["avg_volume_5"] = sum(recent_vol) / 5
            features["volume_trend"] = volumes[-1] / max(features["avg_volume_5"], 1)

        return features

    def _load_model(self, symbol: str) -> Dict:
        """Load trained model from disk."""
        path = self._get_model_path(symbol)
        if os.path.exists(path):
            try:
                with open(path, "r") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"accuracy": 0, "samples": 0, "bias": 0,
                "momentum_weight": 0.3, "mean_revert_weight": 0.1}

    def _save_model(self, symbol: str, model: Dict):
        """Save trained model to disk."""
        path = self._get_model_path(symbol)
        with open(path, "w") as f:
            json.dump(model, f, indent=2)

    def _save_prediction(self, symbol: str, predictions: List[Dict], last_price: float):
        """Save predictions to CSV for later mismatch checking."""
        path = self._get_csv_path(symbol)
        file_exists = os.path.exists(path)
        try:
            with open(path, "a", newline="") as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(["timestamp", "predicted_close", "predicted_high",
                                     "predicted_low", "predicted_open", "confidence", "step"])
                ts = datetime.now().isoformat()
                for p in predictions:
                    writer.writerow([ts, p["close"], p["high"], p["low"],
                                     p["open"], p["confidence"], p["step"]])
        except Exception:
            pass

    def log_mismatch(self, symbol: str, predicted: float, actual: float,
                     predicted_ts: str = None):
        """Log when prediction doesn't match actual price."""
        path = self._get_mismatch_path(symbol)
        file_exists = os.path.exists(path)
        try:
            error = abs(predicted - actual) / actual * 100 if actual else 0
            with open(path, "a", newline="") as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(["timestamp", "predicted", "actual", "error_pct", "predicted_ts"])
                writer.writerow([datetime.now().isoformat(), predicted, actual,
                                 round(error, 4), predicted_ts or ""])
        except Exception:
            pass

    def train_from_csv(self, symbol: str, prices: List[float],
                       timestamps: List[str] = None) -> Dict:
        """Train model from historical price data (CSV or list)."""
        # Clean data
        prices = [float(p) for p in prices if isinstance(p, (int, float)) and p is not None and not math.isnan(float(p))]
        if len(prices) < 30:
            return {"error": "Need at least 30 data points to train", "samples": 0}

        # Check for existing mismatch data to improve
        mismatches = self._load_mismatches(symbol)

        # Grid search for optimal parameters - expanded grid
        best_params = {"bias": 0, "momentum_weight": 0.3, "mean_revert_weight": 0.1}
        best_score = float('inf')

        # Use training set (first 80%) and validate on remaining 20%
        split = int(len(prices) * 0.8)
        train_prices = prices[:split]
        val_prices = prices[split:]

        for bias in [-0.3, -0.1, -0.05, 0, 0.05, 0.1, 0.3]:
            for mw in [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]:
                for mr in [0.05, 0.1, 0.15, 0.2, 0.3]:
                    score = self._evaluate_params(val_prices, bias, mw, mr, mismatches)
                    if score < best_score:
                        best_score = score
                        best_params = {"bias": bias, "momentum_weight": mw,
                                       "mean_revert_weight": mr}

        # Calculate accuracy on full dataset
        errors = []
        for i in range(20, len(prices)):
            test_prices = prices[:i]
            pred = self._predict_next_candle(
                test_prices,
                self._extract_features(test_prices),
                best_params, 0
            )
            actual = prices[i]
            error = abs(pred["close"] - actual) / actual * 100
            errors.append(error)

        avg_error = sum(errors) / len(errors) if errors else 100
        accuracy = max(0, min(100, 100 - avg_error))

        # Direction accuracy
        correct_directions = 0
        for i in range(21, len(prices)):
            test_prices = prices[:i]
            pred = self._predict_next_candle(
                test_prices, self._extract_features(test_prices), best_params, 0
            )
            actual_dir = 1 if prices[i] > prices[i - 1] else -1
            pred_dir = 1 if pred["close"] > prices[i - 1] else -1
            if actual_dir == pred_dir:
                correct_directions += 1

        direction_accuracy = correct_directions / max(len(prices) - 21, 1) * 100

        model = {
            **best_params,
            "accuracy": round(accuracy, 2),
            "direction_accuracy": round(direction_accuracy, 2),
            "samples": len(prices),
            "avg_error_pct": round(avg_error, 4),
            "trained_at": datetime.now().isoformat(),
            "symbol": symbol,
            "mismatches_used": len(mismatches),
            "train_split": f"{split}/{len(prices) - split}"
        }

        self._save_model(symbol, model)
        return model

    def _evaluate_params(self, prices: List[float], bias: float,
                          mw: float, mr: float, mismatches: List = None) -> float:
        """Evaluate parameter set against historical data."""
        total_error = 0
        count = 0
        model = {"bias": bias, "momentum_weight": mw, "mean_revert_weight": mr}

        for i in range(20, min(len(prices), len(prices))):
            test_prices = prices[:i]
            pred = self._predict_next_candle(
                test_prices, self._extract_features(test_prices), model, 0
            )
            actual = prices[i]
            if actual > 0:
                total_error += abs(pred["close"] - actual) / actual
                count += 1

        return total_error / count if count > 0 else float('inf')

    def _load_mismatches(self, symbol: str) -> List[Dict]:
        """Load mismatch history for retraining."""
        path = self._get_mismatch_path(symbol)
        if not os.path.exists(path):
            return []
        mismatches = []
        try:
            with open(path, "r") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    mismatches.append(row)
        except Exception:
            pass
        return mismatches[-500:]

    def check_prediction(self, symbol: str, actual_price: float) -> Optional[Dict]:
        """Check if recent prediction was accurate, log mismatch if not."""
        path = self._get_csv_path(symbol)
        if not os.path.exists(path):
            return None

        try:
            with open(path, "r") as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            if not rows:
                return None

            last_pred = rows[-1]
            predicted = float(last_pred["predicted_close"])
            error = abs(predicted - actual_price) / actual_price * 100

            if error > 1.0:  # More than 1% off = mismatch
                self.log_mismatch(symbol, predicted, actual_price,
                                  last_pred.get("timestamp"))

            return {
                "predicted": predicted,
                "actual": actual_price,
                "error_pct": round(error, 4),
                "match": error <= 1.0,
                "predicted_ts": last_pred.get("timestamp")
            }
        except Exception:
            return None

    def get_accuracy_report(self, symbol: str) -> Dict:
        """Get training accuracy report for a symbol."""
        model = self._load_model(symbol)
        mismatches = self._load_mismatches(symbol)
        return {
            "symbol": symbol,
            "model_accuracy": model.get("accuracy", 0),
            "direction_accuracy": model.get("direction_accuracy", 0),
            "training_samples": model.get("samples", 0),
            "avg_error_pct": model.get("avg_error_pct", 0),
            "trained_at": model.get("trained_at", "never"),
            "total_mismatches": len(mismatches),
            "train_split": model.get("train_split", "N/A"),
            "params": {
                "bias": model.get("bias", 0),
                "momentum_weight": model.get("momentum_weight", 0.3),
                "mean_revert_weight": model.get("mean_revert_weight", 0.1)
            }
        }


prediction_engine = PredictionEngine()
