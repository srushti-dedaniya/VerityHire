"""Comprehensive Phase D backend tests (mocked Judge0, hidden test protection, conflict detection, consent, AI rubric)."""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient

PW = "VerityPhaseD#2026"


def _reg(client: TestClient, role: str, email: str) -> tuple[str, dict[str, str]]:
    if role == "STUDENT":
        res = client.post(
            "/api/v1/auth/register/student",
            json={
                "full_name": "Synthetic Candidate",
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
                "full_name": "Synthetic Recruiter",
                "email": email,
                "password": PW,
                "confirm_password": PW,
                "company_name": "Example Tech",
                "designation": "Lead",
                "industry": "Software",
            },
        )
    assert res.status_code == 201
    data = res.json()
    return data["user"]["id"], {"Authorization": f"Bearer {data['access_token']}"}


def test_assessment_lifecycle_hidden_tests_mocked_judge0_and_integrity(client: TestClient) -> None:
    stu_id, sh = _reg(client, "STUDENT", "coder.stu@example.edu")
    _hr_id, hh = _reg(client, "HR", "builder.hr@example.com")

    # Student blocked from HR builder
    assert client.post("/api/v1/assessments/", headers=sh, json={"title": "Blocked"}).status_code == 403

    # HR creates draft assessment & generates questions
    assmt = client.post("/api/v1/assessments/", headers=hh, json={"title": "Backend Challenge", "max_marks": 25.0}).json()
    aid = assmt["id"]

    suggested = client.post(
        "/api/v1/assessments/generate-questions",
        headers=hh,
        json={"required_skills": ["python", "data structures"], "difficulty": "easy", "count": 2},
    )
    assert suggested.status_code == 200 and len(suggested.json()) == 2
    q_payload = suggested.json()[0]
    assert q_payload["is_ai_suggested"] is True and q_payload["hr_reviewed"] is False

    q_add = client.post(f"/api/v1/assessments/{aid}/questions", headers=hh, json={**q_payload, "hr_reviewed": True})
    assert q_add.status_code == 201
    qid = q_add.json()["id"]
    # Hidden test cases NEVER exposed
    assert "test_cases" not in q_add.json()
    assert "encrypted_input" not in str(q_add.json())

    # Publish & assign
    assert client.put(f"/api/v1/assessments/{aid}/publish", headers=hh).status_code == 200
    assign_resp = client.post(
        f"/api/v1/assessments/{aid}/assign",
        headers=hh,
        json={"student_emails": ["coder.stu@example.edu"]},
    )
    assert assign_resp.json()["assigned_count"] == 1

    # Student lists & starts with consent
    stu_list = client.get("/api/v1/student/assessments", headers=sh).json()
    assignment_id = stu_list[0]["assignment_id"]
    started = client.post(
        f"/api/v1/student/assessments/{assignment_id}/start",
        headers=sh,
        json={"monitoring_consent": True, "camera_consent": False, "microphone_consent": False},
    )
    assert started.status_code == 200
    session_id = started.json()["session_id"]

    # Log focus event (never labels cheating)
    assert client.post(
        f"/api/v1/student/assessments/{assignment_id}/events",
        headers=sh,
        json={"event_type": "tab_hidden"},
    ).status_code == 200

    # Mock isolated Judge0 execution cleanly
    def fake_exec(language: str, source_code: str, stdin: str = ""):
        expected = {"2 7 11 15\n9": "0 1", "3 2 4\n6": "1 2", "3 3\n6": "0 1"}.get(stdin, "")
        return {
            "status": "Accepted",
            "status_id": 3,
            "stdout": expected + "\n",
            "stderr": "",
            "compile_output": "",
            "execution_time_ms": 18.0,
            "memory_usage_kb": 14000.0,
        }

    with patch("app.api.v1.endpoints.coding.is_execution_provider_configured", return_value=True):
        with patch("app.api.v1.endpoints.coding.execute_code_sandboxed", side_effect=fake_exec):
            sub = client.post(
                "/api/v1/code/submit",
                headers=sh,
                json={"session_id": session_id, "question_id": qid, "language": "python", "source_code": "def solve():\n    pass\n"},
            )
    assert sub.status_code == 201
    assert sub.json()["passed_count"] == sub.json()["total_count"]
    assert sub.json()["marks_obtained"] == 25.0
    # Verify hidden inputs are NOT leaked in submission response
    assert "3 2 4" not in str(sub.json())

    # Finalize assessment
    fin = client.post(f"/api/v1/student/assessments/{assignment_id}/submit", headers=sh)
    assert fin.status_code == 200 and fin.json()["total_marks_obtained"] == 25.0

    # HR monitoring sees focus event count & score
    mon = client.get(f"/api/v1/assessments/{aid}/assignments", headers=hh).json()
    assert mon[0]["focus_loss_events"] == 1
    assert mon[0]["score"] == 25.0

    # Unified candidate report keeps coding score separate
    rep = client.get(f"/api/v1/hr/candidates/{stu_id}/assessment-report", headers=hh).json()
    assert rep["coding_assessment"]["score_percent"] == 100.0


def test_interview_conflict_detection_consent_recording_and_rubric_analysis(client: TestClient) -> None:
    _stu_id, sh = _reg(client, "STUDENT", "iv.stu@example.edu")
    _hr_id, hh = _reg(client, "HR", "iv.hr@example.com")

    slot = (datetime.now(timezone.utc) + timedelta(days=2)).replace(microsecond=0).isoformat()
    iv_resp = client.post(
        "/api/v1/interviews/",
        headers=hh,
        json={
            "candidate_email": "iv.stu@example.edu",
            "interview_type": "Technical Interview",
            "scheduled_at": slot,
            "duration_minutes": 45,
            "questions": [
                {"question_text": "Explain stack vs queue.", "expected_concepts": ["LIFO", "FIFO"]},
            ],
        },
    )
    assert iv_resp.status_code == 201
    iv_id = iv_resp.json()["id"]

    # Overlapping slot must return 409 Conflict
    conflict = client.post(
        "/api/v1/interviews/",
        headers=hh,
        json={
            "candidate_email": "iv.stu@example.edu",
            "scheduled_at": slot,
            "duration_minutes": 30,
        },
    )
    assert conflict.status_code == 409

    # Student accepts invitation
    assert client.post(f"/api/v1/interviews/{iv_id}/accept", headers=sh).json()["status"] == "accepted"

    # Recording blocked before BOTH participants consent
    assert client.post(f"/api/v1/interviews/{iv_id}/recording/start", headers=hh).status_code == 403
    client.post(f"/api/v1/interviews/{iv_id}/consent", headers=hh, json={"recording_consent": True})
    assert client.post(f"/api/v1/interviews/{iv_id}/recording/start", headers=hh).status_code == 403
    client.post(f"/api/v1/interviews/{iv_id}/consent", headers=sh, json={"recording_consent": True})
    started_rec = client.post(f"/api/v1/interviews/{iv_id}/recording/start", headers=hh)
    assert started_rec.status_code == 200
    assert client.post(f"/api/v1/interviews/{iv_id}/recording/stop", headers=hh).json()["recording_status"] == "stopped"

    # Save reviewed transcript & run content-only rubric evaluation
    client.post(
        f"/api/v1/interviews/{iv_id}/transcribe",
        headers=hh,
        json={
            "transcript_text": (
                "A stack follows LIFO ordering where the last pushed item pops first, "
                "for example undo history. A queue follows FIFO ordering where the first enqueued item dequeues first."
            )
        },
    )
    analyzed = client.post(f"/api/v1/interviews/{iv_id}/analyze", headers=hh)
    assert analyzed.status_code == 200
    ev = analyzed.json()["evaluations"][0]
    assert ev["technical_score"] > 70.0
    assert ev["evidence_excerpt"] is not None

    # Short/empty transcript yields Insufficient evidence
    client.post(f"/api/v1/interviews/{iv_id}/transcribe", headers=hh, json={"transcript_text": "Too short"})
    empty_eval = client.post(f"/api/v1/interviews/{iv_id}/analyze", headers=hh).json()["evaluations"][0]
    assert empty_eval["explanation"] == "Insufficient evidence to evaluate."
