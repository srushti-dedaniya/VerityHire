"""GitHub OAuth integration (least-privilege + encrypted tokens) & repo evidence APIs."""

from datetime import datetime, timedelta, timezone
import secrets
from typing import Any
from urllib.parse import urlencode
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse
import httpx
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import require_student
from app.core.encryption import decrypt_secret, encrypt_secret
from app.core.security import hash_opaque_token, utc_now
from app.database.connections.postgres import get_db_session
from app.evidence_verification.github_analyzer import fetch_repository_evidence, parse_github_repo_url
from app.models.github_evidence import GitHubConnection, OAuthState, VerifiedRepository
from app.models.user import User

router = APIRouter(prefix="/github", tags=["GitHub"])


class AnalyzeRepoRequest(BaseModel):
    repository_url: str = Field(min_length=12, max_length=500)
    shared_with_hr: bool = False


class ShareToggleRequest(BaseModel):
    shared_with_hr: bool


def _serialize_repo(repo: VerifiedRepository) -> dict[str, Any]:
    return {
        "id": str(repo.id),
        "repository_id": repo.repository_id,
        "repository_name": repo.repository_name,
        "repository_url": repo.repository_url,
        "description": repo.description,
        "primary_language": repo.primary_language,
        "is_private": repo.is_private,
        "stars_count": repo.stars_count,
        "forks_count": repo.forks_count,
        "default_branch": repo.default_branch,
        "topics": repo.topics,
        "readme_summary": repo.readme_summary,
        "detected_technologies": repo.detected_technologies,
        "analysis_metadata": repo.analysis_metadata,
        "verification_status": repo.verification_status,
        "shared_with_hr": repo.shared_with_hr,
        "last_checked_at": repo.last_checked_at.isoformat(),
    }


@router.get("/connect", summary="Initiate least-privilege GitHub OAuth flow with CSRF state")
def connect_github(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    settings = get_settings()
    if not settings.github_client_id or not settings.github_client_secret:
        return {
            "configured": False,
            "authorization_url": None,
            "message": (
                "GitHub OAuth credentials (GITHUB_CLIENT_ID / GITHUB_CLIENT_SECRET) are not set "
                "in Backend/.env. You can still analyze public GitHub repository URLs manually."
            ),
        }

    raw_state = secrets.token_urlsafe(32)
    db.add(
        OAuthState(
            user_id=current_user.id,
            provider="github",
            state_hash=hash_opaque_token(raw_state),
            expires_at=utc_now() + timedelta(minutes=10),
        )
    )
    db.commit()

    params = urlencode({
        "client_id": settings.github_client_id,
        "redirect_uri": settings.github_redirect_uri,
        "scope": "read:user",
        "state": raw_state,
    })
    return {
        "configured": True,
        "authorization_url": f"https://github.com/login/oauth/authorize?{params}",
    }


@router.get("/callback", summary="Validate CSRF state and complete GitHub OAuth token exchange")
def github_callback(
    code: str = Query(..., min_length=4),
    state: str = Query(..., min_length=16),
    db: Session = Depends(get_db_session),
) -> RedirectResponse:
    settings = get_settings()
    state_hash = hash_opaque_token(state)
    record = db.execute(
        select(OAuthState).where(OAuthState.state_hash == state_hash, OAuthState.provider == "github")
    ).scalar_one_or_none()
    now = utc_now()
    if record is None or record.used_at is not None or record.expires_at <= now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OAuth state.")
    record.used_at = now
    db.add(record)

    with httpx.Client(timeout=10.0, headers={"Accept": "application/json"}) as client:
        tok_resp = client.post(
            "https://github.com/login/oauth/access_token",
            data={
                "client_id": settings.github_client_id,
                "client_secret": settings.github_client_secret,
                "code": code,
                "redirect_uri": settings.github_redirect_uri,
            },
        )
        tok_resp.raise_for_status()
        tok_data = tok_resp.json()
        access_token = tok_data.get("access_token")
        if not access_token:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="GitHub OAuth token exchange failed.")

        user_resp = client.get(
            f"{settings.github_api_base_url.rstrip('/')}/user",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
            },
        )
        user_resp.raise_for_status()
        gh_user = user_resp.json()

    existing = db.execute(
        select(GitHubConnection).where(GitHubConnection.user_id == record.user_id)
    ).scalar_one_or_none()
    encrypted = encrypt_secret(access_token)
    if existing:
        existing.github_user_id = str(gh_user["id"])
        existing.github_username = str(gh_user["login"])
        existing.avatar_url = gh_user.get("avatar_url")
        existing.profile_url = gh_user.get("html_url")
        existing.encrypted_access_token = encrypted
        existing.scopes = str(tok_data.get("scope") or "read:user")
        existing.last_synced_at = now
    else:
        db.add(
            GitHubConnection(
                user_id=record.user_id,
                github_user_id=str(gh_user["id"]),
                github_username=str(gh_user["login"]),
                avatar_url=gh_user.get("avatar_url"),
                profile_url=gh_user.get("html_url"),
                encrypted_access_token=encrypted,
                scopes=str(tok_data.get("scope") or "read:user"),
                last_synced_at=now,
            )
        )
    db.commit()
    return RedirectResponse(url=f"{settings.frontend_url.rstrip('/')}/student/github?connected=1")


@router.get("/account", summary="Return connected GitHub profile metadata (never returns token)")
def get_github_account(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    conn = db.execute(
        select(GitHubConnection).where(GitHubConnection.user_id == current_user.id)
    ).scalar_one_or_none()
    settings = get_settings()
    if conn is None:
        return {
            "connected": False,
            "oauth_configured": bool(settings.github_client_id and settings.github_client_secret),
            "account": None,
        }
    return {
        "connected": True,
        "oauth_configured": bool(settings.github_client_id and settings.github_client_secret),
        "account": {
            "github_username": conn.github_username,
            "avatar_url": conn.avatar_url,
            "profile_url": conn.profile_url,
            "scopes": conn.scopes,
            "connected_at": conn.connected_at.isoformat(),
            "last_synced_at": conn.last_synced_at.isoformat() if conn.last_synced_at else None,
        },
    }


@router.get("/repositories", summary="List analyzed repositories owned by the student")
def list_repositories(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> list[dict[str, Any]]:
    rows = db.execute(
        select(VerifiedRepository)
        .where(VerifiedRepository.user_id == current_user.id)
        .order_by(desc(VerifiedRepository.last_checked_at))
    ).scalars().all()
    return [_serialize_repo(r) for r in rows]


@router.post("/repositories/analyze", status_code=status.HTTP_201_CREATED, summary="Analyze a public or authorized GitHub repository")
def analyze_repository(
    payload: AnalyzeRepoRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    try:
        owner, repo_name = parse_github_repo_url(payload.repository_url)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    conn = db.execute(
        select(GitHubConnection).where(GitHubConnection.user_id == current_user.id)
    ).scalar_one_or_none()
    user_token = decrypt_secret(conn.encrypted_access_token) if conn else None

    try:
        evidence = fetch_repository_evidence(owner, repo_name, access_token=user_token)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc))
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"GitHub API request failed: {type(exc).__name__}",
        )

    existing = db.execute(
        select(VerifiedRepository).where(
            VerifiedRepository.user_id == current_user.id,
            VerifiedRepository.repository_url == evidence["repository_url"],
        )
    ).scalar_one_or_none()

    now = datetime.now(timezone.utc)
    if existing:
        for k, v in evidence.items():
            setattr(existing, k, v)
        existing.shared_with_hr = payload.shared_with_hr
        existing.last_checked_at = now
        record = existing
    else:
        record = VerifiedRepository(
            user_id=current_user.id,
            shared_with_hr=payload.shared_with_hr,
            last_checked_at=now,
            **evidence,
        )
        db.add(record)

    db.commit()
    db.refresh(record)
    return _serialize_repo(record)


@router.get("/repositories/{repository_id}/evidence", summary="Get analyzed evidence for a single repository")
def get_repository_evidence(
    repository_id: UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    repo = db.get(VerifiedRepository, repository_id)
    if repo is None or repo.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository evidence not found.")
    return _serialize_repo(repo)


@router.patch("/repositories/{repository_id}/share", summary="Toggle HR sharing consent for a repository")
def toggle_repo_share(
    repository_id: UUID,
    payload: ShareToggleRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    repo = db.get(VerifiedRepository, repository_id)
    if repo is None or repo.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository evidence not found.")
    repo.shared_with_hr = payload.shared_with_hr
    db.add(repo)
    db.commit()
    db.refresh(repo)
    return _serialize_repo(repo)


@router.delete("/disconnect", summary="Disconnect GitHub account and remove encrypted credentials")
def disconnect_github(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db_session),
) -> dict[str, str]:
    conn = db.execute(
        select(GitHubConnection).where(GitHubConnection.user_id == current_user.id)
    ).scalar_one_or_none()
    if conn is not None:
        db.delete(conn)
        db.commit()
    return {"message": "GitHub account disconnected and stored token removed."}
