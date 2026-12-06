"""Input validation and sanitization."""
import re
from typing import Any, Optional


# Indian stock symbol patterns
NSE_SYMBOL = re.compile(r'^[A-Z0-9]{1,20}$')
NSE_FULL = re.compile(r'^[A-Z0-9]{1,20}\.(NS|BO)$')
BSE_CODE = re.compile(r'^[0-9]{6}$')


def validate_symbol(symbol: str) -> bool:
    """Validate Indian stock symbol."""
    if not symbol:
        return False
    symbol = symbol.upper().strip()
    return bool(NSE_SYMBOL.match(symbol) or NSE_FULL.match(symbol))


def validate_email(email: str) -> bool:
    pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    return bool(pattern.match(email))


def validate_username(username: str) -> bool:
    if not username or len(username) < 3 or len(username) > 30:
        return False
    return bool(re.match(r'^[a-zA-Z0-9_-]+$', username))


def validate_password(password: str) -> tuple[bool, str]:
    if len(password) < 8:
        return False, "Password must be at least 8 characters"
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain uppercase letter"
    if not re.search(r'[a-z]', password):
        return False, "Password must contain lowercase letter"
    if not re.search(r'[0-9]', password):
        return False, "Password must contain digit"
    return True, "Valid"


def sanitize_string(value: str, max_length: int = 500) -> str:
    """Remove dangerous characters and limit length."""
    if not isinstance(value, str):
        return ""
    value = value.strip()
    value = re.sub(r'[<>"\']', '', value)
    value = re.sub(r'javascript:', '', value, flags=re.IGNORECASE)
    value = re.sub(r'on\w+\s*=', '', value, flags=re.IGNORECASE)
    return value[:max_length]


def validate_number(value: Any, min_val: float = None, max_val: float = None) -> bool:
    try:
        num = float(value)
        if min_val is not None and num < min_val:
            return False
        if max_val is not None and num > max_val:
            return False
        return True
    except (TypeError, ValueError):
        return False


def validate_json(data: Any, required_keys: list = None) -> bool:
    if not isinstance(data, dict):
        return False
    if required_keys:
        return all(k in data for k in required_keys)
    return True
