"""Comprehensive end-to-end automated tests for the RoleCraft AI platform."""

from __future__ import annotations

import io
from pathlib import Path

import docx
import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from backend.core.config import Settings
from backend.main import create_app


def _make_settings(tmp_path: Path, ai_provider: str = "local", gemini_key: str = "", auth_limit: int = 30) -> Settings:
    return Settings(
        app_name="RoleCraft Test",
        app_env="test",
        app_host="127.0.0.1",
        app_port=8000,
        secret_key="test-secret-key-for-automated-tests-only-12345",
        token_ttl_hours=2,
        allowed_origins=["http://127.0.0.1:8000"],
        database_path=tmp_path / "test.db",
        max_upload_size_bytes=5 * 1024 * 1024,
        rate_limit_auth_per_minute=auth_limit,
        rate_limit_api_per_minute=200,
        ai_provider=ai_provider,
        gemini_api_key=gemini_key,
        gemini_model="gemini-2.0-flash",
        openai_api_key="",
        openai_model="gpt-4o-mini",
    )


def _build_sample_pdf(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    y = 750
    for line in lines:
        c.drawString(50, y, line)
        y -= 16
    c.save()
    return buf.getvalue()


def _build_sample_docx(paragraphs: list[str]) -> bytes:
    doc = docx.Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


SAMPLE_RESUME_LINES = [
    "Alex Rivera",
    "alex.rivera@example.com | +1 555-234-5678 | github.com/alexrivera",
    "SUMMARY",
    "Backend engineer experienced in Python, FastAPI, SQL, and Docker.",
    "EXPERIENCE",
    "Backend Engineer, Acme Corp (2024 - Present)",
    "- Engineered REST API services in Python and PostgreSQL, reducing latency by 35%.",
    "- Responsible for Docker deployments and CI/CD pipelines with GitHub Actions.",
    "EDUCATION",
    "B.S. in Computer Science, State University (2023)",
    "SKILLS",
    "Python, FastAPI, SQL, PostgreSQL, Docker, Git, C++, C#, Node.js, Unit Testing",
    "PROJECTS",
    "Resume Analytics Engine - Built NLP extraction and scoring tools.",
]


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    app = create_app(_make_settings(tmp_path))
    return TestClient(app)


def _register_and_header(client: TestClient, email: str, name: str = "Test User") -> dict[str, str]:
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "full_name": name, "password": "StrongPassword123"},
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_frontend_assets(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert "X-Content-Type-Options" in health.headers
    assert health.headers["X-Frame-Options"] == "DENY"

    index = client.get("/")
    assert index.status_code == 200
    assert "RoleCraft AI" in index.text

    for asset in ("/assets/styles.css", "/assets/app.js", "/assets/api.js", "/assets/charts.js", "/assets/builder.js"):
        res = client.get(asset)
        assert res.status_code == 200


def test_auth_flow_and_protected_routes(client: TestClient) -> None:
    # Protected route rejects unauthenticated access
    assert client.get("/api/resumes").status_code == 401
    assert client.get("/api/career/dashboard").status_code == 401

    # Reject short password
    bad_pw = client.post(
        "/api/auth/register",
        json={"email": "short@example.com", "full_name": "Short", "password": "123"},
    )
    assert bad_pw.status_code == 422 or bad_pw.status_code == 400

    headers = _register_and_header(client, "alice@example.com", "Alice")

    # Duplicate email returns 409
    dup = client.post(
        "/api/auth/register",
        json={"email": "alice@example.com", "full_name": "Alice", "password": "StrongPassword123"},
    )
    assert dup.status_code == 409

    # Wrong password rejected
    wrong_login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword999"},
    )
    assert wrong_login.status_code == 401

    # Valid login works
    good_login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "StrongPassword123"},
    )
    assert good_login.status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 200


def test_pdf_and_docx_parsing_plus_ats_transparency(client: TestClient) -> None:
    headers = _register_and_header(client, "bob@example.com", "Bob")

    pdf_bytes = _build_sample_pdf(SAMPLE_RESUME_LINES)
    res_pdf = client.post(
        "/api/resumes/analyze",
        headers=headers,
        data={"target_role": "Backend Developer"},
        files={"file": ("alex_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert res_pdf.status_code == 201, res_pdf.text
    data = res_pdf.json()

    skills = data["structured"]["skills"]["all_skills"]
    for expected in ("Python", "FastAPI", "PostgreSQL", "Docker", "C++", "C#", "Node.js"):
        assert expected in skills, f"Expected {expected} in {skills}"

    assert data["structured"]["contact"]["emails"] == ["alex.rivera@example.com"]
    assert "experience" in data["structured"]["detected_sections"]
    assert "education" in data["structured"]["detected_sections"]

    scores = data["scores"]
    assert len(scores["components"]) == 6
    assert abs(sum(c["weight"] for c in scores["components"]) - 1.0) < 1e-6
    assert "not predict hiring probability" in scores["methodology_disclaimer"].lower()

    # DOCX upload & typo/passive phrase detection
    docx_lines = SAMPLE_RESUME_LINES + ["Also recieved awards for experiance in developement."]
    docx_bytes = _build_sample_docx(docx_lines)
    res_docx = client.post(
        "/api/resumes/analyze",
        headers=headers,
        data={"target_role": "Software Engineer"},
        files={"file": ("alex_resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert res_docx.status_code == 201, res_docx.text
    issues = res_docx.json()["structured"]["readability"]["issues"]
    found_tokens = {i["found"] for i in issues}
    assert "recieved" in found_tokens or "experiance" in found_tokens


def test_invalid_file_rejections(client: TestClient) -> None:
    headers = _register_and_header(client, "sec@example.com", "Sec")

    # Unsupported extension
    bad_ext = client.post(
        "/api/resumes/analyze",
        headers=headers,
        files={"file": ("malware.exe", b"MZ123456", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Spoofed PDF magic bytes
    fake_pdf = client.post(
        "/api/resumes/analyze",
        headers=headers,
        files={"file": ("fake.pdf", b"NOT_A_PDF_HEADER_CONTENT", "application/pdf")},
    )
    assert fake_pdf.status_code == 400

    # Oversized file (>5MB)
    oversized = b"%PDF-" + (b"0" * (5 * 1024 * 1024 + 100))
    too_big = client.post(
        "/api/resumes/analyze",
        headers=headers,
        files={"file": ("huge.pdf", oversized, "application/pdf")},
    )
    assert too_big.status_code == 400


def test_user_data_isolation_and_deletion(client: TestClient) -> None:
    user_a = _register_and_header(client, "usera@example.com", "User A")
    user_b = _register_and_header(client, "userb@example.com", "User B")

    txt_resume = "\n".join(SAMPLE_RESUME_LINES).encode("utf-8")
    created = client.post(
        "/api/resumes/analyze",
        headers=user_a,
        data={"target_role": "Backend Developer"},
        files={"file": ("resume.txt", txt_resume, "text/plain")},
    )
    assert created.status_code == 201
    analysis_id = created.json()["id"]

    # User B cannot access, export, or delete User A's analysis
    assert client.get(f"/api/resumes/{analysis_id}", headers=user_b).status_code == 404
    assert client.get(f"/api/resumes/{analysis_id}/export?format=pdf", headers=user_b).status_code == 404
    assert client.delete(f"/api/resumes/{analysis_id}", headers=user_b).status_code == 404
    assert len(client.get("/api/resumes", headers=user_b).json()["items"]) == 0

    # User A can export PDF and TXT, then delete
    pdf_exp = client.get(f"/api/resumes/{analysis_id}/export?format=pdf", headers=user_a)
    assert pdf_exp.status_code == 200
    assert pdf_exp.content.startswith(b"%PDF-")

    txt_exp = client.get(f"/api/resumes/{analysis_id}/export?format=txt", headers=user_a)
    assert txt_exp.status_code == 200
    assert "ROLECRAFT AI" in txt_exp.text

    assert client.delete(f"/api/resumes/{analysis_id}", headers=user_a).status_code == 200
    assert client.get(f"/api/resumes/{analysis_id}", headers=user_a).status_code == 404


def test_jd_intelligence_studio_builder_and_career_modules(client: TestClient) -> None:
    headers = _register_and_header(client, "career@example.com", "Career User")

    # 1. Analyze resume
    txt_resume = "\n".join(SAMPLE_RESUME_LINES).encode("utf-8")
    res = client.post(
        "/api/resumes/analyze",
        headers=headers,
        data={"target_role": "Backend Developer"},
        files={"file": ("my_cv.txt", txt_resume, "text/plain")},
    )
    analysis_id = res.json()["id"]

    # 2. JD Intelligence match
    jd_text = (
        "Senior Backend Engineer\n"
        "Required: 2+ years of experience with Python, FastAPI, PostgreSQL, Docker, Kubernetes, and REST API.\n"
        "Preferred: Redis, GraphQL, and AWS experience."
    )
    jd_res = client.post(
        "/api/jd/analyze",
        headers=headers,
        data={"job_title": "Senior Backend Engineer", "company": "Acme", "jd_text": jd_text, "analysis_id": analysis_id},
    )
    assert jd_res.status_code == 201, jd_res.text
    jd_data = jd_res.json()
    assert "Kubernetes" in jd_data["match_result"]["missing_required_skills"]
    assert "Python" in jd_data["match_result"]["matched_required_skills"]
    assert jd_data["extracted_jd"]["min_years_experience"] == 2
    assert jd_data["match_result"]["semantic_similarity"] is not None

    # 3. AI Improvement Studio (truthful local mode)
    imp = client.post(
        "/api/studio/improve",
        headers=headers,
        json={"mode": "bullet", "text": "Responsible for building user APIs in FastAPI", "target_role": "Backend Developer"},
    )
    assert imp.status_code == 200
    imp_json = imp.json()
    assert imp_json["improved"].startswith("Led")
    assert "[measurable outcome" in imp_json["improved"]

    # 4. Resume Builder CRUD + PDF export
    draft_payload = {
        "title": "Modern Backend CV",
        "template": "modern",
        "content": {
            "personal": {"full_name": "Alex Rivera", "headline": "Backend Engineer", "email": "alex@example.com"},
            "summary": "Backend engineer focused on reliable Python APIs.",
            "experience": [{"role": "Backend Engineer", "company": "Acme", "period": "2024 - Present", "bullets": ["Built FastAPI endpoints."]}],
            "education": [{"degree": "B.S. CS", "institution": "State Univ", "year": "2023", "details": ""}],
            "projects": [{"name": "RoleCraft", "tech": "Python, SQLite", "description": "ATS analyzer."}],
            "skills": ["Python", "FastAPI", "SQL"],
            "certifications": [],
        },
    }
    saved = client.post("/api/builder", headers=headers, json=draft_payload)
    assert saved.status_code == 201
    draft_id = saved.json()["id"]
    assert len(client.get("/api/builder", headers=headers).json()["items"]) == 1

    pdf_out = client.post("/api/builder/export-pdf", headers=headers, json=draft_payload)
    assert pdf_out.status_code == 200
    assert pdf_out.content.startswith(b"%PDF-")
    reader = PdfReader(io.BytesIO(pdf_out.content))
    extracted_pdf_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "Alex Rivera" in extracted_pdf_text

    assert client.delete(f"/api/builder/{draft_id}", headers=headers).status_code == 200

    # 5. Skills Gap + Progress + Career Recommendations + Dashboard
    gap = client.post("/api/career/skills-gap", headers=headers, json={"target_role": "Backend Developer"})
    assert gap.status_code == 200
    assert gap.json()["readiness_percentage"] > 0

    prog = client.post("/api/career/skill-progress", headers=headers, json={"skill_name": "Redis", "status": "completed"})
    assert prog.status_code == 200

    recs = client.get("/api/career/recommendations", headers=headers)
    assert recs.status_code == 200
    assert recs.json()["has_resume"] is True
    assert len(recs.json()["recommendations"]) >= 5

    dash = client.get("/api/career/dashboard", headers=headers)
    assert dash.status_code == 200
    kpis = dash.json()["kpis"]
    assert kpis["total_resumes_analyzed"] == 1
    assert kpis["jd_matches_count"] == 1
    assert kpis["completed_skills_count"] == 1


def test_ai_fallback_when_external_provider_fails(tmp_path: Path) -> None:
    # Configure bogus Gemini key and ensure graceful fallback to local NLP
    app = create_app(_make_settings(tmp_path, ai_provider="gemini", gemini_key="invalid-key"))
    c = TestClient(app)
    headers = _register_and_header(c, "fb@example.com", "Fallback")
    res = c.post(
        "/api/studio/improve",
        headers=headers,
        json={"mode": "summary", "text": "python developer building apis", "target_role": "Backend Developer"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["provider_used"] == "local"
    assert body["fallback_used"] is True


def test_auth_rate_limiting(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path, auth_limit=5))
    c = TestClient(app)
    for _ in range(5):
        c.post("/api/auth/login", json={"email": "nobody@example.com", "password": "wrong"})
    blocked = c.post("/api/auth/login", json={"email": "nobody@example.com", "password": "wrong"})
    assert blocked.status_code == 429
