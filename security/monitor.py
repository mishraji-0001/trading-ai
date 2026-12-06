"""Security monitoring and threat detection."""
import time
import threading
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from collections import defaultdict

from config import settings
from security.logger import security_logger


class SecurityMonitor:
    """Monitors for suspicious activity and threats."""

    def __init__(self):
        self._ip_attempts: Dict[str, List[float]] = defaultdict(list)
        self._alerts: List[Dict] = []
        self._lock = threading.Lock()

    def record_request(self, ip: str, endpoint: str, status_code: int):
        now = time.time()
        with self._lock:
            self._ip_attempts[ip].append(now)
            self._ip_attempts[ip] = [t for t in self._ip_attempts[ip] if now - t < 300]

        if status_code == 401 or status_code == 403:
            self._check_brute_force(ip)
        if status_code == 429:
            self._check_rate_abuse(ip)

    def _check_brute_force(self, ip: str):
        with self._lock:
            attempts = len(self._ip_attempts.get(ip, []))
        if attempts >= settings.BRUTE_FORCE_THRESHOLD:
            self._alert("brute_force", ip, f"Brute force detected: {attempts} failures")

    def _check_rate_abuse(self, ip: str):
        self._alert("rate_abuse", ip, "Rate limit exceeded repeatedly")

    def _alert(self, alert_type: str, ip: str, message: str):
        alert = {
            "type": alert_type,
            "ip": ip,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "severity": "high" if alert_type == "brute_force" else "medium"
        }
        with self._lock:
            self._alerts.append(alert)
            if len(self._alerts) > 500:
                self._alerts = self._alerts[-250:]

        security_logger.log_suspicious(message, ip)

    def get_alerts(self, limit: int = 50, severity: str = None) -> List[Dict]:
        with self._lock:
            alerts = self._alerts
            if severity:
                alerts = [a for a in alerts if a["severity"] == severity]
            return alerts[-limit:]

    def get_ip_stats(self, ip: str) -> Dict:
        with self._lock:
            attempts = self._ip_attempts.get(ip, [])
        now = time.time()
        return {
            "ip": ip,
            "attempts_5m": sum(1 for t in attempts if now - t < 300),
            "attempts_1h": sum(1 for t in attempts if now - t < 3600),
            "total_tracked": len(attempts)
        }

    def block_ip(self, ip: str):
        security_logger.log_event("ip_blocked", f"IP blocked: {ip}")

    def get_threat_summary(self) -> Dict:
        with self._lock:
            recent = [a for a in self._alerts
                      if datetime.fromisoformat(a["timestamp"]) > datetime.now() - timedelta(hours=24)]
        return {
            "total_alerts_24h": len(recent),
            "brute_force_count": sum(1 for a in recent if a["type"] == "brute_force"),
            "rate_abuse_count": sum(1 for a in recent if a["type"] == "rate_abuse"),
            "unique_ips": len(set(a["ip"] for a in recent)),
            "last_updated": datetime.now().isoformat()
        }


security_monitor = SecurityMonitor()
