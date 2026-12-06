"""Alert management for price signals and notifications."""
from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import os

from data import database
from realtime.sse import sse_manager


class AlertManager:
    """Manages user alerts and notifications."""

    def __init__(self):
        self._active_alerts: Dict[str, List[Dict]] = {}

    def create_alert(self, user_id: str, symbol: str, alert_type: str,
                     condition: str, value: float) -> Dict:
        alert = {
            "user_id": user_id,
            "symbol": symbol,
            "type": alert_type,
            "condition": condition,
            "value": value,
            "created_at": datetime.now().isoformat(),
            "triggered": False,
            "id": f"{user_id}:{symbol}:{alert_type}"
        }

        if user_id not in self._active_alerts:
            self._active_alerts[user_id] = []
        self._active_alerts[user_id].append(alert)
        return alert

    def check_alerts(self, symbol: str, current_price: float) -> List[Dict]:
        triggered = []
        for user_id, alerts in self._active_alerts.items():
            for alert in alerts:
                if alert["symbol"] == symbol and not alert["triggered"]:
                    if self._evaluate(alert, current_price):
                        alert["triggered"] = True
                        triggered.append(alert)
                        sse_manager.send_alert({
                            "user_id": user_id,
                            "symbol": symbol,
                            "message": f"{symbol} {alert['type']}: {current_price}"
                        })
        return triggered

    def _evaluate(self, alert: Dict, current_price: float) -> bool:
        cond = alert["condition"]
        val = alert["value"]
        if cond == "above":
            return current_price > val
        elif cond == "below":
            return current_price < val
        elif cond == "crosses_above":
            return current_price >= val
        elif cond == "crosses_below":
            return current_price <= val
        return False

    def get_user_alerts(self, user_id: str) -> List[Dict]:
        return self._active_alerts.get(user_id, [])

    def delete_alert(self, user_id: str, alert_id: str) -> bool:
        if user_id in self._active_alerts:
            self._active_alerts[user_id] = [
                a for a in self._active_alerts[user_id] if a.get("id") != alert_id
            ]
            return True
        return False

    def get_pending_count(self, user_id: str) -> int:
        alerts = self._active_alerts.get(user_id, [])
        return sum(1 for a in alerts if not a.get("triggered"))


alert_manager = AlertManager()
