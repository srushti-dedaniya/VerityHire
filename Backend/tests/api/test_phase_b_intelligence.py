"""End-to-end Phase B tests using synthetic in-memory PDF & DOCX resumes."""

import io
import zipfile

from docx import Document
from fastapi.testclient import TestClient
import pymupdf

from app.ai_engine.skill_taxonomy import extract_skills_from_text
from app.matching_engine.jd_parser import parse_job_description

PW = "VerityPhaseB#2026"

SAMPLE_JD = """
Full-Stack Software Engineer
About Us
We build thoughtful developer tools for modern engineering teams.

Required Qualifications
- 2+ years of experience building web applications
- Strong proficiency in Python, FastAPI, PostgreSQL, and React.js
- Experience designing REST APIs and automated testing with Pytest
- Bachelor's degree in Computer Science or related field

Preferred Qualifications
- Familiarity with Docker, Redis, and AWS is a plus
"""


def _make_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 60), text, fontsize=10)
    data = doc.tobytes()
    doc.close()
    return data


def _make_docx_bytes(lines: list[str]) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _register_and_header(client: TestClient, role: str, email: str) -> dict[str, str]:
    if role == "STUDENT":
        res = client.post(
            "/api/v1/auth/register/student",
            json={
                "full_name": "Synthetic Student",
                "email": email,
                "password": PW,
                "confirm_password": PW,
                "university_name": "Example Tech University",
                "degree": "B.Tech",
                "department": "Computer Science",
                "graduation_year": 2026,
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
                "company_name": "Example Labs",
                "designation": "Recruiter",
                "industry": "Software",
            },
        )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


STRONG_CANDIDATE_TEXT = """Synthetic Candidate One
candidate.one@example.com | +1 555 201 3344
https://github.com/example-one | https://linkedin.com/in/example-one

Summary
Backend-focused engineer with 3 years of experience building Python and React systems.

Skills
Python, FastAPI, PostgreSQL, React.js, TypeScript, Docker, Pytest, REST API, Git

Experience
Software Engineer | Acme Synthetic Corp | Jan 2023 - Present
- Developed FastAPI microservices backed by Postgres and REST APIs.
- Wrote automated integration suites using Pytest.
- Containerized production workloads using Docker.

Projects
Analytics Portal
- Built a responsive dashboard using React.js and TypeScript consuming REST APIs.

Education
Bachelor of Science in Computer Science, Example State University, 2022
"""

WEAK_CANDIDATE_LINES = [
    "Synthetic Candidate Two",
    "candidate.two@example.com",
    "Skills",
    "HTML, CSS, Python",
    "Projects",
    "Made a website using HTML and CSS.",
    "Education",
    "Diploma in General Computing, 2025",
]


def test_skill_taxonomy_normalization_and_jd_parsing() -> None:
    grouped = extract_skills_from_text("Worked with React.js, JS, Postgres, Node, and JavaScript.")
    flat = [s for grp in grouped.values() for s in grp]
    assert "React" in flat
    assert "JavaScript" in flat
    assert "PostgreSQL" in flat
    assert "Node.js" in flat
    assert "Java" not in flat

    parsed_jd = parse_job_description(SAMPLE_JD)
    assert "Python" in parsed_jd["required_skills"]
    assert "FastAPI" in parsed_jd["required_skills"]
    assert "PostgreSQL" in parsed_jd["required_skills"]
    assert "Docker" in parsed_jd["preferred_skills"]
    assert parsed_jd["required_experience_years"] == 2.0


def test_upload_validation_rejects_bad_and_disguised_files(client: TestClient) -> None:
    sh = _register_and_header(client, "STUDENT", "val.student@example.edu")

    # Wrong extension
    bad_ext = client.post(
        "/api/v1/resumes/upload",
        headers=sh,
        files={"file": ("script.exe", b"MZ1234", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Disguised non-PDF bytes with .pdf extension
    fake_pdf = client.post(
        "/api/v1/resumes/upload",
        headers=sh,
        files={"file": ("fake.pdf", b"NOT_A_REAL_PDF_FILE", "application/pdf")},
    )
    assert fake_pdf.status_code == 400

    # DOCX archive containing disallowed macro file
    evil_buf = io.BytesIO()
    with zipfile.ZipFile(evil_buf, "w") as zf:
        zf.writestr("word/document.xml", "<w:document/>")
        zf.writestr("word/vbaProject.bin", "macro")
    macro_docx = client.post(
        "/api/v1/resumes/upload",
        headers=sh,
        files={
            "file": (
                "evil.docx",
                evil_buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert macro_docx.status_code == 400


def test_student_pdf_upload_analysis_evidence_improver_and_pdf_report(client: TestClient) -> None:
    sh = _register_and_header(client, "STUDENT", "stu.flow@example.edu")
    other_sh = _register_and_header(client, "STUDENT", "other.stu@example.edu")

    pdf_bytes = _make_pdf_bytes(STRONG_CANDIDATE_TEXT)
    up = client.post(
        "/api/v1/resumes/upload",
        headers=sh,
        files={"file": ("synthetic_one.pdf", pdf_bytes, "application/pdf")},
    )
    assert up.status_code == 201
    resume_id = up.json()["id"]
    assert up.json()["parsing_status"] == "parsed"
    assert "React" in up.json()["skills"]["frameworks"]

    # Ownership check: another student cannot read or delete this resume
    assert client.get(f"/api/v1/resumes/{resume_id}", headers=other_sh).status_code == 404
    assert client.delete(f"/api/v1/resumes/{resume_id}", headers=other_sh).status_code == 404

    # Run full student analysis
    analysis = client.post(
        "/api/v1/analysis/student",
        headers=sh,
        json={"resume_id": resume_id, "job_title": "Full-Stack Engineer", "job_description_text": SAMPLE_JD},
    )
    assert analysis.status_code == 201
    body = analysis.json()
    assert body["match_score"] > 65.0
    assert body["resume_quality_score"] > 60.0
    assert body["evidence_coverage_score"] > 40.0
    assert "verityhire-hybrid-v1" in body["model_version"]

    # Confirm exact verbatim proof exists for React
    react_ev = next(e for e in body["skill_evidence"] if e["skill_name"] == "React")
    assert react_ev["match_status"] == "supported"
    assert react_ev["resume_section"] == "projects"

    # Accept a suggestion and persist it
    analysis_id = body["id"]
    if body["recommendations"]:
        sid = body["recommendations"][0]["id"]
        upd = client.patch(
            f"/api/v1/analysis/{analysis_id}/suggestions/{sid}",
            headers=sh,
            json={"decision": "accepted"},
        )
        assert upd.status_code == 200
        assert any(r["id"] == sid and r["status"] == "accepted" for r in upd.json()["recommendations"])

    # Download generated PDF report
    pdf_resp = client.get(f"/api/v1/analysis/{analysis_id}/report", headers=sh)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")

    # Cleanup physical stored resume file cleanly
    assert client.delete(f"/api/v1/resumes/{resume_id}", headers=sh).status_code == 200


def test_hr_batch_screening_ranking_comparison_export_and_rbac(client: TestClient) -> None:
    sh = _register_and_header(client, "STUDENT", "blocked.stu@example.edu")
    hh = _register_and_header(client, "HR", "hr.batch@example.com")

    # Student blocked from HR screening endpoints
    assert client.post(
        "/api/v1/screening/create",
        headers=sh,
        json={"title": "Test", "raw_description": SAMPLE_JD},
    ).status_code == 403

    batch = client.post(
        "/api/v1/screening/create",
        headers=hh,
        json={"title": "Full-Stack Cohort", "job_title": "Full-Stack Engineer", "raw_description": SAMPLE_JD},
    )
    assert batch.status_code == 201
    batch_id = batch.json()["id"]

    strong_pdf = _make_pdf_bytes(STRONG_CANDIDATE_TEXT)
    weak_docx = _make_docx_bytes(WEAK_CANDIDATE_LINES)
    bad_file = b"NOT_A_PDF"

    up = client.post(
        f"/api/v1/screening/{batch_id}/upload",
        headers=hh,
        files=[
            ("files", ("strong.pdf", strong_pdf, "application/pdf")),
            ("files", ("weak.docx", weak_docx, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
            ("files", ("corrupt.pdf", bad_file, "application/pdf")),
        ],
    )
    assert up.status_code == 200
    assert up.json()["total_resumes"] == 2
    assert len(up.json()["rejected"]) == 1

    proc = client.post(f"/api/v1/screening/{batch_id}/process?sync=true", headers=hh)
    assert proc.status_code == 200
    assert proc.json()["processed_resumes"] == 2

    res = client.get(f"/api/v1/screening/{batch_id}/results?sort=highest", headers=hh)
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) == 2
    assert items[0]["match_score"] > items[1]["match_score"]
    assert items[0]["rank"] == 1

    # Candidate detail
    cand_detail = client.get(
        f"/api/v1/screening/{batch_id}/candidates/{items[0]['candidate_id']}",
        headers=hh,
    )
    assert cand_detail.status_code == 200
    assert "interview_discussion_areas" in cand_detail.json()

    # Side-by-side comparison
    ids_csv = f"{items[0]['candidate_id']},{items[1]['candidate_id']}"
    cmp_res = client.get(f"/api/v1/screening/{batch_id}/compare?candidate_ids={ids_csv}", headers=hh)
    assert cmp_res.status_code == 200
    assert len(cmp_res.json()["candidates"]) == 2

    # CSV export
    csv_resp = client.get(f"/api/v1/screening/{batch_id}/export", headers=hh)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "Synthetic Candidate One" in csv_resp.text

    # Delete stored synthetic files cleanly
    for item in items:
        client.delete(f"/api/v1/resumes/{item['resume_id']}", headers=hh)
