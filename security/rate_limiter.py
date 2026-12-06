"""Security-focused rate limiting."""
import time
import threading
from typing import Dict, Tuple
from functools import wraps
from flask import request, jsonify


class SecurityRateLimiter:
    """Advanced rate limiter with sliding window."""

    def __init__(self):
        self._requests: Dict[str, list] = {}
        self._lock = threading.Lock()

    def is_allowed(self, key: str, limit: int, window: int) -> bool:
        now = time.time()
        with self._lock:
            if key not in self._requests:
                self._requests[key] = []

            self._requests[key] = [t for t in self._requests[key] if now - t < window]

            if len(self._requests[key]) >= limit:
                return False

            self._requests[key].append(now)
            return True

    def get_usage(self, key: str, window: int = 60) -> int:
        now = time.time()
        with self._lock:
            timestamps = self._requests.get(key, [])
            return sum(1 for t in timestamps if now - t < window)

    def cleanup(self, max_age: int = 3600):
        now = time.time()
        with self._lock:
            for key in list(self._requests.keys()):
                self._requests[key] = [t for t in self._requests[key] if now - t < max_age]
                if not self._requests[key]:
                    del self._requests[key]


security_rate_limiter = SecurityRateLimiter()


def rate_limit(limit: int = 60, window: int = 60):
    """Rate limit decorator for Flask routes."""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            client_ip = request.remote_addr or "unknown"
            key = f"{request.endpoint}:{client_ip}"

            if not security_rate_limiter.is_allowed(key, limit, window):
                return jsonify({
                    "error": "Rate limit exceeded",
                    "limit": limit,
                    "window": window,
                    "retry_after": window
                }), 429

            return f(*args, **kwargs)
        return decorated
    return decorator


def auth_rate_limit():
    """Strict rate limit for auth endpoints (5 per minute)."""
    return rate_limit(limit=5, window=60)


def api_rate_limit():
    """Standard API rate limit (30 per minute)."""
    return rate_limit(limit=30, window=60)


def read_only_rate_limit():
    """Relaxed rate limit for read-only endpoints (60 per minute)."""
    return rate_limit(limit=60, window=60)
