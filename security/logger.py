"""Security event logging."""
import os
import json
from datetime import datetime
from typing import Dict, Any, Optional
from threading import Lock

from config import settings


class SecurityLogger:
    """Logs security events to file and memory."""

    def __init__(self):
        self._log_dir = os.path.join(settings.BASE_DIR, "logs")
        os.makedirs(self._log_dir, exist_ok=True)
        self._log_file = os.path.join(self._log_dir, "security.log")
        self._events = []
        self._lock = Lock()

    def log_event(self, event_type: str, message: str, details: Dict = None):
        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": event_type,
            "message": message,
            "details": details or {}
        }

        with self._lock:
            self._events.append(entry)
            if len(self._events) > 10000:
                self._events = self._events[-5000:]

        try:
            with open(self._log_file, "a") as f:
                f.write(json.dumps(entry) + "\n")
        except Exception:
            pass

    def log_login(self, username: str, status: str, ip: str = None):
        self.log_event("login", f"{status}: {username}", {"ip": ip})

    def log_failed_login(self, username: str, reason: str, ip: str = None):
        self.log_event("failed_login", f"{reason}: {username}", {"ip": ip})

    def log_registration(self, username: str):
        self.log_event("registration", f"New user: {username}")

    def log_rate_limit(self, endpoint: str, ip: str):
        self.log_event("rate_limit", f"Exceeded: {endpoint}", {"ip": ip})

    def log_suspicious(self, activity: str, ip: str = None, details: Dict = None):
        self.log_event("suspicious", activity, {"ip": ip, **(details or {})})

    def log_encryption(self, action: str, target: str):
        self.log_event("encryption", f"{action}: {target}")

    def get_events(self, event_type: str = None, limit: int = 100) -> list:
        with self._lock:
            events = self._events
            if event_type:
                events = [e for e in events if e["type"] == event_type]
            return events[-limit:]

    def get_failed_logins(self, minutes: int = 60) -> list:
        cutoff = datetime.now().timestamp() - (minutes * 60)
        with self._lock:
            return [
                e for e in self._events
                if e["type"] == "failed_login"
                and datetime.fromisoformat(e["timestamp"]).timestamp() > cutoff
            ]

    def clear_events(self):
        with self._lock:
            self._events.clear()


security_logger = SecurityLogger()
