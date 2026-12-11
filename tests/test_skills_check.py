"""
Comprehensive Automated Test Suite for Skills Check.
Covers resume parsing (PDF/DOCX), upload security validation, NLP & JD matching,
ATS scoring, authentication, authorization, history persistence, and PDF report export.
"""

import io
import os
import sys
from pathlib import Path

import docx
import pytest
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

# Ensure backend directory is importable
PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))


SAMPLE_RESUME_LINES = [
    "Alex Rivera",
    "alex.rivera@example.com | +1 555-234-5678 | github.com/alexrivera",
    "Professional Summary",
    "Machine Learning Engineer with 3 years of experience building NLP and predictive ML systems.",
    "Technical Skills",
    "Python, Scikit-Learn, TensorFlow, PyTorch, SQL, Docker, Git, REST API, Flask, Pandas, NumPy, Problem Solving, Communication",
    "Experience",
    "ML Engineer | Acme AI Labs | 2022 - Present",
    "- Built and deployed NLP classification APIs using Python, Flask, and Docker, reducing inference latency by 35%.",
    "- Engineered feature pipelines with Pandas and Scikit-Learn across 200,000+ records.",
    "Projects",
    "Resume Skill Gap Analyzer",
    "- Developed a TF-IDF and cosine similarity engine using Python and Scikit-Learn with automated unit tests.",
    "Education",
    "Bachelor of Technology in Computer Science, State University (2018 - 2022)",
    "Certifications",
    "AWS Certified Cloud Practitioner, Deep Learning Specialization",
]


def make_pdf_bytes(lines):
    """Create a valid text-based PDF in memory using ReportLab."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    y = 750
    for line in lines:
        c.drawString(40, y, line)
        y -= 18
        if y < 50:
            c.showPage()
            y = 750
    c.save()
    buf.seek(0)
    return buf.getvalue()


def make_blank_pdf_bytes():
    """Create a valid PDF with no extractable text (simulating scanned/image PDF)."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    c.rect(50, 500, 200, 100)
    c.save()
    buf.seek(0)
    return buf.getvalue()


def make_docx_bytes(lines, include_table=False):
    """Create a valid DOCX file in memory with paragraphs and optional table."""
    document = docx.Document()
    for line in lines:
        document.add_paragraph(line)
    if include_table:
        table = document.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "Core Stack"
        table.cell(0, 1).text = "Kubernetes, Terraform, AWS, CI/CD, Linux"
    buf = io.BytesIO()
    document.save(buf)
    buf.seek(0)
    return buf.getvalue()


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Provide an isolated Flask test client backed by a fresh temporary SQLite DB."""
    db_file = tmp_path / "test_skills_check.db"
    monkeypatch.setenv("SQLITE_DB_PATH", str(db_file))
    monkeypatch.setenv("FLASK_ENV", "testing")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    import app as flask_app
    import db

    flask_app._DB_INITIALIZED = False
    db.init_db()
    flask_app.app.config["TESTING"] = True
    return flask_app.app.test_client()


def _upload_sample_pdf(client, job_role="AI / ML Engineer", jd_text=""):
    pdf_data = make_pdf_bytes(SAMPLE_RESUME_LINES)
    payload = {
        "resume": (io.BytesIO(pdf_data), "alex_resume.pdf"),
        "jobRole": job_role,
    }
    if jd_text:
        payload["jobDescription"] = jd_text
    return client.post("/upload-resume", data=payload, content_type="multipart/form-data")


# ============================================================
#  1. Health & Security Checks
# ============================================================


def test_health_and_debug_removed(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"
    assert data["storage_backend"] == "sqlite"
    assert "PDF" in data["supported_formats"] and "DOCX" in data["supported_formats"]

    # /debug/paths must not exist
    dbg = client.get("/debug/paths")
    assert dbg.status_code == 404


# ============================================================
#  2. Resume Upload & File Validation Tests
# ============================================================


def test_pdf_upload_and_analysis_endpoints(client):
    res = _upload_sample_pdf(client)
    assert res.status_code == 200
    body = res.get_json()
    assert body["success"] is True
    sid = body["session_id"]

    # Summary endpoint
    summary = client.get(f"/api/resume-summary?session_id={sid}")
    assert summary.status_code == 200
    sdata = summary.get_json()
    assert "Python" in sdata["found_technical"]
    assert "Scikit-Learn" in sdata["found_technical"]
    assert len(sdata["missing_technical"]) > 0
    assert "Education" in sdata["sections_detected"]
    assert "Experience" in sdata["sections_detected"]
    assert "Projects" in sdata["sections_detected"]
    assert "Certifications" in sdata["sections_detected"]
    assert sdata["experience_level"] in ("Mid (3-5 years)", "Junior (1-2 years)")

    # ATS endpoint
    ats = client.get(f"/api/ats-analysis?session_id={sid}")
    assert ats.status_code == 200
    adata = ats.get_json()
    assert 0 <= adata["ats_score"] <= 100
    assert "estimates" in adata["ats_disclaimer"].lower()
    assert "tfidf_similarity" in adata["nlp_scores"]
    assert "semantic_similarity" in adata["nlp_scores"]
    assert len(adata["formatting_recommendations"]) >= 1

    # Recommended roles endpoint
    roles = client.get(f"/api/recommended-roles?session_id={sid}")
    assert roles.status_code == 200
    rdata = roles.get_json()
    assert rdata["role"] in ("AI / ML Engineer", "Data Scientist")
    assert "not live" in rdata["sample_data_notice"].lower()

    # Suggested courses endpoint
    courses = client.get(f"/api/suggested-courses?session_id={sid}")
    assert courses.status_code == 200
    assert isinstance(courses.get_json()["courses"], list)

    # Learning roadmap endpoint (Beginner / Intermediate / Advanced)
    roadmap = client.get(f"/api/learning-roadmap?session_id={sid}")
    assert roadmap.status_code == 200
    rm = roadmap.get_json()
    assert "beginner" in rm and "intermediate" in rm and "advanced" in rm
    assert len(rm["beginner"]["items"]) >= 1
    assert rm["beginner"]["items"][0]["url"].startswith("http")


def test_docx_upload_with_table_extraction(client):
    docx_bytes = make_docx_bytes(
        [
            "Jordan Lee",
            "jordan@example.com",
            "Summary",
            "Cloud Engineer experienced in automation and containers.",
            "Experience",
            "Cloud Engineer (2 years of experience) managing cloud workloads.",
            "Education",
            "B.S. in Information Technology, Tech University",
        ],
        include_table=True,
    )
    res = client.post(
        "/upload-resume",
        data={
            "resume": (io.BytesIO(docx_bytes), "jordan_cloud.docx"),
            "jobRole": "Cloud Engineer",
        },
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    sid = res.get_json()["session_id"]

    summary = client.get(f"/api/resume-summary?session_id={sid}").get_json()
    # Skills extracted from DOCX table!
    assert "Kubernetes" in summary["found_technical"]
    assert "Terraform" in summary["found_technical"]
    assert "AWS" in summary["found_technical"]


def test_invalid_empty_and_spoofed_uploads(client):
    # Empty file
    r_empty = client.post(
        "/upload-resume",
        data={"resume": (io.BytesIO(b""), "empty.pdf"), "jobRole": "Software Engineer"},
        content_type="multipart/form-data",
    )
    assert r_empty.status_code == 400
    assert "empty" in r_empty.get_json()["error"].lower()

    # Unsupported extension
    r_exe = client.post(
        "/upload-resume",
        data={"resume": (io.BytesIO(b"MZ12345"), "malware.exe"), "jobRole": "Software Engineer"},
        content_type="multipart/form-data",
    )
    assert r_exe.status_code == 400

    # Legacy .doc explicitly rejected
    r_doc = client.post(
        "/upload-resume",
        data={"resume": (io.BytesIO(b"dummy"), "old_resume.doc"), "jobRole": "Software Engineer"},
        content_type="multipart/form-data",
    )
    assert r_doc.status_code == 400
    assert ".doc" in r_doc.get_json()["error"].lower()

    # Spoofed PDF magic bytes
    r_spoof = client.post(
        "/upload-resume",
        data={"resume": (io.BytesIO(b"not really a pdf"), "../../evil.pdf"), "jobRole": "Software Engineer"},
        content_type="multipart/form-data",
    )
    assert r_spoof.status_code == 400
    assert "signature" in r_spoof.get_json()["error"].lower()

    # Scanned / image-only PDF (no extractable text)
    r_scan = client.post(
        "/upload-resume",
        data={"resume": (io.BytesIO(make_blank_pdf_bytes()), "scanned.pdf"), "jobRole": "Software Engineer"},
        content_type="multipart/form-data",
    )
    assert r_scan.status_code == 400
    assert "ocr is not enabled" in r_scan.get_json()["error"].lower()


# ============================================================
#  3. Job Description Matching & NLP Tests
# ============================================================


def test_skill_aliases_and_jd_matching(client):
    # Use aliases like sklearn, tf, k8s, postgres
    alias_lines = [
        "Samira Patel",
        "samira@example.com",
        "Summary",
        "Backend and ML developer skilled in sklearn, tf, k8s, and postgres.",
        "Experience",
        "Built RESTful APIs in Python and Flask with 4 years of experience.",
        "Projects",
        "Deployed microservices on AWS.",
        "Education",
        "Master of Science in Computer Science",
    ]
    pdf_bytes = make_pdf_bytes(alias_lines)
    res = client.post(
        "/upload-resume",
        data={"resume": (io.BytesIO(pdf_bytes), "samira.pdf"), "jobRole": "AI / ML Engineer"},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    sid = res.get_json()["session_id"]

    summary = client.get(f"/api/resume-summary?session_id={sid}").get_json()
    assert "Scikit-Learn" in summary["found_technical"]
    assert "TensorFlow" in summary["found_technical"]

    # Now run JD Matcher against a JD requiring PyTorch & MLOps (missing) + Python & Flask (matched)
    jd_text = (
        "We are hiring an AI / ML Engineer with strong Python, Flask, Scikit-Learn, "
        "PyTorch, MLOps, and FastAPI experience to deploy NLP models."
    )
    match_res = client.post(
        "/api/job-match",
        json={"session_id": sid, "jobDescription": jd_text},
    )
    assert match_res.status_code == 200
    jd = match_res.get_json()["jd_match"]
    assert jd["has_job_description"] is True
    assert "Python" in jd["matched_skills"]
    assert "PyTorch" in jd["missing_skills"]
    assert "MLOps" in jd["missing_skills"]
    assert 0 <= jd["tfidf_similarity"] <= 100
    assert 0 <= jd["semantic_similarity"] <= 100
    assert 0 <= jd["overall_match_score"] <= 100
    assert jd["semantic_method"]


# ============================================================
#  4. Authentication, Authorization & History Tests
# ============================================================


def test_auth_history_and_unauthorized_isolation(client):
    # Guest uploads resume
    up = _upload_sample_pdf(client)
    assert up.status_code == 200
    guest_sid = up.get_json()["session_id"]

    # A second unauthenticated client WITHOUT the guest cookie cannot access guest_sid (IDOR protection)
    with client.application.test_client() as attacker:
        forbidden = attacker.get(f"/api/resume-summary?session_id={guest_sid}")
        assert forbidden.status_code == 403

    # Register User A and claim guest session
    reg_a = client.post(
        "/api/auth/register",
        json={
            "name": "Alice Dev",
            "email": "alice@example.com",
            "password": "StrongPassword123!",
            "claim_session_id": guest_sid,
        },
    )
    assert reg_a.status_code == 201
    assert reg_a.get_json()["user"]["email"] == "alice@example.com"

    # Duplicate email fails
    dup = client.post(
        "/api/auth/register",
        json={"name": "Alice 2", "email": "alice@example.com", "password": "StrongPassword123!"},
    )
    assert dup.status_code == 400

    # History lists claimed session
    hist = client.get("/api/history")
    assert hist.status_code == 200
    items = hist.get_json()["history"]
    assert len(items) == 1
    assert items[0]["id"] == guest_sid

    # User B cannot access User A's analysis
    with client.application.test_client() as client_b:
        reg_b = client_b.post(
            "/api/auth/register",
            json={"name": "Bob User", "email": "bob@example.com", "password": "AnotherPassword123!"},
        )
        assert reg_b.status_code == 201
        r_unauth = client_b.get(f"/api/ats-analysis?session_id={guest_sid}")
        assert r_unauth.status_code == 403

    # Delete history item as User A
    del_res = client.delete(f"/api/history/{guest_sid}")
    assert del_res.status_code == 200
    assert client.get("/api/history").get_json()["history"] == []

    # Logout invalidates session
    out = client.post("/api/auth/logout")
    assert out.status_code == 200
    assert client.get("/api/history").status_code == 401

    # Re-login succeeds
    login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    assert client.get("/api/auth/me").get_json()["authenticated"] is True


# ============================================================
#  5. PDF Report Export Test
# ============================================================


def test_pdf_report_download(client):
    up = _upload_sample_pdf(
        client,
        jd_text="Seeking an AI / ML Engineer proficient in Python, TensorFlow, PyTorch, and MLOps.",
    )
    assert up.status_code == 200
    sid = up.get_json()["session_id"]

    pdf_res = client.get(f"/api/report/pdf?session_id={sid}")
    assert pdf_res.status_code == 200
    assert pdf_res.mimetype == "application/pdf"
    assert pdf_res.data.startswith(b"%PDF-")
    assert len(pdf_res.data) > 1500


def test_corrupted_docx_and_non_resume_pdf_rejected(client):
    # Corrupted DOCX (valid ZIP header? no, invalid bytes)
    bad_docx = client.post(
        "/upload-resume",
        data={"resume": (io.BytesIO(b"PK\x03\x04corrupted"), "broken.docx"), "jobRole": "Data Analyst"},
        content_type="multipart/form-data",
    )
    assert bad_docx.status_code == 400

    # Valid PDF that is NOT a resume
    non_resume_pdf = make_pdf_bytes(["Weekly Grocery Shopping List", "Apples, bananas, milk, bread, coffee, eggs."])
    r_non = client.post(
        "/upload-resume",
        data={"resume": (io.BytesIO(non_resume_pdf), "grocery.pdf"), "jobRole": "Data Analyst"},
        content_type="multipart/form-data",
    )
    assert r_non.status_code == 400
    assert "resume" in r_non.get_json()["error"].lower()


def test_preferences_and_frontend_routes_and_vercel_entry(client):
    # Register & login
    reg = client.post(
        "/api/auth/register",
        json={"name": "Priya Nair", "email": "priya@example.com", "password": "SecurePass123!"},
    )
    assert reg.status_code == 201

    # Valid preference save
    pref_ok = client.put(
        "/api/auth/preferences",
        json={"darkMode": False, "autoAnalysis": True, "emailNotif": False},
    )
    assert pref_ok.status_code == 200
    assert pref_ok.get_json()["preferences"]["autoAnalysis"] is True

    # Honest rejection when enabling emailNotif without SMTP configured
    pref_email = client.put("/api/auth/preferences", json={"emailNotif": True})
    assert pref_email.status_code == 400
    assert "smtp" in pref_email.get_json()["error"].lower()

    # All canonical public pages & new assets return 200
    for path in (
        "/",
        "/page.html",
        "/page3.html",
        "/resume-summary.html",
        "/ats-analysis.html",
        "/job-match.html",
        "/recommended-job-role.html",
        "/suggested-courses.html",
        "/learning-roadmap.html",
        "/history.html",
        "/auth.html",
        "/settings.html",
        "/css/common.css",
        "/css/app-shell.js",
    ):
        resp = client.get(path)
        assert resp.status_code == 200, f"Expected 200 for {path}, got {resp.status_code}"

    # Verify Vercel entrypoint api/index.py imports Flask app cleanly
    sys.path.insert(0, str(PROJECT_ROOT))
    from api.index import app as vercel_app

    assert vercel_app is not None


def test_vercel_ephemeral_fallback_payload(tmp_path, monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("SQLITE_DB_PATH", raising=False)

    import app as flask_app
    import db

    flask_app._DB_INITIALIZED = False
    db.init_db()
    flask_app.app.config["TESTING"] = True
    c = flask_app.app.test_client()

    res = _upload_sample_pdf(c)
    assert res.status_code == 200
    body = res.get_json()
    assert body["storage_persistent"] is False
    cache = body.get("ephemeral_cache", {})
    for ep in (
        "/api/resume-summary",
        "/api/ats-analysis",
        "/api/recommended-roles",
        "/api/suggested-courses",
        "/api/learning-roadmap",
        "/api/job-match",
    ):
        assert ep in cache

