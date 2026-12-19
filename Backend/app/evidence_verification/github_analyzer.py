"""Official GitHub REST API analyzer (metadata, README, dependency inspection only).

SECURITY:
- NEVER downloads or executes arbitrary repository code.
- Uses least-privilege OAuth scopes (read:user for profile; public repos accessible read-only).
- Never exposes GitHub tokens to frontend responses or logs.
"""

import base64
import re
from typing import Any
from urllib.parse import urlparse

import httpx

from app.ai_engine.skill_taxonomy import extract_skills_from_text, flatten_skills
from app.core.config import get_settings

_DEPENDENCY_FILES = {
    "package.json",
    "requirements.txt",
    "pyproject.toml",
    "pom.xml",
    "build.gradle",
    "go.mod",
    "cargo.toml",
    "dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
}


def parse_github_repo_url(url: str) -> tuple[str, str]:
    """Validate and extract (owner, repo) strictly from a github.com HTTPS URL."""
    parsed = urlparse(url.strip())
    if parsed.scheme != "https" or parsed.netloc.lower() not in ("github.com", "www.github.com"):
        raise ValueError("Repository URL must be a valid https://github.com/<owner>/<repo> link.")
    parts = [p for p in parsed.path.strip("/").split("/") if p]
    if len(parts) < 2:
        raise ValueError("Repository URL must include both owner and repository name.")
    owner = parts[0]
    repo = re.sub(r"\.git$", "", parts[1], flags=re.I)
    if not re.match(r"^[A-Za-z0-9_.\-]+$", owner) or not re.match(r"^[A-Za-z0-9_.\-]+$", repo):
        raise ValueError("Invalid GitHub owner or repository name.")
    return owner, repo


def _github_headers(token: str | None = None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "VerityHire-Evidence-Engine/1.0",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def fetch_repository_evidence(
    owner: str,
    repo: str,
    *,
    access_token: str | None = None,
) -> dict[str, Any]:
    """Fetch repository metadata, README excerpt, and top-level structure via GitHub REST API."""
    settings = get_settings()
    base = settings.github_api_base_url.rstrip("/")
    token = access_token or settings.github_token or None
    headers = _github_headers(token)
    timeout = httpx.Timeout(settings.url_verify_timeout_seconds)

    with httpx.Client(timeout=timeout, headers=headers) as client:
        meta_resp = client.get(f"{base}/repos/{owner}/{repo}")
        if meta_resp.status_code == 404:
            raise LookupError("GitHub repository not found or inaccessible.")
        if meta_resp.status_code == 403:
            raise PermissionError("GitHub API rate limit reached or repository access denied.")
        meta_resp.raise_for_status()
        meta = meta_resp.json()

        # Fetch README (optional — repository may not have one)
        readme_text = ""
        readme_resp = client.get(f"{base}/repos/{owner}/{repo}/readme")
        if readme_resp.status_code == 200:
            rm_json = readme_resp.json()
            encoded = rm_json.get("content", "")
            if encoded and rm_json.get("encoding") == "base64":
                readme_text = base64.b64decode(encoded).decode("utf-8", errors="ignore")[:12000]

        # Inspect top-level directory listing (never executes code!)
        has_tests = False
        has_ci = False
        dep_contents: list[str] = []
        top_entries: list[str] = []
        contents_resp = client.get(f"{base}/repos/{owner}/{repo}/contents")
        if contents_resp.status_code == 200 and isinstance(contents_resp.json(), list):
            for entry in contents_resp.json()[:60]:
                name = str(entry.get("name", ""))
                top_entries.append(name)
                low = name.lower()
                if "test" in low or low == "__tests__":
                    has_tests = True
                if low in (".github", ".gitlab-ci.yml", "jenkinsfile"):
                    has_ci = True
                if entry.get("type") == "file" and low in _DEPENDENCY_FILES and int(entry.get("size", 0)) < 65000:
                    file_resp = client.get(f"{base}/repos/{owner}/{repo}/contents/{name}")
                    if file_resp.status_code == 200:
                        fjson = file_resp.json()
                        enc = fjson.get("content", "")
                        if enc and fjson.get("encoding") == "base64":
                            dep_contents.append(
                                f"--- {name} ---\n" + base64.b64decode(enc).decode("utf-8", errors="ignore")[:8000]
                            )

        # Fetch languages breakdown
        lang_resp = client.get(f"{base}/repos/{owner}/{repo}/languages")
        languages = list(lang_resp.json().keys()) if lang_resp.status_code == 200 and isinstance(lang_resp.json(), dict) else []

    # Extract technologies from description, languages, topics, README, and dependency manifests
    corpus = "\n".join([
        str(meta.get("description") or ""),
        " ".join(languages),
        " ".join(meta.get("topics") or []),
        readme_text,
        "\n".join(dep_contents),
    ])
    detected_tech = flatten_skills(extract_skills_from_text(corpus))
    readme_summary = (
        re.sub(r"\s+", " ", re.sub(r"[#*`>\[\]]+", " ", readme_text)).strip()[:500]
        if readme_text
        else None
    )

    return {
        "repository_id": str(meta.get("id") or ""),
        "repository_name": meta.get("full_name") or f"{owner}/{repo}",
        "repository_url": meta.get("html_url") or f"https://github.com/{owner}/{repo}",
        "description": meta.get("description"),
        "primary_language": meta.get("language"),
        "is_private": bool(meta.get("private", False)),
        "stars_count": int(meta.get("stargazers_count") or 0),
        "forks_count": int(meta.get("forks_count") or 0),
        "default_branch": meta.get("default_branch"),
        "topics": list(meta.get("topics") or []),
        "readme_summary": readme_summary,
        "detected_technologies": detected_tech,
        "analysis_metadata": {
            "languages": languages,
            "top_level_entries": top_entries[:25],
            "has_tests_folder": has_tests,
            "has_ci_config": has_ci,
            "has_readme": bool(readme_text),
            "dependency_files_checked": len(dep_contents),
            "pushed_at": meta.get("pushed_at"),
            "disclaimer": (
                "Repository metadata and dependencies were inspected read-only. "
                "This does NOT execute code or prove authorship/coding proficiency."
            ),
        },
        "verification_status": "evidence_found" if detected_tech else "repository_reachable_no_tech_match",
    }
