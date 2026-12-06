"""Simple in-memory rate limiter."""
import time
import threading
from typing import Dict, Tuple
from functools import wraps
from flask import request, jsonify


class RateLimiter:
    """Token bucket rate limiter."""

    def __init__(self):
        self._buckets: Dict[str, Tuple[float, int]] = {}
        self._lock = threading.Lock()

    def is_allowed(self, key: str, limit: int = 60, window: int = 60) -> bool:
        now = time.time()
        with self._lock:
            if key not in self._buckets:
                self._buckets[key] = (now, limit - 1)
                return True

            last_time, remaining = self._buckets[key]
            elapsed = now - last_time

            if elapsed >= window:
                self._buckets[key] = (now, limit - 1)
                return True

            if remaining <= 0:
                return False

            self._buckets[key] = (last_time, remaining - 1)
            return True

    def get_remaining(self, key: str, limit: int = 60, window: int = 60) -> int:
        now = time.time()
        with self._lock:
            if key not in self._buckets:
                return limit
            last_time, remaining = self._buckets[key]
            elapsed = now - last_time
            if elapsed >= window:
                return limit
            return max(0, remaining)


rate_limiter = RateLimiter()


def rate_limit(limit: int = 60, window: int = 60):
    """Decorator for rate limiting Flask routes."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            client_ip = request.remote_addr or "unknown"
            key = f"{f.__name__}:{client_ip}"

            if not rate_limiter.is_allowed(key, limit, window):
                remaining = rate_limiter.get_remaining(key, limit, window)
                return jsonify({
                    "error": "Rate limit exceeded",
                    "retry_after": window
                }), 429

            return f(*args, **kwargs)
        return decorated_function
    return decorator
