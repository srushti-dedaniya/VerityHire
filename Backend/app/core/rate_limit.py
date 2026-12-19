"""Thread-safe sliding-window rate limiter with optional Redis adapter.

Explicitly distinguishes distributed Redis rate limiting from the single-node
in-memory development fallback so production operators know which mode is active.
"""

from collections import defaultdict, deque
import logging
import threading
import time

from fastapi import HTTPException, Request, status

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class SlidingWindowRateLimiter:
    """Per-key sliding-window rate limiter (single-node in-memory fallback)."""

    backend_type = "memory-single-node"

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, max_requests: int, window_seconds: int, detail: str | None = None) -> None:
        """Raise HTTP 429 if the key exceeds max_requests within window_seconds."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._buckets[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                retry_after = max(1, int(window_seconds - (now - bucket[0])))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=detail or "Too many requests. Please wait and try again.",
                    headers={"Retry-After": str(retry_after)},
                )
            bucket.append(now)

    def reset(self) -> None:
        """Clear all buckets (used by isolated tests)."""
        with self._lock:
            self._buckets.clear()


class OptionalRedisRateLimiter:
    """Uses Redis INCR+EXPIRE when REDIS_URL and redis-py are available; falls back safely."""

    def __init__(self, fallback: SlidingWindowRateLimiter) -> None:
        self._fallback = fallback
        self._client = None
        self._initialized = False

    def _get_client(self):
        if self._initialized:
            return self._client
        self._initialized = True
        settings = get_settings()
        if not settings.redis_url:
            return None
        try:
            import redis  # type: ignore[import-not-found]

            client = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=2, socket_timeout=2)
            client.ping()
            self._client = client
            logger.info("Rate limiter connected to Redis distributed backend.")
        except Exception as exc:
            logger.warning("Redis rate limiter unavailable (%s); falling back to single-node memory.", type(exc).__name__)
            self._client = None
        return self._client

    @property
    def backend_type(self) -> str:
        return "redis" if self._get_client() is not None else "memory-single-node"

    def check(self, key: str, max_requests: int, window_seconds: int, detail: str | None = None) -> None:
        client = self._get_client()
        if client is None:
            self._fallback.check(key, max_requests, window_seconds, detail=detail)
            return
        try:
            rkey = f"vh:rl:{key}:{int(time.time()) // window_seconds}"
            pipe = client.pipeline()
            pipe.incr(rkey)
            pipe.expire(rkey, window_seconds + 5)
            count, _ = pipe.execute()
            if int(count) > max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=detail or "Too many requests. Please wait and try again.",
                    headers={"Retry-After": str(window_seconds)},
                )
        except HTTPException:
            raise
        except Exception as exc:
            logger.warning("Redis rate limit check failed (%s); using local fallback.", type(exc).__name__)
            self._fallback.check(key, max_requests, window_seconds, detail=detail)

    def reset(self) -> None:
        self._fallback.reset()


auth_rate_limiter = SlidingWindowRateLimiter()
distributed_rate_limiter = OptionalRedisRateLimiter(auth_rate_limiter)


def get_client_ip(request: Request) -> str:
    """Extract client IP address safely."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit_auth(scope: str):
    """Create a FastAPI dependency that rate-limits auth endpoints by scope + client IP."""

    def _dependency(request: Request) -> None:
        settings = get_settings()
        if not settings.rate_limit_enabled:
            return
        client_ip = get_client_ip(request)
        distributed_rate_limiter.check(
            key=f"auth:{scope}:{client_ip}",
            max_requests=settings.auth_rate_limit_requests,
            window_seconds=settings.auth_rate_limit_window_seconds,
            detail="Too many authentication attempts. Please wait and try again.",
        )

    return _dependency


def rate_limit_scope(scope: str, max_requests: int | None = None, window_seconds: int | None = None):
    """Reusable rate limiter for uploads, applications, submissions, and expensive AI routes."""

    def _dependency(request: Request) -> None:
        settings = get_settings()
        if not settings.rate_limit_enabled:
            return
        client_ip = get_client_ip(request)
        limit = max_requests if max_requests is not None else settings.upload_rate_limit_requests
        window = window_seconds if window_seconds is not None else settings.upload_rate_limit_window_seconds
        distributed_rate_limiter.check(
            key=f"{scope}:{client_ip}",
            max_requests=limit,
            window_seconds=window,
        )

    return _dependency
