"""Comprehensive Phase G tests: AI JD generation, honesty guards, platform recommender,
OAuth state protection, assisted publishing, manual confirmation, history, and RBAC isolation.
"""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.models.github_evidence import OAuthState

PW = "VerityPhaseG#2026"


def _reg(client: TestClient, role: str, email: str) -> tuple[str, dict[str, str]]:
    if role == "STUDENT":
        res = client.post(
            "/api/v1/auth/register/student",
            json={
                "full_name": "Test Student",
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
                "full_name": "Test HR",
                "email": email,
                "password": PW,
                "confirm_password": PW,
                "company_name": "Northstar Tech",
                "designation": "Hiring Lead",
                "industry": "Software",
            },
        )
    assert res.status_code == 201, res.text
    d = res.json()
    return d["user"]["id"], {"Authorization": f"Bearer {d['access_token']}"}


def test_ai_jd_generation_missing_fields_refinement_and_rbac(client: TestClient) -> None:
    _sid, sh = _reg(client, "STUDENT", "stu.g@example.edu")
    _h1id, h1 = _reg(client, "HR", "hr1.g@example.com")

    # Students blocked from all AI job assistant routes
    assert (
        client.post(
            "/api/v1/hr/ai/jobs/generate",
            headers=sh,
            json={"prompt_text": "Need a React intern who builds responsive UIs for 3 months."},
        ).status_code
        == 403
    )

    gen = client.post(
        "/api/v1/hr/ai/jobs/generate",
        headers=h1,
        json={
            "prompt_text": (
                "I want a Frontend Developer intern who knows React, JavaScript, HTML, CSS "
                "and Tailwind CSS. They should build responsive web pages, integrate APIs, "
                "and fix UI bugs. The internship will be for 3 months."
            )
        },
    )
    assert gen.status_code == 200, gen.text
    body = gen.json()
    jd = body["structured_jd"]
    assert jd["employment_type"] == "internship"
    assert jd["internship_duration"] == "3 months"
    # Never invents missing compensation or benefits
    assert "not invented" in jd["compensation_or_stipend"].lower()
    assert "compensation" in body["missing_fields"]
    assert len(body["follow_up_questions"]) >= 3
    # Separates mandatory vs preferred skills
    mandatory_names = [s["skill"] for s in body["skill_analysis"]["mandatory"]]
    assert "React" in mandatory_names and "Tailwind CSS" in mandatory_names
    assert len(body["skill_analysis"]["preferred"]) > 0
    # Screening questions require HR approval
    assert all(q["hr_approved"] is False for q in body["screening_questions"])

    # Refinement & alternative titles
    refined = client.post(
        "/api/v1/hr/ai/jobs/improve",
        headers=h1,
        json={"structured_jd": jd, "action": "detailed"},
    )
    assert refined.status_code == 200
    assert len(refined.json()["structured_jd"]["responsibilities"]) > len(jd["responsibilities"])

    titles = client.post(
        "/api/v1/hr/ai/jobs/suggest-titles",
        headers=h1,
        json={"title": jd["job_title"], "skills": mandatory_names, "employment_type": "internship"},
    )
    assert titles.status_code == 200 and len(titles.json()["titles"]) >= 2


def test_platform_recommender_distribution_manual_confirm_and_isolation(client: TestClient) -> None:
    _h1id, h1 = _reg(client, "HR", "dist1@example.com")
    _h2id, h2 = _reg(client, "HR", "dist2@example.com")

    # Seed & check honest platform capabilities
    plats = client.get("/api/v1/hr/platforms/", headers=h1)
    assert plats.status_code == 200
    by_slug = {p["slug"]: p for p in plats.json()}
    assert by_slug["verityhire"]["supports_direct_api"] is True
    assert by_slug["internshala"]["supports_direct_api"] is False
    assert by_slug["linkedin"]["supports_direct_api"] is False

    # Recommendations favor Internshala & Unstop for internships
    recs = client.post(
        "/api/v1/hr/ai/jobs/recommend-platforms",
        headers=h1,
        json={
            "title": "Frontend Developer Intern",
            "employment_type": "internship",
            "experience_level": "entry",
            "skills": ["React", "JavaScript"],
            "work_mode": "remote",
        },
    )
    assert recs.status_code == 200
    rec_map = {r["slug"]: r for r in recs.json()["recommendations"]}
    assert rec_map["internshala"]["relevance_score"] > rec_map["naukri"]["relevance_score"]
    assert "not guaranteed" in rec_map["internshala"]["rationale"].lower()

    # Create Phase E job posting
    job_id = client.post(
        "/api/v1/hr/jobs/",
        headers=h1,
        json={
            "title": "Frontend Developer Intern",
            "description": "Build responsive React interfaces, integrate REST APIs, and fix UI bugs for 3 months.",
            "required_skills": ["React", "JavaScript"],
            "employment_type": "internship",
            "work_mode": "remote",
        },
    ).json()["id"]

    # Publishing requires explicit HR confirmation
    assert (
        client.post(
            f"/api/v1/hr/jobs/{job_id}/distribution/publish",
            headers=h1,
            json={"platforms": ["verityhire", "internshala"], "confirmed_by_hr": False},
        ).status_code
        == 400
    )

    # Preview formatted drafts without modifying original
    preview = client.post(
        f"/api/v1/hr/jobs/{job_id}/distribution/preview",
        headers=h1,
        json={"platforms": ["verityhire", "linkedin", "internshala"]},
    )
    assert preview.status_code == 200 and len(preview.json()["previews"]) == 3

    # Unsupported platform rejected
    assert (
        client.post(
            f"/api/v1/hr/jobs/{job_id}/distribution/preview",
            headers=h1,
            json={"platforms": ["nonexistent_board"]},
        ).status_code
        == 400
    )

    # HR2 blocked from HR1's distribution endpoints
    assert client.get(f"/api/v1/hr/jobs/{job_id}/distribution", headers=h2).status_code == 403

    # Publish with explicit confirmation: VerityHire -> published, Internshala -> manual_publishing_required
    pub = client.post(
        f"/api/v1/hr/jobs/{job_id}/distribution/publish",
        headers=h1,
        json={"platforms": ["verityhire", "internshala"], "confirmed_by_hr": True},
    )
    assert pub.status_code == 200
    p_map = {p["platform_slug"]: p for p in pub.json()["postings"]}
    assert p_map["verityhire"]["status"] == "published"
    assert p_map["internshala"]["status"] == "manual_publishing_required"

    # Manual confirmation marks posting as manually_confirmed (never mislabeled API-verified)
    intern_pid = p_map["internshala"]["id"]
    conf = client.post(
        f"/api/v1/hr/jobs/{job_id}/distribution/{intern_pid}/manual-confirm",
        headers=h1,
        json={"external_posting_url": "https://internshala.com/internship/detail/example-123"},
    )
    assert conf.status_code == 200
    assert conf.json()["status"] == "manually_confirmed"

    # Close & inspect immutable history
    assert client.post(f"/api/v1/hr/jobs/{job_id}/distribution/{intern_pid}/close", headers=h1).json()["status"] == "closed"
    hist = client.get(f"/api/v1/hr/jobs/{job_id}/distribution/history", headers=h1).json()
    assert len(hist) >= 3


def test_oauth_callback_validates_state_and_encrypts_token(client: TestClient, db_session) -> None:
    hr_id, h1 = _reg(client, "HR", "oauth.g@example.com")
    from uuid import UUID
    from app.core.security import hash_opaque_token

    # Invalid state rejected
    assert client.get("/api/v1/hr/platforms/linkedin/callback?state=bad&code=abc").status_code == 400

    # Valid state creates encrypted connection & marks single-use state consumed
    state_tok = "valid-oauth-state-phase-g"
    db_session.add(
        OAuthState(
            user_id=UUID(hr_id),
            provider="linkedin",
            state_hash=hash_opaque_token(state_tok),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
        )
    )
    db_session.commit()

    cb = client.get(f"/api/v1/hr/platforms/linkedin/callback?state={state_tok}&code=secret-code-123")
    assert cb.status_code == 200 and cb.json()["status"] == "connected"
    # Replay of consumed state is rejected
    assert client.get(f"/api/v1/hr/platforms/linkedin/callback?state={state_tok}&code=replay").status_code == 400

    conns = client.get("/api/v1/hr/platforms/connections", headers=h1).json()
    assert len(conns) == 1
    assert "secret-code-123" not in str(conns)

    assert client.delete("/api/v1/hr/platforms/linkedin/connection", headers=h1).status_code == 200
