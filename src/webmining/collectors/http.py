"""Client HTTP dùng chung: giới hạn tần suất, thử lại lỗi tạm thời, ghi log từng request."""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from tenacity import (
    Retrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

REDACTED = "***"
TRANSIENT_STATUS = {429, 500, 502, 503, 504}


class TransientError(Exception):
    """Lỗi tạm thời (HTTP 429 hoặc 5xx): nên thử lại với backoff."""


class ApiClient:
    """Gửi GET với độ trễ tối thiểu giữa các request, thử lại khi lỗi tạm thời, và ghi log JSONL.

    Log không chứa khóa API: tham số `key` được thay bằng `***`.
    """

    def __init__(
        self,
        user_agent: str,
        delay_seconds: float,
        log_path: Path,
        timeout: float = 30.0,
        max_attempts: int = 4,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._http = httpx.Client(
            headers={"User-Agent": user_agent},
            timeout=timeout,
            follow_redirects=True,
            transport=transport,
        )
        self._delay = delay_seconds
        self._max_attempts = max_attempts
        self._log_path = log_path
        self._log_path.parent.mkdir(parents=True, exist_ok=True)
        self._last_request_at: float | None = None

    def close(self) -> None:
        self._http.close()

    def get(self, url: str, params: dict[str, Any] | None = None) -> httpx.Response:
        """Trả về phản hồi. Lỗi 4xx (trừ 429) không thử lại mà trả về để bên gọi xử lý."""
        params = params or {}
        retrying = Retrying(
            stop=stop_after_attempt(self._max_attempts),
            wait=wait_exponential_jitter(multiplier=2.0, max=60.0),
            retry=retry_if_exception_type((TransientError, httpx.TransportError)),
            reraise=True,
        )
        return retrying(self._send_once, url, params)

    def _send_once(self, url: str, params: dict[str, Any]) -> httpx.Response:
        self._wait_turn()
        started = time.monotonic()
        status: int | None = None
        error: str | None = None
        try:
            response = self._http.get(url, params=params)
            status = response.status_code
            if status in TRANSIENT_STATUS:
                raise TransientError(f"HTTP {status} từ {url}")
            return response
        except httpx.TransportError as exc:
            error = type(exc).__name__
            raise
        finally:
            elapsed = time.monotonic() - started
            self._log(url, params, status, elapsed, error)

    def _wait_turn(self) -> None:
        if self._last_request_at is not None:
            remaining = self._delay - (time.monotonic() - self._last_request_at)
            if remaining > 0:
                time.sleep(remaining)
        self._last_request_at = time.monotonic()

    def _log(
        self,
        url: str,
        params: dict[str, Any],
        status: int | None,
        elapsed: float,
        error: str | None,
    ) -> None:
        safe_params = {k: (REDACTED if k == "key" else v) for k, v in params.items()}
        entry = {
            "ts": datetime.now(UTC).isoformat(timespec="seconds"),
            "url": url,
            "params": safe_params,
            "status": status,
            "elapsed_s": round(elapsed, 3),
            "error": error,
        }
        with self._log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


__all__ = ["ApiClient", "TransientError"]
