"""API key and secret management."""
import os
import json
from typing import Dict, Optional
from datetime import datetime

from config import settings
from security.encryption import generate_api_key, generate_secret, encryption
from security.logger import security_logger


class KeyManager:
    """Manages API keys and secrets with encryption at rest."""

    def __init__(self):
        self._keys_file = os.path.join(settings.BASE_DIR, ".keys.json")
        self._keys: Dict[str, Dict] = {}
        self._load_keys()

    def _load_keys(self):
        if os.path.exists(self._keys_file):
            try:
                with open(self._keys_file, "r") as f:
                    self._keys = json.load(f)
            except Exception:
                self._keys = {}

    def _save_keys(self):
        with open(self._keys_file, "w") as f:
            json.dump(self._keys, f, indent=2)
        os.chmod(self._keys_file, 0o600)

    def store_key(self, name: str, value: str, encrypted: bool = True) -> str:
        if encrypted:
            value = encryption.encrypt(value)
        self._keys[name] = {
            "value": value,
            "encrypted": encrypted,
            "created_at": datetime.now().isoformat()
        }
        self._save_keys()
        security_logger.log_event("key_stored", f"Key: {name}")
        return name

    def get_key(self, name: str) -> Optional[str]:
        key_data = self._keys.get(name)
        if not key_data:
            return settings.OPENAI_API_KEY if name == "openai" else None

        value = key_data["value"]
        if key_data.get("encrypted"):
            return encryption.decrypt(value)
        return value

    def delete_key(self, name: str) -> bool:
        if name in self._keys:
            del self._keys[name]
            self._save_keys()
            return True
        return False

    def list_keys(self) -> Dict[str, Dict]:
        return {k: {"created_at": v["created_at"], "encrypted": v["encrypted"]}
                for k, v in self._keys.items()}

    def rotate_key(self, name: str) -> str:
        new_value = generate_api_key()
        self.store_key(name, new_value, encrypted=True)
        security_logger.log_event("key_rotated", f"Key: {name}")
        return new_value


key_manager = KeyManager()
