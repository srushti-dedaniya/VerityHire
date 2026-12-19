"""Optional Redis cache adapter strictly for non-sensitive public data.

Never cache private candidate records, tokens, or authorization-sensitive
responses without explicit per-user isolation.
"""

import json
import logging
import threading
import time
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class PublicCacheAdapter:
    """TTL cache supporting Redis when configured, with honest single-node fallback."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._memory: dict[str, tuple[float, str]] = {}
        self._redis = None
        self._init_attempted = False

    def _get_redis(self):
        if self._init_attempted:
            return self._redis
        self._init_attempted = True
        settings = get_settings()
        if not settings.redis_url:
            return None
        try:
            import redis  # type: ignore[import-not-found]

            client = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=2, socket_timeout=2)
            client.ping()
            self._redis = client
        except Exception as exc:
            logger.warning("Redis cache unavailable (%s); using single-node memory cache.", type(exc).__name__)
            self._redis = None
        return self._redis

    @property
    def backend_type(self) -> str:
        return "redis" if self._get_redis() is not None else "memory-single-node"

    def check_health(self) -> dict[str, object]:
        settings = get_settings()
        if not settings.redis_url:
            return {"configured": False, "connected": False, "backend": "memory-single-node"}
        client = self._get_redis()
        if client is None:
            return {"configured": True, "connected": False, "backend": "memory-single-node"}
        try:
            client.ping()
            return {"configured": True, "connected": True, "backend": "redis"}
        except Exception as exc:
            return {"configured": True, "connected": False, "backend": "memory-single-node", "error": type(exc).__name__}

    def get_json(self, key: str) -> Any | None:
        client = self._get_redis()
        if client is not None:
            try:
                raw = client.get(f"vh:cache:{key}")
                return json.loads(raw) if raw else None
            except Exception:
                return None
        with self._lock:
            entry = self._memory.get(key)
            if not entry:
                return None
            expires_at, raw = entry
            if time.monotonic() >= expires_at:
                self._memory.pop(key, None)
                return None
            return json.loads(raw)

    def set_json(self, key: str, value: Any, ttl_seconds: int = 60) -> None:
        serialized = json.dumps(value, default=str)
        client = self._get_redis()
        if client is not None:
            try:
                client.setex(f"vh:cache:{key}", ttl_seconds, serialized)
                return
            except Exception:
                pass
        with self._lock:
            self._memory[key] = (time.monotonic() + ttl_seconds, serialized)


public_cache = PublicCacheAdapter()
