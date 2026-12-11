"""Automated tests for all Advanced Feature Expansion modules."""

from __future__ import annotations

import io
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from backend.main import create_app
from tests.test_platform import SAMPLE_RESUME_LINES, _make_settings, _register_and_header


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    app = create_app(_make_settings(tmp_path))
    return TestClient(app)


def _upload_sample_resume(client: TestClient, headers: dict[str, str], extra_lines: list[str] | None = None, version_label: str = "v1") -> dict:
    lines = list(SAMPLE_RESUME_LINES) + (extra_lines or [])
    res = client.post(
        "/api/resumes/analyze",
        headers=headers,
        data={"target_role": "Backend Developer", "version_label": version_label},
        files={"file": ("resume.txt", "\n".join(lines).encode("utf-8"), "text/plain")},
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_all_nine_templates_and_custom_pdf_export(client: TestClient) -> None:
    headers = _register_and_header(client, "tpl@example.com", "Template User")

    tpl_res = client.get("/api/builder/templates")
    assert tpl_res.status_code == 200
    templates = tpl_res.json()["templates"]
    template_ids = [t["id"] for t in templates]
    expected_ids = [
        "minimal_ats", "modern", "software_developer", "data_scientist",
        "academic", "fresher", "experienced", "internship", "management",
    ]
    assert template_ids == expected_ids

    base_content = {
        "personal": {"full_name": "Jordan Lee", "headline": "Backend Developer", "email": "jordan@example.com"},
        "summary": "Building reliable Python services and relational data pipelines.",
        "experience": [{"role": "Developer", "company": "Acme", "period": "2024 - 2026", "bullets": ["Built FastAPI endpoints."]}],
        "education": [{"degree": "B.Tech CS", "institution": "Tech University", "year": "2024", "details": "GPA 3.8"}],
        "projects": [{"name": "RoleCraft", "tech": "Python, SQLite", "description": "Resume analyzer."}],
        "skills": ["Python", "FastAPI", "SQL", "Docker"],
        "certifications": ["AWS Cloud Practitioner"],
        "customization": {
            "accent_color": "#0F766E",
            "font_scale": 1.05,
            "summary_heading": "CAREER OBJECTIVE",
            "section_order": ["summary", "education", "skills", "projects", "experience", "certifications"],
        },
    }

    for tid in expected_ids:
        payload = {"title": f"CV {tid}", "template": tid, "content": base_content}
        saved = client.post("/api/builder", headers=headers, json=payload)
        assert saved.status_code == 201, saved.text
        pdf_res = client.post("/api/builder/export-pdf", headers=headers, json=payload)
        assert pdf_res.status_code == 200
        assert pdf_res.content.startswith(b"%PDF-")
        text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf_res.content)).pages)
        assert "Jordan Lee" in text


def test_objective_mode_and_resume_version_comparison(client: TestClient) -> None:
    headers = _register_and_header(client, "ver@example.com", "Version User")

    # Fresher career objective generation
    obj = client.post(
        "/api/studio/improve",
        headers=headers,
        json={"mode": "objective", "text": "seeking software engineering internship", "target_role": "Software Engineer", "context": "Python, SQL"},
    )
    assert obj.status_code == 200
    assert "Software Engineer" in obj.json()["improved"]

    v1 = _upload_sample_resume(client, headers, version_label="v1-base")
    v2 = _upload_sample_resume(
        client,
        headers,
        extra_lines=["Kubernetes, Redis, CI/CD, GitHub Actions, REST API"],
        version_label="v2-improved",
    )

    # Rename version
    ren = client.patch(f"/api/resumes/{v2['id']}/version", headers=headers, json={"version_label": "v2-final"})
    assert ren.status_code == 200

    # Search filter
    filtered = client.get("/api/resumes?search=v2-final", headers=headers)
    assert filtered.status_code == 200
    assert len(filtered.json()["items"]) == 1

    # Compare versions
    cmp_res = client.get(f"/api/resumes/compare?base_id={v1['id']}&target_id={v2['id']}", headers=headers)
    assert cmp_res.status_code == 200
    cmp_data = cmp_res.json()
    assert cmp_data["ats_delta"] >= 0
    assert "Kubernetes" in cmp_data["added_skills"]


def test_interview_assistant_and_evaluation(client: TestClient) -> None:
    headers = _register_and_header(client, "iv@example.com", "Interview User")
    analysis = _upload_sample_resume(client, headers)

    gen = client.post(
        "/api/interview/generate",
        headers=headers,
        json={"analysis_id": analysis["id"], "target_role": "Backend Developer", "experience_level": "fresher"},
    )
    assert gen.status_code == 201, gen.text
    session = gen.json()
    categories = {q["category"] for q in session["questions"]}
    assert "Resume-Grounded" in categories
    assert "Technical" in categories
    assert "HR / Behavioral" in categories
    assert len(session["prep_plan"]) == 3

    qid = session["questions"][0]["id"]
    # Short answer rejected
    bad_eval = client.post(
        "/api/interview/evaluate",
        headers=headers,
        json={"session_id": session["id"], "question_id": qid, "user_answer": "too short"},
    )
    assert bad_eval.status_code == 422 or bad_eval.status_code == 400

    # Valid practice evaluation persisted
    ev = client.post(
        "/api/interview/evaluate",
        headers=headers,
        json={
            "session_id": session["id"],
            "question_id": qid,
            "user_answer": "I built the backend REST API using Python and PostgreSQL because we needed reliable relational transactions, and verified latency improved by 35% with integration tests.",
        },
    )
    assert ev.status_code == 200, ev.text
    assert ev.json()["score"] >= 70

    attempts = client.get(f"/api/interview/attempts?session_id={session['id']}", headers=headers)
    assert attempts.status_code == 200
    assert len(attempts.json()["items"]) == 1


def test_cover_letter_crud_and_pdf_export(client: TestClient) -> None:
    headers = _register_and_header(client, "cl@example.com", "Cover User")
    _upload_sample_resume(client, headers)

    gen = client.post(
        "/api/cover-letters/generate",
        headers=headers,
        json={
            "job_title": "Backend Engineer",
            "company": "Linear",
            "job_description": "Required: Python, FastAPI, PostgreSQL, Docker",
            "tone": "professional",
            "letter_format": "technical_highlight",
            "experience_level": "fresher",
        },
    )
    assert gen.status_code == 201, gen.text
    letter = gen.json()
    assert "Linear" in letter["content_text"]
    assert "Alex Rivera" in letter["content_text"]

    # Manual edit & save
    edited = client.post(
        "/api/cover-letters",
        headers=headers,
        json={
            "id": letter["id"],
            "job_title": "Backend Engineer",
            "company": "Linear",
            "tone": "concise",
            "letter_format": "standard",
            "content_text": letter["content_text"] + "\n\nEdited personal note.",
        },
    )
    assert edited.status_code == 201
    assert "Edited personal note." in edited.json()["content_text"]

    pdf_res = client.post(
        "/api/cover-letters/export-pdf",
        headers=headers,
        json={"job_title": "Backend Engineer", "company": "Linear", "content_text": edited.json()["content_text"]},
    )
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF-")

    assert client.delete(f"/api/cover-letters/{letter['id']}", headers=headers).status_code == 200


def test_application_tracker_and_notifications(client: TestClient) -> None:
    headers = _register_and_header(client, "apps@example.com", "Apps User")

    a1 = client.post(
        "/api/applications",
        headers=headers,
        json={
            "company": "Stripe",
            "role": "Backend Engineer",
            "status": "interview",
            "application_date": "2026-12-01",
            "interview_date": "2026-12-15",
            "follow_up_date": "2026-12-16",
            "notes": "Prepare system design.",
        },
    )
    assert a1.status_code == 201

    a2 = client.post(
        "/api/applications",
        headers=headers,
        json={"company": "Vercel", "role": "Platform Engineer", "status": "applied", "application_date": "2026-12-02"},
    )
    assert a2.status_code == 201

    listed = client.get("/api/applications", headers=headers).json()
    assert listed["analytics"]["total"] == 2
    assert listed["analytics"]["by_status"]["interview"] == 1
    assert listed["analytics"]["response_rate_pct"] == 50

    # Filter & search
    filtered = client.get("/api/applications?status_filter=interview&search=Stripe", headers=headers).json()
    assert len(filtered["items"]) == 1

    # Notifications reflect interview/follow-up reminders
    notifs = client.get("/api/career/notifications", headers=headers).json()["items"]
    assert any("Stripe" in n["title"] for n in notifs)

    assert client.delete(f"/api/applications/{a2.json()['id']}", headers=headers).status_code == 200


def test_linkedin_github_review_transparency_and_fallback(client: TestClient) -> None:
    headers = _register_and_header(client, "prof@example.com", "Profile User")
    _upload_sample_resume(client, headers)

    # Mock GitHub network call so test is deterministic offline and validates public-only messaging
    with patch(
        "backend.services.profile_review_service._fetch_public_github",
        return_value={
            "status": "fetched",
            "profile": {"name": "Alex Rivera", "bio": "Python backend developer", "public_repos": 8, "followers": 12, "blog": "", "location": ""},
            "repos": [
                {"name": "api-starter", "description": "FastAPI starter", "language": "Python", "stargazers_count": 4, "html_url": "https://github.com/alex/api-starter", "homepage": ""},
            ],
        },
    ):
        res = client.post(
            "/api/profile-review",
            headers=headers,
            json={
                "github_url": "https://github.com/alex",
                "linkedin_url": "https://linkedin.com/in/alex-rivera",
                "linkedin_headline": "Backend Developer | Python, FastAPI",
                "linkedin_about": "Computer science graduate building tested Python web APIs and SQL services.",
                "linkedin_experience": "Built REST APIs for internal tools.",
            },
        )
    assert res.status_code == 201, res.text
    rv = res.json()["review"]
    assert rv["github"]["fetch_status"] == "fetched"
    assert "Python" in rv["github"]["detected_languages"]
    assert "never" in rv["transparency_notice"].lower() or "no private" in rv["transparency_notice"].lower()


def test_portfolio_generator_xss_escaping_downloads_profile_and_isolation(client: TestClient) -> None:
    user_a = _register_and_header(client, "pa@example.com", "Portfolio A")
    user_b = _register_and_header(client, "pb@example.com", "Portfolio B")
    _upload_sample_resume(client, user_a)

    # Seed portfolio from verified resume
    seeded = client.post("/api/portfolio/from-resume", headers=user_a, json={})
    assert seeded.status_code == 200
    content = seeded.json()
    content["about"] = "<script>alert(1)</script> Verified backend engineer."

    saved = client.post(
        "/api/portfolio",
        headers=user_a,
        json={"title": "Alex Portfolio", "layout": "dark_showcase", "content": content},
    )
    assert saved.status_code == 201
    pid = saved.json()["id"]

    # User B cannot delete User A's portfolio
    assert client.delete(f"/api/portfolio/{pid}", headers=user_b).status_code == 404

    # Export HTML escapes script tags safely
    html_res = client.post(
        "/api/portfolio/export-html",
        headers=user_a,
        json={"title": "Alex Portfolio", "layout": "dark_showcase", "content": content},
    )
    assert html_res.status_code == 200
    assert "<script>alert(1)</script>" not in html_res.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_res.text

    # Download Center & Profile Update & Frontend asset check
    dl = client.get("/api/career/downloads", headers=user_a)
    assert dl.status_code == 200
    assert len(dl.json()["portfolios"]) == 1

    prof = client.put(
        "/api/auth/profile",
        headers=user_a,
        json={"full_name": "Alex R.", "target_role": "Backend Developer", "experience_level": "experienced"},
    )
    assert prof.status_code == 200
    assert prof.json()["user"]["experience_level"] == "experienced"

    assert client.get("/assets/modules.js").status_code == 200
