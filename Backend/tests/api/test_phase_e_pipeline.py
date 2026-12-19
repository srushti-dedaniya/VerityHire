"""Comprehensive Phase E backend tests covering Jobs, Discovery, Applications, Kanban Pipeline, Phase D links, Notifications, Analytics, and Offers."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

PW = "VerityPhaseE#2026"


def _reg(client: TestClient, role: str, email: str, name: str = "Synthetic User") -> tuple[str, dict[str, str]]:
    if role == "STUDENT":
        res = client.post(
            "/api/v1/auth/register/student",
            json={
                "full_name": name,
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
                "full_name": name,
                "email": email,
                "password": PW,
                "confirm_password": PW,
                "company_name": "Northstar Tech",
                "designation": "Hiring Manager",
                "industry": "Software",
            },
        )
    assert res.status_code == 201, res.text
    data = res.json()
    return data["user"]["id"], {"Authorization": f"Bearer {data['access_token']}"}


def _job_payload(**overrides) -> dict:
    base = {
        "title": "Junior Backend Engineer",
        "department": "Platform",
        "description": "Build scalable Python FastAPI microservices backed by PostgreSQL and automated pytest suites.",
        "required_skills": ["Python", "FastAPI", "PostgreSQL"],
        "preferred_skills": ["Docker", "Redis"],
        "experience_level": "entry",
        "employment_type": "full_time",
        "work_mode": "hybrid",
        "location": "Bengaluru",
        "openings_count": 2,
        "requires_assessment": True,
        "requires_interview": True,
    }
    base.update(overrides)
    return base


def test_hr_job_crud_lifecycle_and_ownership_isolation(client: TestClient) -> None:
    _s_id, sh = _reg(client, "STUDENT", "stu.job@example.edu", "Aarav Student")
    _hr1_id, h1 = _reg(client, "HR", "hr1.job@example.com", "Meera HR")
    _hr2_id, h2 = _reg(client, "HR", "hr2.job@example.com", "Kiran HR")

    # Students cannot create or manage HR jobs
    assert client.post("/api/v1/hr/jobs/", headers=sh, json=_job_payload()).status_code == 403
    assert client.get("/api/v1/hr/jobs/", headers=sh).status_code == 403

    # HR1 creates draft job
    created = client.post("/api/v1/hr/jobs/", headers=h1, json=_job_payload())
    assert created.status_code == 201
    jid = created.json()["id"]
    assert created.json()["status"] == "draft"

    # Draft job is hidden from student discovery and detail
    disc = client.get("/api/v1/job-postings/", headers=sh).json()
    assert disc["total"] == 0
    assert client.get(f"/api/v1/job-postings/{jid}", headers=sh).status_code == 404

    # HR2 cannot edit, publish, duplicate, or delete HR1's job
    assert client.put(f"/api/v1/hr/jobs/{jid}", headers=h2, json=_job_payload(title="Hijack")).status_code == 403
    assert client.post(f"/api/v1/hr/jobs/{jid}/publish", headers=h2).status_code == 403
    assert client.post(f"/api/v1/hr/jobs/{jid}/duplicate", headers=h2).status_code == 403
    assert client.delete(f"/api/v1/hr/jobs/{jid}", headers=h2).status_code == 403

    # HR1 edits & publishes job
    updated = client.put(f"/api/v1/hr/jobs/{jid}", headers=h1, json=_job_payload(title="Backend Engineer I"))
    assert updated.status_code == 200 and updated.json()["title"] == "Backend Engineer I"
    pub = client.post(f"/api/v1/hr/jobs/{jid}/publish", headers=h1)
    assert pub.status_code == 200 and pub.json()["status"] == "published"

    # Pause, close, archive transitions
    assert client.post(f"/api/v1/hr/jobs/{jid}/pause", headers=h1).json()["status"] == "paused"
    assert client.post(f"/api/v1/hr/jobs/{jid}/close", headers=h1).json()["status"] == "closed"
    assert client.post(f"/api/v1/hr/jobs/{jid}/archive", headers=h1).json()["status"] == "archived"

    # Duplicate creates a draft copy
    dup = client.post(f"/api/v1/hr/jobs/{jid}/duplicate", headers=h1)
    assert dup.status_code == 201
    assert dup.json()["status"] == "draft"
    assert "(Copy)" in dup.json()["title"]
    assert client.delete(f"/api/v1/hr/jobs/{dup.json()['id']}", headers=h1).status_code == 200


def test_student_discovery_saved_jobs_applications_and_pipeline(client: TestClient) -> None:
    stu1_id, s1 = _reg(client, "STUDENT", "cand1@example.edu", "Priya Nair")
    _stu2_id, s2 = _reg(client, "STUDENT", "cand2@example.edu", "Rohan Verma")
    _hr1_id, h1 = _reg(client, "HR", "rec1@example.com", "Ananya HR")
    _hr2_id, h2 = _reg(client, "HR", "rec2@example.com", "Vikram HR")

    # Create one active published job, one draft, and one expired published job
    j_active = client.post(
        "/api/v1/hr/jobs/",
        headers=h1,
        json=_job_payload(
            title="Full Stack Python Dev",
            work_mode="remote",
            location="Remote",
            application_deadline=(datetime.now(timezone.utc) + timedelta(days=10)).isoformat(),
        ),
    ).json()["id"]
    client.post(f"/api/v1/hr/jobs/{j_active}/publish", headers=h1)

    j_draft = client.post("/api/v1/hr/jobs/", headers=h1, json=_job_payload(title="Secret Draft")).json()["id"]

    j_expired = client.post(
        "/api/v1/hr/jobs/",
        headers=h1,
        json=_job_payload(
            title="Expired Role",
            application_deadline=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
        ),
    ).json()["id"]
    client.post(f"/api/v1/hr/jobs/{j_expired}/publish", headers=h1)

    # Discovery filters
    res_remote = client.get("/api/v1/job-postings/?work_mode=remote&skill=fastapi", headers=s1).json()
    assert res_remote["total"] == 1
    assert res_remote["items"][0]["id"] == j_active

    # Bookmark save & remove
    assert client.post(f"/api/v1/student/saved-jobs/{j_active}", headers=s1).status_code == 201
    saved = client.get("/api/v1/student/saved-jobs/", headers=s1).json()
    assert len(saved) == 1 and saved[0]["is_saved"] is True
    assert client.delete(f"/api/v1/student/saved-jobs/{j_active}", headers=s1).status_code == 200
    assert len(client.get("/api/v1/student/saved-jobs/", headers=s1).json()) == 0

    # Validation guards: unpublished draft & expired job rejected
    assert client.post("/api/v1/applications/", headers=s1, json={"job_id": j_draft}).status_code == 400
    assert client.post("/api/v1/applications/", headers=s1, json={"job_id": j_expired}).status_code == 400

    # Student 1 applies cleanly
    app1_res = client.post(
        "/api/v1/applications/",
        headers=s1,
        json={"job_id": j_active, "cover_note": "Excited to contribute to platform services."},
    )
    assert app1_res.status_code == 201, app1_res.text
    app1 = app1_res.json()
    aid1 = app1["id"]
    assert app1["reference_id"].startswith("VH-APP-")
    assert app1["status"] == "applied"
    assert len(app1["history"]) == 1

    # Duplicate application prevented with 409
    assert client.post("/api/v1/applications/", headers=s1, json={"job_id": j_active}).status_code == 409

    # Ownership isolation: student 2 cannot view or withdraw student 1's application
    assert client.get(f"/api/v1/student/applications/{aid1}", headers=s2).status_code == 404
    assert client.post(f"/api/v1/student/applications/{aid1}/withdraw", headers=s2).status_code == 404

    # HR2 cannot view or modify HR1's application/pipeline
    assert client.get(f"/api/v1/hr/jobs/{j_active}/applications", headers=h2).status_code == 404
    assert client.get(f"/api/v1/hr/applications/{aid1}", headers=h2).status_code == 403
    assert client.post(f"/api/v1/hr/applications/{aid1}/status", headers=h2, json={"new_status": "under_review"}).status_code == 403

    # HR1 advances pipeline through valid forward transitions
    assert client.post(f"/api/v1/hr/applications/{aid1}/status", headers=h1, json={"new_status": "under_review"}).status_code == 200
    assert client.post(f"/api/v1/hr/applications/{aid1}/status", headers=h1, json={"new_status": "shortlisted"}).status_code == 200

    # Backward move without reason rejected; with reason succeeds and flags is_backward_move
    assert client.post(f"/api/v1/hr/applications/{aid1}/status", headers=h1, json={"new_status": "under_review"}).status_code == 400
    back = client.post(
        f"/api/v1/hr/applications/{aid1}/status",
        headers=h1,
        json={"new_status": "under_review", "reason": "Re-evaluating portfolio requirements."},
    )
    assert back.status_code == 200
    assert back.json()["history"][-1]["is_backward_move"] is True

    # HR cannot set withdrawn directly
    assert client.post(f"/api/v1/hr/applications/{aid1}/status", headers=h1, json={"new_status": "withdrawn"}).status_code == 400

    # Internal HR note added & hidden from student
    note = client.post(f"/api/v1/hr/applications/{aid1}/notes", headers=h1, json={"note_text": "Strong API fundamentals."})
    assert note.status_code == 201
    stu_view = client.get(f"/api/v1/student/applications/{aid1}", headers=s1).json()
    assert "notes" not in stu_view

    # Phase D assessment & interview linking
    assmt_id = client.post("/api/v1/assessments/", headers=h1, json={"title": "Py Test", "max_marks": 10}).json()["id"]
    q_payload = client.post(
        "/api/v1/assessments/generate-questions",
        headers=h1,
        json={"required_skills": ["python"], "difficulty": "easy", "count": 1},
    ).json()[0]
    q_add = client.post(f"/api/v1/assessments/{assmt_id}/questions", headers=h1, json={**q_payload, "hr_reviewed": True})
    assert q_add.status_code == 201, q_add.text
    pub_assmt = client.put(f"/api/v1/assessments/{assmt_id}/publish", headers=h1)
    assert pub_assmt.status_code == 200, pub_assmt.text
    assign_res = client.post(f"/api/v1/assessments/{assmt_id}/assign", headers=h1, json={"student_emails": ["cand1@example.edu"]})
    assert assign_res.status_code == 200 and assign_res.json()["assigned_count"] == 1, assign_res.text
    assignment_id = client.get("/api/v1/student/assessments", headers=s1).json()[0]["assignment_id"]
    linked_a = client.post(
        f"/api/v1/hr/applications/{aid1}/link-assessment",
        headers=h1,
        json={"assignment_id": assignment_id},
    )
    assert linked_a.status_code == 200
    assert linked_a.json()["assessment_assignment_id"] == assignment_id

    iv_res = client.post(
        "/api/v1/interviews/",
        headers=h1,
        json={
            "candidate_id": stu1_id,
            "interview_type": "technical",
            "scheduled_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
            "duration_minutes": 45,
        },
    )
    assert iv_res.status_code == 201, iv_res.text
    iv_id = iv_res.json()["id"]
    linked_iv = client.post(
        f"/api/v1/hr/applications/{aid1}/link-interview",
        headers=h1,
        json={"interview_id": iv_id},
    )
    assert linked_iv.status_code == 200
    assert linked_iv.json()["interview_id"] == iv_id

    # Student 2 applies and withdraws
    app2_id = client.post("/api/v1/applications/", headers=s2, json={"job_id": j_active}).json()["id"]
    wd = client.post(f"/api/v1/student/applications/{app2_id}/withdraw", headers=s2)
    assert wd.status_code == 200 and wd.json()["status"] == "withdrawn"
    # Withdrawn app cannot be transitioned by HR
    assert client.post(f"/api/v1/hr/applications/{app2_id}/status", headers=h1, json={"new_status": "under_review"}).status_code == 400


def test_notifications_analytics_and_offers_workflow(client: TestClient) -> None:
    _s1_id, s1 = _reg(client, "STUDENT", "offer.s1@example.edu", "Neha Student")
    _s2_id, s2 = _reg(client, "STUDENT", "offer.s2@example.edu", "Other Student")
    _hr1_id, h1 = _reg(client, "HR", "offer.h1@example.com", "Lead HR")
    _hr2_id, h2 = _reg(client, "HR", "offer.h2@example.com", "Rival HR")

    jid = client.post("/api/v1/hr/jobs/", headers=h1, json=_job_payload(title="Systems Engineer")).json()["id"]
    client.post(f"/api/v1/hr/jobs/{jid}/publish", headers=h1)
    aid = client.post("/api/v1/applications/", headers=s1, json={"job_id": jid}).json()["id"]

    # Notifications generated for both Student and HR
    s_unread = client.get("/api/v1/notifications/unread-count", headers=s1).json()["unread_count"]
    h_unread = client.get("/api/v1/notifications/unread-count", headers=h1).json()["unread_count"]
    assert s_unread >= 1 and h_unread >= 1

    s_notifs = client.get("/api/v1/notifications/", headers=s1).json()
    first_nid = s_notifs["items"][0]["id"]
    # Another user cannot mark/delete someone else's notification
    assert client.post(f"/api/v1/notifications/{first_nid}/read", headers=s2).status_code == 404
    assert client.delete(f"/api/v1/notifications/{first_nid}", headers=s2).status_code == 404

    assert client.post(f"/api/v1/notifications/{first_nid}/read", headers=s1).status_code == 200
    assert client.post("/api/v1/notifications/read-all", headers=h1).status_code == 200
    assert client.get("/api/v1/notifications/unread-count", headers=h1).json()["unread_count"] == 0

    # Analytics strictly scoped to owning HR
    ov1 = client.get("/api/v1/hr/analytics/overview", headers=h1).json()
    assert ov1["total_active_jobs"] == 1 and ov1["total_applications"] == 1
    ov2 = client.get("/api/v1/hr/analytics/overview", headers=h2).json()
    assert ov2["total_active_jobs"] == 0 and ov2["total_applications"] == 0

    apps_an = client.get("/api/v1/hr/analytics/applications?days=30", headers=h1).json()
    assert len(apps_an["by_job"]) == 1 and apps_an["by_job"][0]["applications"] == 1
    pipe_an = client.get("/api/v1/hr/analytics/pipeline", headers=h1).json()
    assert len(pipe_an["stages"]) == 10
    conv_an = client.get("/api/v1/hr/analytics/conversion", headers=h1).json()
    assert conv_an["funnel"][0]["count"] == 1

    # Offer workflow: create, isolate, accept, and test decline & withdraw
    offer_res = client.post(
        f"/api/v1/hr/applications/{aid}/offers",
        headers=h1,
        json={
            "compensation_text": "INR 12 LPA",
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
            "send_immediately": True,
        },
    )
    assert offer_res.status_code == 201
    oid = offer_res.json()["id"]
    assert offer_res.json()["status"] == "sent"

    # Unrelated student and rival HR cannot read/act on offer
    assert client.get(f"/api/v1/offers/{oid}", headers=s2).status_code == 404
    assert client.get(f"/api/v1/offers/{oid}", headers=h2).status_code == 404
    assert client.post(f"/api/v1/student/offers/{oid}/accept", headers=s2).status_code == 404
    assert client.post(f"/api/v1/hr/offers/{oid}/withdraw", headers=h2).status_code == 404

    # Student 1 accepts offer
    acc = client.post(f"/api/v1/student/offers/{oid}/accept", headers=s1)
    assert acc.status_code == 200 and acc.json()["status"] == "accepted"

    # Expired offer cannot be accepted
    expired_oid = client.post(
        f"/api/v1/hr/applications/{aid}/offers",
        headers=h1,
        json={
            "compensation_text": "INR 9 LPA",
            "expires_at": (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(),
            "send_immediately": True,
        },
    ).json()["id"]
    assert client.post(f"/api/v1/student/offers/{expired_oid}/accept", headers=s1).status_code == 400

    # Declined offer stores decline reason
    decline_oid = client.post(
        f"/api/v1/hr/applications/{aid}/offers",
        headers=h1,
        json={"compensation_text": "INR 10 LPA", "send_immediately": True},
    ).json()["id"]
    dec = client.post(f"/api/v1/student/offers/{decline_oid}/decline", headers=s1, json={"reason": "Accepted another role."})
    assert dec.status_code == 200 and dec.json()["status"] == "declined"
    assert dec.json()["decline_reason"] == "Accepted another role."

    # HR withdraw sent offer
    wd_oid = client.post(
        f"/api/v1/hr/applications/{aid}/offers",
        headers=h1,
        json={"compensation_text": "INR 11 LPA", "send_immediately": True},
    ).json()["id"]
    wd = client.post(f"/api/v1/hr/offers/{wd_oid}/withdraw", headers=h1)
    assert wd.status_code == 200 and wd.json()["status"] == "withdrawn"
