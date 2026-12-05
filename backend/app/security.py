"""Enterprise Security, DDoS Rate Limiting, Cost Guardrails & Upload Validation.

Protects MyVoice MyCyberSecurity against DDoS, brute-force login attempts,
unbounded Gemini/TTS billing, oversized uploads, and unauthorized API scraping.
"""
from __future__ import annotations

import datetime
import hmac
import os
import re
import time
from collections import OrderedDict, defaultdict, deque
from typing import Any

from fastapi import HTTPException, Request, status

ALLOWED_AUDIO_TYPES = {
    "audio/webm",
    "audio/ogg",
    "audio/wav",
    "audio/x-wav",
    "audio/mpeg",
    "audio/mp3",
    "audio/mp4",
    "audio/flac",
}
MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_JSON_BODY_BYTES = 256 * 1024    # 256 KB
MAX_QUERY_CHARS = 2000
MAX_TTS_CHARS = 1800


def get_client_ip(request: Request) -> str:
    """Resolve real client IP behind Cloud Run / Load Balancer X-Forwarded-For."""
    xff = request.headers.get("x-forwarded-for", "")
    if xff:
        first = xff.split(",")[0].strip()
        if first:
            return first
    return request.client.host if request.client else "unknown"


def get_allowed_origins() -> list[str]:
    """Parse strict CORS allowed origins from ALLOWED_ORIGINS env var."""
    raw = os.getenv("ALLOWED_ORIGINS", "").strip()
    if raw:
        return [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    return [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8090",
        "http://127.0.0.1:8090",
    ]


def verify_api_key_value(provided: str | None) -> bool:
    """Verify X-API-Key against API_ACCESS_KEY env var when configured."""
    expected = os.getenv("API_ACCESS_KEY", "").strip()
    if not expected:
        return True
    if not provided:
        return False
    return hmac.compare_digest(provided.strip(), expected)


def redact_sensitive_for_logs(text: str) -> str:
    """Redact numeric identifiers/secrets before writing to logs."""
    cleaned = re.sub(r"\b\d{4,16}\b", "[REDACTED_NUM]", text or "")
    return cleaned[:160]


def validate_audio_upload(content_type: str | None, data: bytes) -> None:
    ct = (content_type or "").split(";")[0].strip().lower()
    if ct and ct not in ALLOWED_AUDIO_TYPES and not ct.startswith("audio/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported audio format.",
        )
    if not data or len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Audio payload must be non-empty and under 10 MB.",
        )


class SlidingWindowRateLimiter:
    """Hard per-IP sliding-window DDoS rate limiter (returns HTTP 429)."""

    def __init__(self, max_requests: int = 90, window_seconds: int = 60, max_ips: int = 2048) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_ips = max_ips
        self._hits: OrderedDict[str, deque[float]] = OrderedDict()

    def check(self, client_key: str) -> None:
        now = time.monotonic()
        key = client_key or "unknown"
        bucket = self._hits.get(key)
        if bucket is None:
            bucket = deque()
            self._hits[key] = bucket
        cutoff = now - self.window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please wait a few seconds before retrying.",
                headers={"Retry-After": str(self.window_seconds)},
            )
        bucket.append(now)
        self._hits.move_to_end(key)
        while len(self._hits) > self.max_ips:
            self._hits.popitem(last=False)

    def reset(self) -> None:
        self._hits.clear()


class SoftHourlyIpQuota:
    """Rolling 1-hour per-IP paid AI/TTS quota; returns False to trigger Rs.0 local fallback."""

    def __init__(self, max_per_hour: int = 120, max_ips: int = 1024) -> None:
        self.max_per_hour = max_per_hour
        self.max_ips = max_ips
        self._hits: OrderedDict[str, list[float]] = OrderedDict()

    def allow(self, ip: str) -> bool:
        now = time.time()
        key = ip or "unknown"
        bucket = [t for t in self._hits.get(key, []) if now - t < 3600.0]
        if len(bucket) >= self.max_per_hour:
            self._hits[key] = bucket
            return False
        bucket.append(now)
        self._hits[key] = bucket
        self._hits.move_to_end(key)
        while len(self._hits) > self.max_ips:
            self._hits.popitem(last=False)
        return True

    def reset(self) -> None:
        self._hits.clear()


class SoftDailyGlobalQuota:
    """UTC daily global cap on paid Gemini / Cloud TTS calls to prevent runaway GCP bills."""

    def __init__(self, max_per_day: int = 600) -> None:
        self.max_per_day = max_per_day
        self._day = ""
        self._count = 0

    def allow(self) -> bool:
        today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        if self._day != today:
            self._day = today
            self._count = 0
        if self._count >= self.max_per_day:
            return False
        self._count += 1
        return True

    @property
    def used_today(self) -> int:
        today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        return self._count if self._day == today else 0

    def reset(self) -> None:
        self._day = ""
        self._count = 0


class LiveWebSocketLimiter:
    """Caps simultaneous Gemini Live WebSocket sessions globally and per IP."""

    def __init__(self, max_global: int = 4, max_per_ip: int = 2) -> None:
        self.max_global = max_global
        self.max_per_ip = max_per_ip
        self._total = 0
        self._by_ip: dict[str, int] = defaultdict(int)

    def acquire(self, ip: str) -> bool:
        key = ip or "unknown"
        if self._total >= self.max_global or self._by_ip[key] >= self.max_per_ip:
            return False
        self._total += 1
        self._by_ip[key] += 1
        return True

    def release(self, ip: str) -> None:
        key = ip or "unknown"
        if self._total > 0:
            self._total -= 1
        if self._by_ip.get(key, 0) > 0:
            self._by_ip[key] -= 1
            if self._by_ip[key] == 0:
                self._by_ip.pop(key, None)

    @property
    def active_sessions(self) -> int:
        return self._total


# Singleton guardrails configured via env vars with safe defaults
GENERAL_RATE_LIMITER = SlidingWindowRateLimiter(
    max_requests=int(os.getenv("RATE_LIMIT_GENERAL_PER_MIN", "120")),
    window_seconds=60,
)
AUTH_RATE_LIMITER = SlidingWindowRateLimiter(
    max_requests=int(os.getenv("RATE_LIMIT_AUTH_PER_MIN", "20")),
    window_seconds=60,
)
AI_RATE_LIMITER = SlidingWindowRateLimiter(
    max_requests=int(os.getenv("RATE_LIMIT_AI_PER_MIN", "35")),
    window_seconds=60,
)
VOICE_RATE_LIMITER = SlidingWindowRateLimiter(
    max_requests=int(os.getenv("RATE_LIMIT_VOICE_PER_MIN", "40")),
    window_seconds=60,
)
HOURLY_AI_IP_QUOTA = SoftHourlyIpQuota(
    max_per_hour=int(os.getenv("QUOTA_AI_PER_IP_HOUR", "120")),
)
HOURLY_TTS_IP_QUOTA = SoftHourlyIpQuota(
    max_per_hour=int(os.getenv("QUOTA_TTS_PER_IP_HOUR", "120")),
)
DAILY_GEMINI_QUOTA = SoftDailyGlobalQuota(
    max_per_day=int(os.getenv("QUOTA_GEMINI_DAILY_GLOBAL", "600")),
)
DAILY_TTS_QUOTA = SoftDailyGlobalQuota(
    max_per_day=int(os.getenv("QUOTA_TTS_DAILY_GLOBAL", "600")),
)
LIVE_WS_LIMITER = LiveWebSocketLimiter(
    max_global=int(os.getenv("MAX_CONCURRENT_LIVE_WS", "4")),
    max_per_ip=int(os.getenv("MAX_LIVE_WS_PER_IP", "2")),
)


def guardrail_status() -> dict[str, Any]:
    return {
        "api_key_enforced": bool(os.getenv("API_ACCESS_KEY", "").strip()),
        "rate_limit_general_per_min": GENERAL_RATE_LIMITER.max_requests,
        "rate_limit_ai_per_min": AI_RATE_LIMITER.max_requests,
        "rate_limit_auth_per_min": AUTH_RATE_LIMITER.max_requests,
        "daily_gemini_used": DAILY_GEMINI_QUOTA.used_today,
        "daily_gemini_cap": DAILY_GEMINI_QUOTA.max_per_day,
        "daily_tts_used": DAILY_TTS_QUOTA.used_today,
        "daily_tts_cap": DAILY_TTS_QUOTA.max_per_day,
        "active_live_ws": LIVE_WS_LIMITER.active_sessions,
        "max_live_ws": LIVE_WS_LIMITER.max_global,
    }
