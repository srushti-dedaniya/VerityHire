"""Comprehensive backend tests for Phase A auth, RBAC, sessions, and profiles."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import generate_opaque_token, hash_opaque_token, utc_now
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User
from app.services import auth_service
from datetime import timedelta

STRONG_PASS = "Verity#2026"
NEW_STRONG_PASS = "NewVerity#2027"


def _student_payload(email: str = "student@example.edu") -> dict[str, object]:
    return {
        "full_name": "Aanya Kulkarni",
        "email": email,
        "password": STRONG_PASS,
        "confirm_password": STRONG_PASS,
        "university_name": "Pune Institute of Technology",
        "degree": "B.Tech",
        "department": "Computer Science",
        "graduation_year": 2027,
    }


def _hr_payload(email: str = "hr@northstar.com") -> dict[str, object]:
    return {
        "full_name": "Rohan Mehta",
        "email": email,
        "password": STRONG_PASS,
        "confirm_password": STRONG_PASS,
        "company_name": "Northstar Systems",
        "company_website": "https://northstar.example.com",
        "designation": "Talent Lead",
        "industry": "Software",
    }


def test_student_registration_creates_user_and_profile(client: TestClient) -> None:
    resp = client.post("/api/v1/auth/register/student", json=_student_payload())
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["role"] == "STUDENT"
    assert "hashed_password" not in data["user"]
    assert "verityhire_refresh_token" in resp.cookies

    headers = {"Authorization": f"Bearer {data['access_token']}"}
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["student_profile"]["university_name"] == "Pune Institute of Technology"
    assert me.json()["recruiter_profile"] is None


def test_hr_registration_creates_company_and_profile(client: TestClient) -> None:
    resp = client.post("/api/v1/auth/register/hr", json=_hr_payload())
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["role"] == "HR"
    assert "hashed_password" not in data["user"]

    headers = {"Authorization": f"Bearer {data['access_token']}"}
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["recruiter_profile"]["company_name"] == "Northstar Systems"
    assert me.json()["recruiter_profile"]["company_id"] is not None
    assert me.json()["student_profile"] is None


def test_duplicate_email_rejected(client: TestClient) -> None:
    assert client.post("/api/v1/auth/register/student", json=_student_payload()).status_code == 201
    dup = client.post("/api/v1/auth/register/hr", json=_hr_payload(email="student@example.edu"))
    assert dup.status_code == 409


def test_invalid_email_and_weak_password_rejected(client: TestClient) -> None:
    bad_email = _student_payload(email="not-an-email")
    assert client.post("/api/v1/auth/register/student", json=bad_email).status_code == 422

    weak_pass = _student_payload(email="weak@example.edu")
    weak_pass["password"] = "simple"
    weak_pass["confirm_password"] = "simple"
    assert client.post("/api/v1/auth/register/student", json=weak_pass).status_code == 422


def test_login_success_and_generic_failure(client: TestClient) -> None:
    client.post("/api/v1/auth/register/student", json=_student_payload())

    bad_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "student@example.edu", "password": "WrongPassword#1"},
    )
    bad_email = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.edu", "password": "WrongPassword#1"},
    )
    assert bad_pw.status_code == 401
    assert bad_email.status_code == 401
    assert bad_pw.json()["detail"] == bad_email.json()["detail"]

    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "STUDENT@example.edu", "password": STRONG_PASS, "remember_me": True},
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["email"] == "student@example.edu"


def test_refresh_rotation_reuse_detection_and_logout(client: TestClient) -> None:
    reg = client.post("/api/v1/auth/register/student", json=_student_payload())
    old_cookie = reg.cookies.get("verityhire_refresh_token")
    assert old_cookie

    # First rotation succeeds and returns a brand-new token
    refreshed = client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 200
    new_cookie = refreshed.cookies.get("verityhire_refresh_token")
    assert new_cookie and new_cookie != old_cookie

    # Replaying the revoked old cookie triggers family revocation (401)
    reused = client.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"verityhire_refresh_token={old_cookie}"},
    )
    assert reused.status_code == 401

    # Even the previously valid new cookie is now revoked because its family was compromised
    after_compromise = client.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"verityhire_refresh_token={new_cookie}"},
    )
    assert after_compromise.status_code == 401

    # Fresh login -> logout revokes session
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "student@example.edu", "password": STRONG_PASS},
    )
    fresh_cookie = login_resp.cookies.get("verityhire_refresh_token")
    logout_resp = client.post(
        "/api/v1/auth/logout",
        headers={"Cookie": f"verityhire_refresh_token={fresh_cookie}"},
    )
    assert logout_resp.status_code == 200
    assert (
        client.post(
            "/api/v1/auth/refresh",
            headers={"Cookie": f"verityhire_refresh_token={fresh_cookie}"},
        ).status_code
        == 401
    )


def test_rbac_enforcement_and_unauthorized_access(client: TestClient) -> None:
    assert client.get("/api/v1/users/me").status_code == 401
    assert client.get("/api/v1/student/profile").status_code == 401
    assert client.get("/api/v1/recruiter/profile").status_code == 401

    student_token = client.post("/api/v1/auth/register/student", json=_student_payload()).json()[
        "access_token"
    ]
    hr_token = client.post("/api/v1/auth/register/hr", json=_hr_payload()).json()["access_token"]

    student_headers = {"Authorization": f"Bearer {student_token}"}
    hr_headers = {"Authorization": f"Bearer {hr_token}"}

    # Student can access student routes, forbidden from HR routes
    assert client.get("/api/v1/student/profile", headers=student_headers).status_code == 200
    assert client.get("/api/v1/recruiter/profile", headers=student_headers).status_code == 403

    # HR can access recruiter routes, forbidden from student routes
    assert client.get("/api/v1/recruiter/profile", headers=hr_headers).status_code == 200
    assert client.get("/api/v1/student/profile", headers=hr_headers).status_code == 403


def test_profile_and_user_updates(client: TestClient) -> None:
    student_token = client.post("/api/v1/auth/register/student", json=_student_payload()).json()[
        "access_token"
    ]
    sh = {"Authorization": f"Bearer {student_token}"}
    u_upd = client.put("/api/v1/users/me", json={"full_name": "Aanya K."}, headers=sh)
    assert u_upd.status_code == 200
    assert u_upd.json()["full_name"] == "Aanya K."

    sp_upd = client.put(
        "/api/v1/student/profile",
        json={"location": "Pune, India", "github_url": "https://github.com/aanya"},
        headers=sh,
    )
    assert sp_upd.status_code == 200
    assert sp_upd.json()["location"] == "Pune, India"

    hr_token = client.post("/api/v1/auth/register/hr", json=_hr_payload()).json()["access_token"]
    hh = {"Authorization": f"Bearer {hr_token}"}
    rp_upd = client.put(
        "/api/v1/recruiter/profile",
        json={"company_size": "200-500", "designation": "VP People"},
        headers=hh,
    )
    assert rp_upd.status_code == 200
    assert rp_upd.json()["designation"] == "VP People"


def test_password_reset_flow_and_token_invalidation(
    client: TestClient,
    db_session: Session,
) -> None:
    client.post("/api/v1/auth/register/student", json=_student_payload())

    # Unknown email returns exact same generic response (no enumeration)
    r_unknown = client.post("/api/v1/auth/forgot-password", json={"email": "ghost@example.com"})
    r_known = client.post("/api/v1/auth/forgot-password", json={"email": "student@example.edu"})
    assert r_unknown.status_code == 200
    assert r_known.status_code == 200
    assert r_unknown.json()["message"] == r_known.json()["message"] == auth_service.GENERIC_RESET_MESSAGE

    # Insert deterministic hashed token to verify validation & single-use invalidation
    user = db_session.execute(select(User).where(User.email == "student@example.edu")).scalar_one()
    raw_token = generate_opaque_token(32)
    db_session.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hash_opaque_token(raw_token),
            expires_at=utc_now() + timedelta(minutes=15),
        )
    )
    db_session.commit()

    reset_ok = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": NEW_STRONG_PASS,
            "confirm_password": NEW_STRONG_PASS,
        },
    )
    assert reset_ok.status_code == 200

    # Reusing the same reset token fails
    reuse_fail = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": raw_token,
            "new_password": NEW_STRONG_PASS,
            "confirm_password": NEW_STRONG_PASS,
        },
    )
    assert reuse_fail.status_code == 400

    # Old password no longer works; new password succeeds
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "student@example.edu", "password": STRONG_PASS},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "student@example.edu", "password": NEW_STRONG_PASS},
        ).status_code
        == 200
    )
