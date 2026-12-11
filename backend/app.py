"""
Skills Check — Flask Backend API & Static Frontend Server.
Provides secure resume parsing, NLP/ML analysis, JD matching, authentication,
persistent analysis history, and downloadable PDF reports.
"""

import os
import smtplib
import sys
import tempfile
import uuid
from email.message import EmailMessage

from dotenv import load_dotenv
from flask import Flask, jsonify, make_response, request, send_file, send_from_directory
from flask_cors import CORS
from werkzeug.exceptions import RequestEntityTooLarge

# Ensure backend modules are importable regardless of working directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))
sys.path.insert(0, BASE_DIR)

load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

import auth
import db
from analyzer import (
    compute_learning_roadmap,
    generate_ai_insight,
    run_full_analysis,
)
from courses import get_recommended_courses
from nlp_engine import generate_improvement_suggestions, match_resume_to_jd
from report_generator import generate_analysis_pdf
from resume_parser import (
    ALLOWED_JD_EXTENSIONS,
    ALLOWED_RESUME_EXTENSIONS,
    ResumeParseError,
    ResumeValidationError,
    extract_text_from_jd_file,
    is_valid_resume_text,
    parse_resume,
    validate_uploaded_file,
)
from skills_db import JOB_ROLES

app = Flask(__name__)

# Secret key for Flask & signing
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or os.urandom(32).hex()

# Upload size limit (default 5 MB)
MAX_UPLOAD_MB = float(os.environ.get("MAX_UPLOAD_SIZE_MB", "5"))
MAX_UPLOAD_BYTES = int(MAX_UPLOAD_MB * 1024 * 1024)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES + (2 * 1024 * 1024)  # headroom for multipart form fields

# Restricted CORS origins
raw_origins = os.environ.get(
    "CORS_ORIGINS",
    "http://localhost:5000,http://127.0.0.1:5000",
)
allowed_origins = [o.strip() for o in raw_origins.split(",") if o.strip()]
CORS(app, resources={r"/*": {"origins": allowed_origins}}, supports_credentials=True)

UPLOAD_FOLDER = (
    os.path.join(tempfile.gettempdir(), "uploads")
    if os.environ.get("VERCEL")
    else os.path.join(PROJECT_ROOT, "tmp", "uploads")
)
FRONTEND_FOLDER = os.path.join(PROJECT_ROOT, "public")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Initialize database schema/migrations safely
_DB_INITIALIZED = False


def ensure_db():
    """Lazily initialize database migrations once per worker."""
    global _DB_INITIALIZED
    if not _DB_INITIALIZED:
        db.init_db()
        _DB_INITIALIZED = True


@app.before_request
def before_request_init():
    ensure_db()


# ============================================================
#  Security Headers & Error Handlers
# ============================================================


@app.after_request
def apply_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(_err):
    return jsonify({"error": f"Uploaded payload exceeds the {MAX_UPLOAD_MB:g} MB limit."}), 413


@app.errorhandler(404)
def handle_not_found(_err):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Endpoint not found."}), 404
    return "Not found", 404


@app.errorhandler(500)
def handle_internal_error(_err):
    if request.path.startswith("/api/") or request.path == "/upload-resume":
        return jsonify({"error": "An unexpected server error occurred. Please try again."}), 500
    return "Internal server error", 500


# ============================================================
#  Optional Email Helper
# ============================================================


def is_smtp_configured():
    return bool(
        (os.environ.get("SMTP_HOST") or "").strip()
        and (os.environ.get("SMTP_USER") or "").strip()
        and (os.environ.get("SMTP_PASSWORD") or "").strip()
    )


def try_send_analysis_email(user, analysis_summary):
    """Send analysis completion summary if SMTP is configured and user opted in."""
    if not user or not is_smtp_configured():
        return False
    prefs = user.get("preferences") or {}
    if not prefs.get("emailNotif"):
        return False

    host = os.environ["SMTP_HOST"].strip()
    port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ["SMTP_USER"].strip()
    smtp_pass = os.environ["SMTP_PASSWORD"].strip()
    sender = (os.environ.get("SMTP_FROM") or smtp_user).strip()

    msg = EmailMessage()
    msg["Subject"] = f"Skills Check Analysis Ready — {analysis_summary['job_role']}"
    msg["From"] = sender
    msg["To"] = user["email"]
    msg.set_content(
        f"Hello {user['name']},\n\n"
        f"Your resume ({analysis_summary['filename']}) was analyzed for {analysis_summary['job_role']}.\n"
        f"Estimated ATS Keyword Coverage: {analysis_summary['ats_score']}%\n"
        f"Skills Match: {analysis_summary['skills_match_percentage']}%\n\n"
        "Log in to Skills Check to view your full report and download the PDF.\n"
    )

    try:
        with smtplib.SMTP(host, port, timeout=5) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        return True
    except Exception:
        return False


# ============================================================
#  Static Frontend Serving
# ============================================================


@app.route("/")
def home():
    """Serve the main landing page."""
    file_path = os.path.join(FRONTEND_FOLDER, "page.html")
    if os.path.exists(file_path):
        return send_from_directory(FRONTEND_FOLDER, "page.html")
    return jsonify({"error": "Frontend assets not found."}), 404


@app.route("/<path:filename>")
def serve_file(filename):
    """Serve allowed static files from the canonical public directory."""
    allowed_extensions = (
        ".html", ".css", ".js", ".png", ".jpg", ".jpeg", ".svg", ".ico", ".gif", ".webp"
    )
    if filename.endswith(allowed_extensions):
        safe_path = os.path.abspath(os.path.join(FRONTEND_FOLDER, filename))
        if safe_path.startswith(os.path.abspath(FRONTEND_FOLDER)) and os.path.exists(safe_path):
            return send_from_directory(FRONTEND_FOLDER, filename)
    return "File not found", 404


# ============================================================
#  Health & Capabilities
# ============================================================


@app.route("/api/health")
def api_health():
    """Return service health and configuration capability flags without exposing secrets."""
    storage = db.get_storage_config()
    return jsonify({
        "status": "ok",
        "storage_backend": storage["backend"],
        "storage_persistent": storage["persistent"],
        "max_upload_mb": MAX_UPLOAD_MB,
        "supported_formats": ["PDF", "DOCX"],
        "capabilities": {
            "smtp_configured": is_smtp_configured(),
            "llm_configured": bool(
                (os.environ.get("OPENAI_API_KEY") or "").strip()
                or (os.environ.get("GEMINI_API_KEY") or "").strip()
            ),
            "neural_semantic_configured": bool(
                os.environ.get("ENABLE_LOCAL_SEMANTIC_MODEL", "false").lower() == "true"
                or (os.environ.get("HF_API_TOKEN") or "").strip()
            ),
        },
        "available_roles": list(JOB_ROLES.keys()),
    })


# ============================================================
#  Authentication & User Preferences
# ============================================================


@app.route("/api/auth/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    name = data.get("name", "")
    email = data.get("email", "")
    password = data.get("password", "")
    claim_session_id = data.get("claim_session_id", "")

    user, err = auth.register_user(name, email, password)
    if err:
        return jsonify({"error": err}), 400

    token = auth.start_user_session(user["id"])

    # Optionally attach an active guest analysis to the new user
    raw_guest = auth.extract_guest_token()
    if claim_session_id and raw_guest:
        db.claim_guest_analysis(claim_session_id, auth.hash_token(raw_guest), user["id"])

    resp = make_response(jsonify({"success": True, "user": user}), 201)
    return auth.set_auth_cookie(resp, token)


@app.route("/api/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "")
    password = data.get("password", "")
    claim_session_id = data.get("claim_session_id", "")

    user = auth.authenticate_user(email, password)
    if not user:
        return jsonify({"error": "Invalid email or password."}), 401

    token = auth.start_user_session(user["id"])

    raw_guest = auth.extract_guest_token()
    if claim_session_id and raw_guest:
        db.claim_guest_analysis(claim_session_id, auth.hash_token(raw_guest), user["id"])

    resp = make_response(jsonify({"success": True, "user": user}))
    return auth.set_auth_cookie(resp, token)


@app.route("/api/auth/logout", methods=["POST"])
def api_logout():
    token = auth.extract_auth_token()
    if token:
        db.delete_user_session(auth.hash_token(token))
    resp = make_response(jsonify({"success": True, "message": "Logged out successfully."}))
    return auth.clear_auth_cookie(resp)


@app.route("/api/auth/me", methods=["GET"])
def api_me():
    user = auth.get_current_user()
    if not user:
        return jsonify({"authenticated": False, "user": None})
    return jsonify({"authenticated": True, "user": user})


@app.route("/api/auth/preferences", methods=["PUT"])
@auth.login_required
def api_update_preferences():
    user = auth.get_current_user()
    data = request.get_json(silent=True) or {}
    prefs = user.get("preferences") or {}

    if "darkMode" in data:
        prefs["darkMode"] = bool(data["darkMode"])
    if "autoAnalysis" in data:
        prefs["autoAnalysis"] = bool(data["autoAnalysis"])
    if "emailNotif" in data:
        if bool(data["emailNotif"]) and not is_smtp_configured():
            return jsonify({
                "error": "Email notifications cannot be enabled because SMTP is not configured on this server."
            }), 400
        prefs["emailNotif"] = bool(data["emailNotif"])

    db.update_user_preferences(user["id"], prefs)
    return jsonify({"success": True, "preferences": prefs})


# ============================================================
#  Resume History (Authenticated Users)
# ============================================================


@app.route("/api/history", methods=["GET"])
@auth.login_required
def api_history():
    user = auth.get_current_user()
    items = db.list_user_analyses(user["id"], limit=50)
    return jsonify({"history": items})


@app.route("/api/history/<analysis_id>", methods=["DELETE"])
@auth.login_required
def api_delete_history(analysis_id):
    user = auth.get_current_user()
    deleted = db.delete_analysis_for_user(analysis_id, user["id"])
    if not deleted:
        return jsonify({"error": "Analysis not found or unauthorized."}), 404
    return jsonify({"success": True, "deleted_id": analysis_id})


@app.route("/api/history/claim", methods=["POST"])
@auth.login_required
def api_claim_history():
    user = auth.get_current_user()
    data = request.get_json(silent=True) or {}
    session_id = data.get("session_id", "")
    raw_guest = auth.extract_guest_token()
    if not session_id or not raw_guest:
        return jsonify({"error": "No guest session available to claim."}), 400
    claimed = db.claim_guest_analysis(session_id, auth.hash_token(raw_guest), user["id"])
    if not claimed:
        return jsonify({"error": "Unable to claim session (already owned or invalid token)."}), 400
    return jsonify({"success": True, "session_id": session_id})


# ============================================================
#  Resume Upload & JD Matching
# ============================================================


@app.route("/upload-resume", methods=["POST"])
def upload_resume():
    """
    Validate and parse an uploaded resume (PDF/DOCX), optionally compare against
    a job description (pasted text or uploaded JD file), persist analysis in DB,
    and set authorization cookies.
    """
    if "resume" not in request.files:
        return jsonify({"error": "Resume file is required."}), 400

    job_role = (request.form.get("jobRole") or "").strip()
    if not job_role:
        return jsonify({"error": "Target job role is required."}), 400
    if job_role not in JOB_ROLES:
        return jsonify({"error": f"Unsupported job role '{job_role}'."}), 400

    resume_file = request.files["resume"]
    try:
        safe_name, ext = validate_uploaded_file(
            resume_file,
            max_bytes=MAX_UPLOAD_BYTES,
            allowed_extensions=ALLOWED_RESUME_EXTENSIONS,
        )
    except ResumeValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    # Optional Job Description (pasted text or uploaded file)
    job_description = (request.form.get("jobDescription") or "").strip()
    jd_temp_path = None
    if not job_description and "jdFile" in request.files and request.files["jdFile"].filename:
        jd_file = request.files["jdFile"]
        try:
            safe_jd_name, _ = validate_uploaded_file(
                jd_file,
                max_bytes=2 * 1024 * 1024,
                allowed_extensions=ALLOWED_JD_EXTENSIONS,
            )
            jd_temp_path = os.path.join(UPLOAD_FOLDER, f"{uuid.uuid4().hex}_{safe_jd_name}")
            jd_file.save(jd_temp_path)
            job_description = extract_text_from_jd_file(jd_temp_path)
        except (ResumeValidationError, ResumeParseError) as exc:
            if jd_temp_path and os.path.exists(jd_temp_path):
                os.remove(jd_temp_path)
            return jsonify({"error": f"Job description file error: {exc}"}), 400

    file_path = os.path.join(UPLOAD_FOLDER, f"{uuid.uuid4().hex}_{safe_name}")
    resume_file.save(file_path)

    try:
        parsed_data = parse_resume(file_path, job_role)
        if not is_valid_resume_text(parsed_data.get("raw_text", "")):
            return jsonify({
                "error": (
                    "This file does not appear to contain resume content. "
                    "Please upload a valid resume (PDF or DOCX) with sections such as Education, Skills, or Experience."
                )
            }), 400

        analysis = run_full_analysis(parsed_data, job_description=job_description)

        user = auth.get_current_user()
        session_id = uuid.uuid4().hex
        raw_guest_token = None
        guest_token_hash = None

        if not user:
            raw_guest_token = auth.extract_guest_token() or auth.generate_token()
            guest_token_hash = auth.hash_token(raw_guest_token)

        storage_cfg = db.get_storage_config()
        created_at = db.save_analysis(
            analysis_id=session_id,
            filename=safe_name,
            file_type=ext.lstrip(".").upper(),
            job_role=job_role,
            result_dict=analysis,
            user_id=user["id"] if user else None,
            guest_token_hash=guest_token_hash,
        )

        if user:
            try_send_analysis_email(
                user,
                {
                    "filename": safe_name,
                    "job_role": job_role,
                    "ats_score": analysis["ats_score"],
                    "skills_match_percentage": analysis["skills_match_percentage"],
                },
            )

        payload = {
            "success": True,
            "session_id": session_id,
            "message": "Resume analyzed successfully",
            "ats_score": analysis["ats_score"],
            "has_job_description": bool(analysis["jd_match"].get("has_job_description")),
            "saved_to_history": bool(user),
            "storage_persistent": storage_cfg["persistent"],
        }
        if not storage_cfg["persistent"]:
            record_like = {
                "id": session_id,
                "filename": safe_name,
                "job_role": job_role,
                "created_at": created_at,
                "result": analysis,
            }
            payload["ephemeral_cache"] = {
                "/api/resume-summary": _build_resume_summary_payload(record_like),
                "/api/ats-analysis": _build_ats_analysis_payload(record_like),
                "/api/recommended-roles": analysis["recommended_role"],
                "/api/suggested-courses": {"courses": analysis["courses"]},
                "/api/learning-roadmap": analysis["learning_roadmap"],
                "/api/job-match": _build_job_match_payload(record_like),
            }

        resp = make_response(jsonify(payload))
        if raw_guest_token:
            auth.set_guest_cookie(resp, raw_guest_token)
        return resp

    except (ResumeValidationError, ResumeParseError) as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception:
        return jsonify({"error": "Failed to analyze resume due to a processing error."}), 500
    finally:
        for tmp in (file_path, jd_temp_path):
            if tmp:
                try:
                    os.remove(tmp)
                except OSError:
                    pass


def _build_job_match_payload(record):
    """Build JSON-serializable JD match payload from an analysis record."""
    result = record["result"]
    return {
        "session_id": record["id"],
        "job_role": record["job_role"],
        "filename": record["filename"],
        "jd_match": result.get("jd_match", {"has_job_description": False}),
        "improvement_suggestions": result.get("improvement_suggestions", {}),
    }


def _build_resume_summary_payload(record):
    """Build JSON-serializable resume summary payload from an analysis record."""
    session = record["result"]
    comparison = session["skill_comparison"]
    parsed = session["parsed_data"]
    return {
        "session_id": record["id"],
        "filename": record["filename"],
        "job_role": record["job_role"],
        "created_at": record["created_at"],
        "profile": comparison["profile"],
        "experience_level": comparison["experience_level"],
        "strengths": comparison["strengths"],
        "weaknesses": comparison["weaknesses"],
        "strengths_list": comparison.get("strengths_list", []),
        "weaknesses_list": comparison.get("weaknesses_list", []),
        "technical": comparison["technical"],
        "soft": comparison["soft"],
        "projects": comparison["projects"],
        "found_technical": parsed["found_technical"],
        "found_soft": parsed["found_soft"],
        "missing_technical": parsed["missing_technical"],
        "missing_soft": parsed["missing_soft"],
        "extra_skills": parsed.get("extra_skills", []),
        "sections_detected": parsed.get("sections_detected", []),
        "structure": parsed.get("structure", {}),
        "improvement_suggestions": session.get("improvement_suggestions", {}),
        "nlp_scores": session.get("nlp_scores", {}),
    }


def _build_ats_analysis_payload(record):
    """Build JSON-serializable ATS & NLP analysis payload from an analysis record."""
    session = record["result"]
    ats_score = session["ats_score"]
    if ats_score >= 75:
        match_label = "Strong Keyword Coverage"
    elif ats_score >= 50:
        match_label = "Moderate Keyword Coverage"
    else:
        match_label = "Low Keyword Coverage"

    return {
        "session_id": record["id"],
        "filename": record["filename"],
        "job_role": record["job_role"],
        "ats_score": ats_score,
        "skills_match_percentage": session.get("skills_match_percentage", ats_score),
        "match_label": match_label,
        "ats_disclaimer": session.get("ats_disclaimer", ""),
        "nlp_scores": session.get("nlp_scores", {}),
        "jd_match": session.get("jd_match", {"has_job_description": False}),
        "risk_assessment": session["risk_assessment"],
        "section_scores": session["section_scores"],
        "formatting_recommendations": session.get("formatting_recommendations", []),
        "strengths_list": session["skill_comparison"].get("strengths_list", []),
        "weaknesses_list": session["skill_comparison"].get("weaknesses_list", []),
        "keyword_density": session["keyword_density"],
        "missing_keywords": session["missing_keywords"],
        "role_matches": session["role_matches"],
        "simulator": session["simulator"],
        "improvement_suggestions": session.get("improvement_suggestions", {}),
        "ai_insight": session["ai_insight"],
    }


@app.route("/api/job-match", methods=["GET", "POST"])
def api_job_match():
    """
    GET: Return current JD match status for session_id.
    POST: Compare existing analyzed resume against a newly pasted/uploaded JD and persist results.
    """
    if request.method == "GET":
        session_id = request.args.get("session_id")
        record, err_resp = auth.get_authorized_analysis(session_id)
        if err_resp:
            return err_resp
        return jsonify(_build_job_match_payload(record))

    # POST: run JD comparison on stored resume
    if request.content_type and "multipart/form-data" in request.content_type:
        session_id = (request.form.get("session_id") or "").strip()
        jd_text = (request.form.get("jobDescription") or "").strip()
    else:
        body = request.get_json(silent=True) or {}
        session_id = (body.get("session_id") or "").strip()
        jd_text = (body.get("jobDescription") or "").strip()

    record, err_resp = auth.get_authorized_analysis(session_id)
    if err_resp:
        return err_resp

    jd_temp_path = None
    if not jd_text and "jdFile" in request.files and request.files["jdFile"].filename:
        jd_file = request.files["jdFile"]
        try:
            safe_jd_name, _ = validate_uploaded_file(
                jd_file,
                max_bytes=2 * 1024 * 1024,
                allowed_extensions=ALLOWED_JD_EXTENSIONS,
            )
            jd_temp_path = os.path.join(UPLOAD_FOLDER, f"{uuid.uuid4().hex}_{safe_jd_name}")
            jd_file.save(jd_temp_path)
            jd_text = extract_text_from_jd_file(jd_temp_path)
        except (ResumeValidationError, ResumeParseError) as exc:
            return jsonify({"error": f"Job description file error: {exc}"}), 400
        finally:
            if jd_temp_path:
                try:
                    os.remove(jd_temp_path)
                except OSError:
                    pass

    if len(jd_text) < 20:
        return jsonify({"error": "Please provide a job description (at least 20 characters)."}), 400

    result = record["result"]
    parsed_data = result["parsed_data"]

    jd_match = match_resume_to_jd(parsed_data, jd_text)
    jd_missing = jd_match.get("missing_skills", [])

    result["jd_match"] = jd_match
    result["learning_roadmap"] = compute_learning_roadmap(parsed_data, jd_missing_skills=jd_missing)
    result["courses"] = get_recommended_courses(parsed_data, jd_missing_skills=jd_missing)
    result["improvement_suggestions"] = generate_improvement_suggestions(parsed_data, jd_match=jd_match)
    result["ai_insight"] = generate_ai_insight(
        parsed_data, result["ats_score"], result.get("nlp_scores", {}), jd_match
    )

    db.update_analysis_result(session_id, result)

    return jsonify({
        "success": True,
        "session_id": session_id,
        "jd_match": jd_match,
        "improvement_suggestions": result["improvement_suggestions"],
    })


# ============================================================
#  Authorized Analysis Endpoints
# ============================================================


@app.route("/api/resume-summary")
def api_resume_summary():
    """Return resume summary, skill breakdown, and section diagnostics."""
    record, err_resp = auth.get_authorized_analysis(request.args.get("session_id"))
    if err_resp:
        return err_resp
    return jsonify(_build_resume_summary_payload(record))


@app.route("/api/ats-analysis")
def api_ats_analysis():
    """Return ATS estimate, NLP scores, section scores, formatting advice, and JD match."""
    record, err_resp = auth.get_authorized_analysis(request.args.get("session_id"))
    if err_resp:
        return err_resp
    return jsonify(_build_ats_analysis_payload(record))


@app.route("/api/recommended-roles")
def api_recommended_roles():
    """Return recommended job roles with match explanations and clearly labeled sample data."""
    record, err_resp = auth.get_authorized_analysis(request.args.get("session_id"))
    if err_resp:
        return err_resp
    return jsonify(record["result"]["recommended_role"])


@app.route("/api/suggested-courses")
def api_suggested_courses():
    """Return suggested courses based on skill and JD gaps."""
    record, err_resp = auth.get_authorized_analysis(request.args.get("session_id"))
    if err_resp:
        return err_resp
    return jsonify({"courses": record["result"]["courses"]})


@app.route("/api/learning-roadmap")
def api_learning_roadmap():
    """Return the Beginner / Intermediate / Advanced personalized learning roadmap."""
    record, err_resp = auth.get_authorized_analysis(request.args.get("session_id"))
    if err_resp:
        return err_resp
    return jsonify(record["result"]["learning_roadmap"])


@app.route("/api/report/pdf")
def api_report_pdf():
    """Generate and download a professional PDF analysis report."""
    record, err_resp = auth.get_authorized_analysis(request.args.get("session_id"))
    if err_resp:
        return err_resp

    pdf_buffer = generate_analysis_pdf(record)
    base_name = os.path.splitext(record.get("filename") or "resume")[0]
    download_name = f"Skills_Check_Report_{base_name}.pdf"

    return send_file(
        pdf_buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=download_name,
    )


# ============================================================
#  Run Server
# ============================================================

if __name__ == "__main__":
    ensure_db()
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_ENV") != "production"
    app.run(debug=debug, host="0.0.0.0", port=port)
