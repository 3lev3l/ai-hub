# -*- coding: utf-8 -*-
"""通用记忆：偏好、对话、跨模块共享状态。落盘 JSON。"""
import json
import os
import threading
from datetime import datetime

from config import MEMORY_FILE


class Memory:
    def __init__(self, path=MEMORY_FILE):
        self.path = path
        self._lock = threading.Lock()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.data = self._load()

    def _load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {"preferences": {}, "conversations": {}, "facts": []}

    def _save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    # ---- 偏好 ----
    def set_pref(self, key, value):
        with self._lock:
            self.data.setdefault("preferences", {})[key] = value
            self._save()

    def get_pref(self, key, default=None):
        return self.data.get("preferences", {}).get(key, default)

    # ---- 对话 ----
    def append(self, channel, role, text):
        with self._lock:
            conv = self.data.setdefault("conversations", {}).setdefault(channel, [])
            conv.append({"role": role, "text": text, "time": datetime.now().isoformat(timespec="seconds")})
            del conv[:-40]
            self._save()

    def history(self, channel, limit=8):
        conv = self.data.get("conversations", {}).get(channel, [])
        return [(c["role"], c["text"]) for c in conv[-limit:]]

    # ---- 长期事实 ----
    def add_fact(self, fact):
        with self._lock:
            facts = self.data.setdefault("facts", [])
            if fact not in facts:
                facts.append(fact)
            self._save()

    def facts(self):
        return self.data.get("facts", [])
