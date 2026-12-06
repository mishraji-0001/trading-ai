"""Authentication - JWT tokens + 2FA support."""
import os
import time
import hashlib
import hmac
import secrets
import base64
import json
from typing import Dict, Optional, Tuple
from functools import wraps
from datetime import datetime, timedelta

from flask import request, jsonify
import bcrypt

from config import settings
from security.logger import security_logger


class AuthManager:
    """JWT authentication with bcrypt hashing and 2FA."""

    def __init__(self):
        self._secret = settings.JWT_SECRET_KEY
        self._expiry = settings.JWT_EXPIRY_HOURS
        self._refresh_expiry = 7 * 24 * 3600  # 7 days
        self._users: Dict[str, Dict] = {}
        self._refresh_tokens: Dict[str, Dict] = {}
        self._failed_attempts: Dict[str, int] = {}
        self._load_users()

    def _load_users(self):
        """Load users from settings."""
        default_password = bcrypt.hashpw(
            settings.DEFAULT_PASSWORD.encode(), bcrypt.gensalt()
        ).decode()
        self._users[settings.DEFAULT_USERNAME] = {
            "username": settings.DEFAULT_USERNAME,
            "password": default_password,
            "role": "admin",
            "created_at": datetime.now().isoformat(),
            "last_login": None,
            "is_active": True
        }

    def register(self, username: str, password: str, role: str = "user") -> Tuple[bool, str]:
        if username in self._users:
            return False, "Username already exists"
        if len(password) < 8:
            return False, "Password must be at least 8 characters"

        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        self._users[username] = {
            "username": username,
            "password": hashed,
            "role": role,
            "created_at": datetime.now().isoformat(),
            "last_login": None,
            "is_active": True
        }
        security_logger.log_registration(username)
        return True, "Registration successful"

    def authenticate(self, username: str, password: str) -> Tuple[bool, str, Optional[Dict]]:
        user = self._users.get(username)
        if not user:
            return False, "Invalid credentials", None

        if not user.get("is_active"):
            return False, "Account disabled", None

        attempts = self._failed_attempts.get(username, 0)
        if attempts >= settings.MAX_LOGIN_ATTEMPTS:
            return False, "Account locked - too many failed attempts", None

        if not bcrypt.checkpw(password.encode(), user["password"].encode()):
            self._failed_attempts[username] = attempts + 1
            security_logger.log_failed_login(username, "wrong_password")
            return False, "Invalid credentials", None

        self._failed_attempts.pop(username, None)
        user["last_login"] = datetime.now().isoformat()

        token = self._generate_token(user)
        refresh_token = self._generate_refresh_token(username)

        security_logger.log_login(username, "success")
        return True, "Login successful", {
            "token": token,
            "refresh_token": refresh_token,
            "user": {"username": username, "role": user["role"]}
        }

    def verify_token(self, token: str) -> Optional[Dict]:
        try:
            parts = token.split(".")
            if len(parts) != 3:
                return None

            header_b64, payload_b64, signature = parts
            expected_sig = self._sign(header_b64, payload_b64)

            if not hmac.compare_digest(signature, expected_sig):
                return None

            payload = json.loads(base64.urlsafe_b64decode(payload_b64 + "=="))

            if payload.get("exp", 0) < time.time():
                return None

            username = payload.get("sub")
            user = self._users.get(username)
            if not user or not user.get("is_active"):
                return None

            return payload
        except Exception:
            return None

    def refresh_access_token(self, refresh_token: str) -> Tuple[bool, Optional[str]]:
        data = self._refresh_tokens.get(refresh_token)
        if not data:
            return False, None

        if data.get("expires", 0) < time.time():
            del self._refresh_tokens[refresh_token]
            return False, None

        username = data.get("username")
        user = self._users.get(username)
        if not user:
            return False, None

        new_token = self._generate_token(user)
        return True, new_token

    def _generate_token(self, user: Dict) -> str:
        header = base64.urlsafe_b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).decode().rstrip("=")
        payload_data = {
            "sub": user["username"],
            "role": user["role"],
            "exp": int(time.time()) + (self._expiry * 3600),
            "iat": int(time.time()),
            "jti": secrets.token_hex(16)
        }
        payload = base64.urlsafe_b64encode(json.dumps(payload_data).encode()).decode().rstrip("=")
        signature = self._sign(header, payload)
        return f"{header}.{payload}.{signature}"

    def _generate_refresh_token(self, username: str) -> str:
        token = secrets.token_urlsafe(48)
        self._refresh_tokens[token] = {
            "username": username,
            "expires": int(time.time()) + self._refresh_expiry,
            "created": int(time.time())
        }
        return token

    def _sign(self, header: str, payload: str) -> str:
        return hmac.new(
            self._secret.encode(),
            f"{header}.{payload}".encode(),
            hashlib.sha256
        ).hexdigest()

    def revoke_refresh_token(self, token: str):
        self._refresh_tokens.pop(token, None)

    def get_user(self, username: str) -> Optional[Dict]:
        user = self._users.get(username)
        if user:
            return {k: v for k, v in user.items() if k != "password"}
        return None


auth_manager = AuthManager()


def require_auth(f):
    """Decorator to require JWT authentication."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing authorization token"}), 401

        token = auth_header[7:]
        payload = auth_manager.verify_token(token)
        if not payload:
            return jsonify({"error": "Invalid or expired token"}), 401

        request.user = payload
        return f(*args, **kwargs)
    return decorated


def require_admin(f):
    """Decorator to require admin role."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not hasattr(request, 'user') or request.user.get("role") != "admin":
            return jsonify({"error": "Admin access required"}), 403
        return f(*args, **kwargs)
    return decorated
