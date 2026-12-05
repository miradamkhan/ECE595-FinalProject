"""
Shared Purdue GenAI API client with rate limiting and bounded retries.
Never logs or prints the API key.
"""

from __future__ import annotations

import os
import random
import time
from pathlib import Path
from typing import Any

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_dotenv(path: Path | None = None) -> None:
    path = path or (ROOT / ".env")
    if not path.exists():
        raise RuntimeError(f"Missing {path}")
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def load_config(path: Path | None = None) -> dict[str, Any]:
    path = path or (ROOT / "config" / "experiment_config.yaml")
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


class RateLimiter:
    """Shared minimum interval limiter (~rpm requests per minute)."""

    def __init__(self, rpm: float) -> None:
        self.min_interval = 60.0 / float(rpm)
        self._last = 0.0

    def wait(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self._last = time.monotonic()


class GenAIClient:
    def __init__(self, config: dict[str, Any] | None = None) -> None:
        load_dotenv()
        self.config = config or load_config()
        api = self.config["api"]
        self.base_url = os.environ.get("GENAI_BASE_URL", api["base_url"]).rstrip("/")
        self.timeout = int(api.get("timeout_seconds", 120))
        self.max_retries = int(api.get("max_retries", 5))
        self.backoff_base = float(api.get("backoff_base_seconds", 2))
        rpm = float(os.environ.get("GENAI_RATE_LIMIT_RPM", api.get("rate_limit_rpm", 15)))
        self.limiter = RateLimiter(rpm)

        api_key = os.environ.get("GENAI_API_KEY", "").strip()
        if not api_key or api_key.startswith("paste_your_"):
            raise RuntimeError("GENAI_API_KEY missing or placeholder")
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        self.session = requests.Session()

    def chat_completion(
        self,
        model: str,
        messages: list[dict[str, str]],
        *,
        temperature: float | None = None,
        top_p: float | None = None,
        max_tokens: int | None = None,
        extra_body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        gen = self.config.get("generation", {})
        body: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": False,
            "temperature": gen.get("temperature", 0) if temperature is None else temperature,
            "top_p": gen.get("top_p", 1) if top_p is None else top_p,
            "max_tokens": gen.get("max_tokens", 512) if max_tokens is None else max_tokens,
        }
        # Optional backend-specific knobs (e.g., Qwen thinking controls) via extra_body.
        if extra_body:
            body.update(extra_body)

        url = f"{self.base_url}{self.config['api']['chat_completions_path']}"
        last_error: Exception | None = None

        for attempt in range(self.max_retries + 1):
            self.limiter.wait()
            try:
                resp = self.session.post(
                    url, headers=self.headers, json=body, timeout=self.timeout
                )
            except requests.RequestException as exc:
                last_error = exc
                self._sleep_backoff(attempt)
                continue

            # Explicit rate-limit HTTP statuses
            if resp.status_code in (429, 503, 502, 504):
                last_error = RuntimeError(f"HTTP {resp.status_code}: {resp.text[:200]}")
                self._sleep_backoff(attempt)
                continue

            if resp.status_code >= 400:
                return {
                    "ok": False,
                    "status_code": resp.status_code,
                    "error": resp.text[:1000],
                    "raw": None,
                    "content": None,
                    "model_returned": None,
                    "usage": None,
                    "finish_reason": None,
                    "reasoning_content": None,
                    "attempts": attempt + 1,
                }

            try:
                data = resp.json()
            except ValueError:
                last_error = RuntimeError("Malformed JSON response")
                self._sleep_backoff(attempt)
                continue

            # Purdue docs: rate limiting may return JSON null
            if data is None:
                last_error = RuntimeError("JSON null response (possible rate limit)")
                self._sleep_backoff(attempt)
                continue

            content, reasoning, finish_reason, model_returned, usage = self._extract(data)
            content_text = (content or "").strip() if isinstance(content, str) else content
            reasoning_text = (reasoning or "").strip() if isinstance(reasoning, str) else reasoning

            # Treat empty assistant text as a transient/malformed failure and retry.
            if not content_text and not reasoning_text:
                last_error = RuntimeError(
                    f"Empty/malformed choices (finish_reason={finish_reason!r})"
                )
                self._sleep_backoff(attempt)
                continue

            return {
                "ok": True,
                "status_code": resp.status_code,
                "error": None,
                "raw": data,
                "content": content_text if isinstance(content_text, str) else content,
                "model_returned": model_returned,
                "usage": usage,
                "finish_reason": finish_reason,
                "reasoning_content": reasoning_text if isinstance(reasoning_text, str) else reasoning,
                "attempts": attempt + 1,
            }

        return {
            "ok": False,
            "status_code": None,
            "error": str(last_error) if last_error else "Unknown failure",
            "raw": None,
            "content": None,
            "model_returned": None,
            "usage": None,
            "finish_reason": None,
            "reasoning_content": None,
            "attempts": self.max_retries + 1,
        }

    def _sleep_backoff(self, attempt: int) -> None:
        # Exponential backoff with light jitter; attempt is 0-indexed.
        delay = self.backoff_base * (2**attempt) + random.uniform(0, 0.5)
        time.sleep(min(delay, 60))

    @staticmethod
    def _extract(data: dict[str, Any]) -> tuple:
        choices = data.get("choices") or []
        if not choices:
            return None, None, None, data.get("model"), data.get("usage")
        choice = choices[0] or {}
        message = choice.get("message") or {}
        content = message.get("content")
        reasoning = message.get("reasoning_content") or message.get("reasoning")
        # Some Ollama/Qwen builds put thinking inside content with tags.
        finish_reason = choice.get("finish_reason")
        return content, reasoning, finish_reason, data.get("model"), data.get("usage")
