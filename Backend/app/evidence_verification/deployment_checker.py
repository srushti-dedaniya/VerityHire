"""SSRF-safe external project/portfolio/demo URL verification service.

Security guarantees:
- Allows only http/https (prefers https; rejects file://, ftp://, javascript:, data:, etc.).
- Resolves DNS and blocks loopback, private RFC1918, link-local, multicast, reserved,
  unspecified, and cloud metadata IPs (e.g. 169.254.169.254).
- Revalidates every redirect target before following (max 3 redirects).
- Enforces strict timeout and maximum response byte cap; never executes content.
"""

import html
import ipaddress
import re
import socket
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

from app.ai_engine.skill_taxonomy import extract_skills_from_text, flatten_skills
from app.core.config import get_settings

_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
_META_DESC_RE = re.compile(
    r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']',
    re.I,
)
_BLOCKED_HOSTNAMES = {"localhost", "metadata.google.internal", "metadata"}


def validate_safe_external_url(raw_url: str) -> str:
    """Validate URL format and reject any SSRF-risk host or resolved IP address."""
    url = raw_url.strip()
    parsed = urlparse(url)
    if parsed.scheme.lower() not in ("https", "http"):
        raise ValueError("Only http:// and https:// project URLs are permitted.")
    if not parsed.hostname:
        raise ValueError("Project URL must include a valid hostname.")

    host = parsed.hostname.lower().strip(".")
    if host in _BLOCKED_HOSTNAMES or host.endswith(".local") or host.endswith(".internal"):
        raise ValueError("Access to local or internal hostnames is blocked for security.")

    # Reject literal IP addresses pointing to private/metadata ranges immediately
    try:
        ip_obj = ipaddress.ip_address(host)
        if _is_disallowed_ip(ip_obj):
            raise ValueError("Access to private, loopback, or metadata IP addresses is blocked.")
        return url
    except ValueError as exc:
        if "blocked" in str(exc).lower():
            raise

    # Resolve DNS and check every returned address
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve hostname: {host}") from exc

    for info in infos:
        ip_str = info[4][0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
        except ValueError:
            continue
        if _is_disallowed_ip(ip_obj):
            raise ValueError("Project URL resolves to a blocked private or internal network address.")

    return url


def _is_disallowed_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return bool(
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
        or str(ip_obj) == "169.254.169.254"
    )


def verify_project_url(raw_url: str) -> dict[str, Any]:
    """Safely fetch minimal HTML metadata from a project URL with SSRF & redirect checks."""
    settings = get_settings()
    current_url = validate_safe_external_url(raw_url)
    timeout = httpx.Timeout(settings.url_verify_timeout_seconds)
    max_bytes = settings.url_verify_max_bytes

    try:
        with httpx.Client(
            timeout=timeout,
            follow_redirects=False,
            headers={"User-Agent": "VerityHire-URL-Verifier/1.0"},
        ) as client:
            for _ in range(4):
                resp = client.get(current_url)
                if resp.status_code in (301, 302, 303, 307, 308):
                    location = resp.headers.get("location")
                    if not location:
                        break
                    next_url = urljoin(current_url, location)
                    current_url = validate_safe_external_url(next_url)
                    continue

                raw_body = resp.content[:max_bytes]
                content_type = (resp.headers.get("content-type") or "").lower()
                text_body = raw_body.decode("utf-8", errors="ignore") if "text" in content_type or "json" in content_type else ""

                title_match = _TITLE_RE.search(text_body)
                desc_match = _META_DESC_RE.search(text_body)
                page_title = html.unescape(re.sub(r"\s+", " ", title_match.group(1)).strip())[:180] if title_match else None
                page_desc = html.unescape(re.sub(r"\s+", " ", desc_match.group(1)).strip())[:320] if desc_match else None

                visible_text = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", text_body, flags=re.I | re.S)
                visible_text = re.sub(r"\s+", " ", visible_text).strip()[:10000]
                detected_tech = flatten_skills(extract_skills_from_text(" ".join([page_title or "", page_desc or "", visible_text])))

                if 200 <= resp.status_code < 400:
                    if detected_tech:
                        ver_status = "technology_evidence_found"
                    elif page_title or page_desc:
                        ver_status = "project_information_found"
                    else:
                        ver_status = "url_reachable_functionality_untested"
                else:
                    ver_status = "verification_unavailable"

                return {
                    "final_url": current_url,
                    "http_status": resp.status_code,
                    "reachable": 200 <= resp.status_code < 400,
                    "page_title": page_title,
                    "page_description": page_desc,
                    "detected_technologies": detected_tech,
                    "verification_status": ver_status,
                    "note": (
                        "HTTP reachability and metadata were checked safely. "
                        "End-to-end deployment functionality is not automatically tested."
                    ),
                }

        return {
            "final_url": current_url,
            "http_status": None,
            "reachable": False,
            "page_title": None,
            "page_description": None,
            "detected_technologies": [],
            "verification_status": "verification_unavailable",
            "note": "Too many redirects encountered.",
        }
    except ValueError:
        raise
    except httpx.HTTPError as exc:
        return {
            "final_url": current_url,
            "http_status": None,
            "reachable": False,
            "page_title": None,
            "page_description": None,
            "detected_technologies": [],
            "verification_status": "verification_unavailable",
            "note": f"Could not reach URL safely: {type(exc).__name__}",
        }
