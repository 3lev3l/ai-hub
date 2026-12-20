# -*- coding: utf-8 -*-
"""本地大模型封装：Ollama HTTP API，urllib 零额外依赖。"""
import json
import urllib.request
import urllib.error

from config import OLLAMA_HOST, OLLAMA_MODEL


class LocalLLM:
    def __init__(self, model=None, host=None, timeout=180):
        self.host = (host or OLLAMA_HOST).rstrip("/")
        self.model = model or OLLAMA_MODEL
        self.timeout = timeout

    def chat(self, system, user, history=None, temperature=0.8, max_tokens=512):
        """返回模型文本。history 为 [(role, text), ...]。失败时返回可读错误串。"""
        lines = [system.strip()]
        for role, text in (history or []):
            lines.append(f"{role}: {text}")
        lines.append(f"用户: {user}")
        lines.append("助手:")
        prompt = "\n".join(lines)

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        req = urllib.request.Request(
            self.host + "/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            return body.get("response", "").strip()
        except urllib.error.URLError as e:
            return f"[模型未就绪] 请启动 Ollama 并拉取 {self.model}。{e}"

    def is_ready(self):
        """检测 Ollama 是否在线。"""
        try:
            with urllib.request.urlopen(self.host + "/api/tags", timeout=5):
                return True
        except Exception:
            return False
