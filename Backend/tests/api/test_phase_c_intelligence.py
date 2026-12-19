"""Comprehensive Phase C backend tests (zero real user data, SSRF, encryption, RBAC)."""

from unittest.mock import patch

from fastapi.testclient import TestClient
import pymupdf
import pytest

from app.core.encryption import decrypt_secret, encrypt_secret
from app.evidence_verification.deployment_checker import validate_safe_external_url
from app.evidence_verification.github_analyzer import parse_github_repo_url

PW = "VerityPhaseC#2026"

SAMPLE_JD = """
Full-Stack Developer
Required Qualifications
- Strong proficiency in Python, FastAPI, PostgreSQL, and React
- Experience with Next.js and REST APIs

Preferred Qualifications
- Familiarity with Docker and AWS
"""


def _pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 60), text, fontsize=10)
    data = doc.tobytes()
    doc.close()
    return data


def _register(client: TestClient, role: str, email: str) -> dict[str, str]:
    if role == "STUDENT":
        res = client.post(
            "/api/v1/auth/register/student",
            json={
                "full_name": "Synthetic Learner",
                "email": email,
                "password": PW,
                "confirm_password": PW,
                "university_name": "Example Univ",
                "degree": "B.Tech",
                "department": "CS",
                "graduation_year": 2027,
            },
        )
    else:
        res = client.post(
            "/api/v1/auth/register/hr",
            json={
                "full_name": "Synthetic HR",
                "email": email,
                "password": PW,
                "confirm_password": PW,
                "company_name": "Example Corp",
                "designation": "Recruiter",
                "industry": "Software",
            },
        )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_token_encryption_roundtrip_and_github_url_validation() -> None:
    secret = "gho_synthetic_test_token_123456"
    ct = encrypt_secret(secret)
    assert ct != secret
    assert decrypt_secret(ct) == secret

    assert parse_github_repo_url("https://github.com/octocat/hello-world") == ("octocat", "hello-world")
    with pytest.raises(ValueError):
        parse_github_repo_url("http://github.com/octocat/hello-world")
    with pytest.raises(ValueError):
        parse_github_repo_url("https://evil.example.com/octocat/hello-world")


def test_ssrf_protection_blocks_private_loopback_and_metadata_urls() -> None:
    for bad_url in (
        "http://localhost:8000/api/v1/health",
        "http://127.0.0.1:5432/",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/admin",
        "file:///etc/passwd",
        "javascript:alert(1)",
    ):
        with pytest.raises(ValueError):
            validate_safe_external_url(bad_url)


def test_skill_gap_related_skills_and_roadmap_progress_preservation(client: TestClient) -> None:
    sh = _register(client, "STUDENT", "gap.learner@example.edu")

    resume_text = """Synthetic Learner
gap.learner@example.edu
Skills
Python, FastAPI, React, SQL
Projects
Study Tracker
- Developed REST APIs with FastAPI and built interfaces with React.
Education
B.Tech Computer Science, 2027
"""
    up = client.post(
        "/api/v1/resumes/upload",
        headers=sh,
        files={"file": ("learner.pdf", _pdf_bytes(resume_text), "application/pdf")},
    )
    assert up.status_code == 201
    resume_id = up.json()["id"]

    gap_resp = client.post(
        "/api/v1/skills/analyze-gaps",
        headers=sh,
        json={"target_role": "Full-Stack Developer", "job_description_text": SAMPLE_JD},
    )
    assert gap_resp.status_code == 201
    gap = gap_resp.json()
    by_skill = {s["skill_name"]: s for s in gap["required_skills"]}
    # React is supported; Next.js should be Partially Matched (related to React, NOT equivalent!)
    assert by_skill["React"]["category"] == "Demonstrated Skills"
    assert by_skill["Next.js"]["category"] == "Partially Matched Skills"
    assert by_skill["Docker"]["category"] == "Missing Preferred Skills"

    # Generate roadmap from actual gaps
    rm_resp = client.post(
        "/api/v1/roadmaps/generate",
        headers=sh,
        json={"target_role": "Full-Stack Developer", "duration_weeks": 3, "daily_learning_minutes": 60},
    )
    assert rm_resp.status_code == 201
    rm = rm_resp.json()
    rm_id = rm["id"]
    first_task_id = rm["weeks"][0]["tasks"][0]["id"]

    # Mark task completed with private notes
    upd = client.patch(
        f"/api/v1/roadmaps/{rm_id}/tasks/{first_task_id}",
        headers=sh,
        json={"status": "completed", "notes": "Finished official tutorial notes."},
    )
    assert upd.status_code == 200
    assert upd.json()["progress"]["completed_tasks"] == 1

    # Regenerate must preserve completed task progress
    regen = client.post(f"/api/v1/roadmaps/{rm_id}/regenerate", headers=sh)
    assert regen.status_code == 200
    assert regen.json()["progress"]["completed_tasks"] == 1

    # Clean up physical PDF
    client.delete(f"/api/v1/resumes/{resume_id}", headers=sh)


def test_github_analyze_certificate_upload_and_hr_consent_isolation(client: TestClient) -> None:
    sh = _register(client, "STUDENT", "shared.stu@example.edu")
    hh = _register(client, "HR", "reviewer.hr@example.com")

    # Mock GitHub REST call cleanly (zero live network flakiness, never fakes unmocked data)
    fake_gh = {
        "repository_id": "999111",
        "repository_name": "synthetic/demo-app",
        "repository_url": "https://github.com/synthetic/demo-app",
        "description": "Demo FastAPI and React project",
        "primary_language": "Python",
        "is_private": False,
        "stars_count": 3,
        "forks_count": 1,
        "default_branch": "main",
        "topics": ["fastapi", "react"],
        "readme_summary": "Demo project built with FastAPI and React.",
        "detected_technologies": ["Python", "FastAPI", "React", "Docker"],
        "analysis_metadata": {"has_readme": True, "has_tests_folder": True},
        "verification_status": "evidence_found",
    }
    with patch("app.api.v1.endpoints.github.fetch_repository_evidence", return_value=fake_gh):
        repo_resp = client.post(
            "/api/v1/github/repositories/analyze",
            headers=sh,
            json={"repository_url": "https://github.com/synthetic/demo-app", "shared_with_hr": True},
        )
    assert repo_resp.status_code == 201
    assert repo_resp.json()["shared_with_hr"] is True

    # Student uploads certificate (unconfirmed status honest!)
    cert_resp = client.post(
        "/api/v1/evidence/certificates/upload",
        headers=sh,
        files={"file": ("cert.pdf", _pdf_bytes("Certificate ID: VER-2026-9988 AWS Cloud"), "application/pdf")},
        data={"certificate_name": "AWS Cloud Practitioner", "issuer": "AWS", "shared_with_hr": "false"},
    )
    assert cert_resp.status_code == 201
    assert cert_resp.json()["verification_status"] == "document_uploaded_unconfirmed"
    assert cert_resp.json()["certificate_id"] == "VER-2026-9988"

    # SSRF rejected on project URL verification endpoint
    ssrf_resp = client.post(
        "/api/v1/evidence/project/verify",
        headers=sh,
        json={"project_url": "http://169.254.169.254/latest/meta-data/"},
    )
    assert ssrf_resp.status_code == 400

    # Student blocked from HR candidate evidence endpoint
    assert client.get(
        "/api/v1/hr/candidates/00000000-0000-0000-0000-000000000000/evidence",
        headers=sh,
    ).status_code == 403

    # HR batch containing student's email sees ONLY shared GitHub repo, NOT unshared certificate
    batch = client.post(
        "/api/v1/screening/create",
        headers=hh,
        json={"title": "Phase C Cohort", "raw_description": SAMPLE_JD},
    )
    batch_id = batch.json()["id"]
    pdf_data = _pdf_bytes("Synthetic Learner\nshared.stu@example.edu\nSkills\nPython, React\nProjects\nBuilt React app")
    up = client.post(
        f"/api/v1/screening/{batch_id}/upload",
        headers=hh,
        files=[("files", ("shared_stu.pdf", pdf_data, "application/pdf"))],
    )
    cand_id = up.json()["uploaded"][0]["candidate_id"]
    resume_id = up.json()["uploaded"][0]["resume_id"]
    client.post(f"/api/v1/screening/{batch_id}/process?sync=true", headers=hh)

    hr_ev = client.get(f"/api/v1/hr/candidates/{cand_id}/evidence", headers=hh)
    assert hr_ev.status_code == 200
    assert len(hr_ev.json()["shared_github_evidence"]) == 1
    assert len(hr_ev.json()["shared_certificate_evidence"]) == 0  # unshared stays private!

    client.delete(f"/api/v1/resumes/{resume_id}", headers=hh)
