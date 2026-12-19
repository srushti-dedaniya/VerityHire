"""Tests for scheduling interviews & email invites for non-registered external students."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

PW = "VerityInvite#2026"


def _reg(client: TestClient, role: str, email: str) -> tuple[str, dict[str, str]]:
    if role == "HR":
        res = client.post(
            "/api/v1/auth/register/hr",
            json={
                "full_name": "HR Inviter",
                "email": email,
                "password": PW,
                "confirm_password": PW,
                "company_name": "Northstar Tech",
                "designation": "Recruiter",
                "industry": "Software",
            },
        )
    else:
        res = client.post(
            "/api/v1/auth/register/student",
            json={
                "full_name": "Late Joiner",
                "email": email,
                "password": PW,
                "confirm_password": PW,
                "university_name": "Example Univ",
                "degree": "B.Tech",
                "department": "CS",
                "graduation_year": 2027,
            },
        )
    assert res.status_code == 201, res.text
    d = res.json()
    return d["user"]["id"], {"Authorization": f"Bearer {d['access_token']}"}


def test_external_student_interview_invite_and_later_signup_access(client: TestClient) -> None:
    _hid, hh = _reg(client, "HR", "hr.invite@example.com")
    ext_email = "external.student@example.edu"

    # HR schedules Technical Interview for a student who does NOT have an account yet
    res = client.post(
        "/api/v1/interviews/",
        headers=hh,
        json={
            "candidate_email": ext_email,
            "candidate_name": "Srushti Dedaniya",
            "interview_type": "Technical Interview",
            "scheduled_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
            "duration_minutes": 60,
            "instructions": "Prepare Python and SQL fundamentals.",
        },
    )
    assert res.status_code == 201, res.text
    iv = res.json()
    assert iv["is_external_invite"] is True
    assert iv["candidate_email"] == ext_email
    assert iv["candidate_name"] == "Srushti Dedaniya"
    assert iv["email_notification"]["status"] in ("sent", "logged_dev_no_smtp")
    assert iv["email_notification"]["mailto_url"].startswith("mailto:")

    # When that student later signs up using the same email, zero duplicate error AND they see the interview!
    _sid, sh = _reg(client, "STUDENT", ext_email)
    stu_ivs = client.get("/api/v1/interviews/", headers=sh)
    assert stu_ivs.status_code == 200
    assert len(stu_ivs.json()) == 1
    assert stu_ivs.json()[0]["id"] == iv["id"]

    # Another unrelated student cannot access it
    _o_id, oh = _reg(client, "STUDENT", "other.student@example.edu")
    assert client.get(f"/api/v1/interviews/{iv['id']}", headers=oh).status_code == 403
