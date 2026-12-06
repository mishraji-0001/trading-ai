"""CSRF protection for web routes."""
import secrets
from functools import wraps
from flask import request, session, abort


def generate_csrf_token() -> str:
    """Generate a CSRF token."""
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(32)
    return session["_csrf_token"]


def validate_csrf_token(token: str) -> bool:
    """Validate a CSRF token."""
    expected = session.get("_csrf_token")
    if not expected:
        return False
    return secrets.compare_digest(token, expected)


def csrf_protect(f):
    """Decorator to protect routes with CSRF."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if request.method in ("POST", "PUT", "DELETE", "PATCH"):
            token = request.form.get("_csrf_token") or request.headers.get("X-CSRF-Token")
            if not token or not validate_csrf_token(token):
                abort(403)
        return f(*args, **kwargs)
    return decorated
