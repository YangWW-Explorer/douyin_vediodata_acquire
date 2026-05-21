from __future__ import annotations

import json
import re
import time
from typing import Any

import httpx

from src.utils.config_loader import get_ai_config, get_settings


class AIClient:
    def __init__(self) -> None:
        self.config = get_ai_config()

    def generate_json(self, prompt: str) -> dict[str, Any]:
        payload = {
            "model": self.config["model"],
            "messages": [
                {"role": "system", "content": "你必须返回合法 JSON。"},
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
        }
        text = self._request(payload)
        return self._parse_json(text)

    def _request(self, payload: dict[str, Any]) -> str:
        if not self.config.get("api_key"):
            raise RuntimeError("缺少 AI_API_KEY 或 config/ai.yaml 中的 api_key。")
        headers = {
            "Authorization": f"Bearer {self.config['api_key']}",
            "Content-Type": "application/json",
        }
        retries = int(get_settings().get("sync", {}).get("retry_times", 3))
        last_error: Exception | None = None
        for attempt in range(1, retries + 1):
            try:
                with httpx.Client(timeout=60) as client:
                    response = client.post(
                        f"{self.config['base_url'].rstrip('/')}/chat/completions",
                        headers=headers,
                        json=payload,
                    )
                    response.raise_for_status()
                body = response.json()
                return body["choices"][0]["message"]["content"]
            except Exception as exc:
                last_error = exc
                if attempt == retries:
                    break
                time.sleep(attempt)
        raise RuntimeError(f"AI 请求失败: {last_error}")

    def _parse_json(self, text: str) -> dict[str, Any]:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, re.S)
            if match:
                return json.loads(match.group(0))
            return {"summary": text, "raw_text": text}
