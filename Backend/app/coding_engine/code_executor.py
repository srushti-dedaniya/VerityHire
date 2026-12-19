"""Isolated sandboxed code execution adapter (Judge0 REST API).

SECURITY:
- NEVER executes untrusted candidate code directly inside FastAPI or on the host OS.
- Requires an external isolated execution provider (JUDGE0_API_URL).
- When unconfigured, explicitly reports 'execution_provider_unconfigured' (no fake results).
"""

from typing import Any

import httpx

from app.core.config import get_settings

# Standard Judge0 CE language IDs
JUDGE0_LANGUAGE_IDS: dict[str, int] = {
    "python": 71,      # Python 3.8+
    "javascript": 63,  # Node.js
    "java": 62,        # OpenJDK
    "cpp": 54,         # GCC C++17
}


class ExecutionProviderUnavailable(RuntimeError):
    """Raised when no isolated execution provider (e.g. Judge0) is configured."""


def is_execution_provider_configured() -> bool:
    return bool(get_settings().judge0_api_url.strip())


def execute_code_sandboxed(
    *,
    language: str,
    source_code: str,
    stdin: str = "",
) -> dict[str, Any]:
    """Send candidate code to the configured isolated Judge0 execution API."""
    settings = get_settings()
    base_url = settings.judge0_api_url.strip().rstrip("/")
    if not base_url:
        raise ExecutionProviderUnavailable(
            "No isolated code execution provider is configured. Set JUDGE0_API_URL in Backend/.env "
            "to enable live execution. Untrusted code is never executed directly on the host."
        )

    lang_key = language.strip().lower()
    lang_id = JUDGE0_LANGUAGE_IDS.get(lang_key)
    if lang_id is None:
        raise ValueError(f"Unsupported programming language: {language}")

    headers: dict[str, str] = {"Content-Type": "application/json"}
    if settings.judge0_api_key.strip():
        headers["X-RapidAPI-Key"] = settings.judge0_api_key.strip()

    payload = {
        "language_id": lang_id,
        "source_code": source_code,
        "stdin": stdin,
        "cpu_time_limit": settings.code_exec_cpu_limit_sec,
        "memory_limit": settings.code_exec_memory_limit_kb,
        "enable_network": False,
    }

    with httpx.Client(timeout=httpx.Timeout(settings.judge0_timeout_seconds)) as client:
        resp = client.post(
            f"{base_url}/submissions?base64_encoded=false&wait=true",
            json=payload,
            headers=headers,
        )
        resp.raise_for_status()
        data = resp.json()

    status_obj = data.get("status") or {}
    return {
        "status": str(status_obj.get("description") or "Unknown"),
        "status_id": status_obj.get("id"),
        "stdout": (data.get("stdout") or "")[:8000],
        "stderr": (data.get("stderr") or "")[:4000],
        "compile_output": (data.get("compile_output") or "")[:4000],
        "execution_time_ms": float(data["time"]) * 1000.0 if data.get("time") else None,
        "memory_usage_kb": float(data["memory"]) if data.get("memory") else None,
    }
