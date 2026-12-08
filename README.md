# Skills Check — AI-Powered Resume Analyzer & Career Recommendation System

Skills Check is a full-stack web application that parses PDF and DOCX resumes, analyzes ATS keyword coverage and section structure, computes TF-IDF and semantic similarity against target roles and job descriptions, generates actionable improvement recommendations, builds a personalized 3-stage learning roadmap, and exports downloadable PDF reports.

---

## 1. Project Overview

Modern job applications are frequently screened by Applicant Tracking Systems (ATS) and technical recruiters before an interview takes place. **Skills Check** helps candidates evaluate how closely their resume aligns with target engineering/data roles or specific job postings, identify missing skills, and follow a structured upskilling roadmap.

---

## 2. Problem Statement

Candidates often face two challenges when applying for technical roles:
1. **Opaque resume-to-job gaps:** It is difficult to see which required skills, terminology, or resume sections are weak or missing for a target role or specific job description.
2. **Unstructured learning paths:** Generic course lists do not prioritize which skills to learn first (Beginner -> Intermediate -> Advanced) based on an individual's actual resume gaps.

---

## 3. Objectives

- Extract text, sections (`Summary`, `Skills`, `Experience`, `Projects`, `Education`, `Certifications`), and skills accurately from text-based **PDF** and **DOCX** resumes (including table-formatted DOCX resumes).
- Quantify resume-role and resume-JD alignment using **Keyword Coverage**, **TF-IDF Cosine Similarity**, and **Semantic Similarity** (clearly separated and explained).
- Protect user data and uploaded resumes with strict validation, secure authentication, persistent database storage, and authorization checks.
- Provide downloadable PDF reports, persistent analysis history, and honest, actionable improvement guidance.

---

## 4. Key Features

- **Secure Resume Upload & Parsing:** Validates extension, MIME type, file signature (magic bytes), and size limits (`PDF` & `DOCX`). Gracefully handles empty, corrupted, encrypted, and image-only/scanned PDFs (without falsely claiming OCR).
- **NLP & ML Resume Analysis:** Context-aware skill and alias detection, n-gram TF-IDF term weighting, TF-IDF cosine similarity, and semantic similarity (`SentenceTransformer` / HuggingFace Inference API with built-in Synonym-Expanded TF-IDF + TruncatedSVD LSA fallback).
- **Resume vs Job Description Matcher:** Paste a job posting or upload a `.txt`/`.pdf`/`.docx` JD to inspect Skill Coverage %, TF-IDF Similarity %, Semantic Similarity %, matched/missing skills, and tailored improvement tips.
- **Upgraded ATS Analysis Dashboard:** Estimated ATS keyword coverage score (with explicit commercial ATS disclaimer), section-by-section scores, formatting recommendations, keyword density, role fit comparison, and score simulator.
- **Downloadable PDF Report:** Generates a multi-section executive PDF report on the fly via ReportLab.
- **User Authentication & History:** Registration, login, logout (`werkzeug.security` password hashing + HTTP-only session cookies), and persistent analysis history (view, reopen, export PDF, delete).
- **Personalized Learning Roadmap & Courses:** Categorizes gaps into **Stage 1: Beginner**, **Stage 2: Intermediate**, and **Stage 3: Advanced** with curated courses and documentation links.
- **Honest Job Role Recommendations:** Explains why each role matches and clearly separates static sample role profiles from live job board search links.

---

## 5. Technology Stack

- **Backend:** Python 3, Flask, Flask-CORS, Gunicorn
- **Resume Parsing & PDF Export:** `pypdf`, `python-docx`, `reportlab`
- **NLP / ML:** `scikit-learn` (`TfidfVectorizer`, `TruncatedSVD`, `cosine_similarity`), `numpy`, optional `sentence-transformers` or Hugging Face Inference API, optional OpenAI / Gemini API via environment variables
- **Database & Persistence:** PostgreSQL (Supabase / Neon / RDS via `pg8000`) with automatic SQLite fallback for local development and testing
- **Authentication & Security:** `werkzeug.security` password hashing, SHA-256 hashed DB-backed session tokens, HTTP-only `SameSite=Lax` cookies, restricted CORS, `secure_filename`
- **Frontend:** Vanilla HTML5, CSS3 (Dark & Light themes, responsive mobile navigation), JavaScript (Fetch API)
- **Testing & Deployment:** `pytest`, Vercel Serverless (`api/index.py`, `vercel.json`)

---

## 6. System Architecture

```mermaid
flowchart LR
    U["Browser UI (public/)"] -->|"HTTPS / Cookies"| V["Vercel / Flask Router"]
    V -->|"Static Assets"| U
    V -->|"/upload-resume, /api/*"| API["Flask Backend (backend/app.py)"]
    API --> AUTH["Auth & Ownership Guard (backend/auth.py)"]
    API --> PARSER["Resume Parser (backend/resume_parser.py)"]
    PARSER --> NLP["NLP & ML Engine (backend/nlp_engine.py)"]
    NLP --> ANALYZER["Analysis & Roadmap Engine (backend/analyzer.py)"]
    ANALYZER --> PDF["PDF Report Generator (backend/report_generator.py)"]
    API --> DB[("PostgreSQL / Supabase or SQLite (backend/db.py)")]
    NLP -.->|"Optional Env Key"| EXT["HF Inference / OpenAI / Gemini API"]
```

---

## 7. Application Workflow

1. **Upload & Configure (`page.html`):** User selects a PDF/DOCX resume, chooses a target job role, and optionally pastes or uploads a job description.
2. **Validation & Extraction:** Backend verifies file size, extension, MIME, and magic bytes, extracts text (paragraphs + DOCX tables), and detects resume sections and experience signals.
3. **NLP & Scoring Pipeline:** Computes ATS keyword coverage, role skill coverage, TF-IDF cosine similarity, semantic similarity, formatting diagnostics, improvement suggestions, course picks, and 3-stage roadmap.
4. **Persistence & Authorization:** Stores results in PostgreSQL/SQLite tied to the authenticated `user_id` (or a protected guest session token).
5. **Explore, Match & Export:** User explores `Resume Summary`, `ATS Analysis`, `JD Matcher`, `Recommended Role`, `Suggested Courses`, `Learning Roadmap`, `History`, and downloads the PDF report.

---

## 8. AI/ML Algorithms Used

| Metric / Capability | Algorithm / Implementation | Notes |
| --- | --- | --- |
| **Keyword Coverage (ATS Est.)** | Boundary-aware regex + alias dictionary (`SKILL_ALIASES`) + section context | Transparent estimate, not a commercial ATS guarantee |
| **Textual Similarity** | `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)` + Cosine Similarity | Measures exact & phrase-level overlap between resume and JD/role |
| **Semantic Similarity (Primary)** | Optional `SentenceTransformer` (`all-MiniLM-L6-v2`) or Hugging Face Inference API | Enabled via `ENABLE_LOCAL_SEMANTIC_MODEL=true` or `HF_API_TOKEN` |
| **Semantic Similarity (Fallback)** | Synonym-Expanded TF-IDF + `TruncatedSVD` (Latent Semantic Analysis) | Zero-download serverless fallback; UI always states exact method used |
| **Improvement Suggestions** | Section/metric/action-verb NLP heuristics + optional OpenAI/Gemini API | Deterministic baseline works 100% offline without external keys |

---

## 9. Installation Instructions

```bash
# 1. Clone the repository
git clone https://github.com/manikantadodda19-commits/skills-check.git
cd skills-check

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

# 3. Install dependencies
python -m pip install -r requirements-dev.txt
```

---

## 10. Environment Setup

Copy `.env.example` to `.env` and configure values for your environment:

```bash
cp .env.example .env
```

Key environment variables (never commit `.env` or real secrets):
- `SECRET_KEY`: Random secret string for Flask configuration.
- `CORS_ORIGINS`: Comma-separated allowed origins (e.g. `http://localhost:5000,https://your-app.vercel.app`).
- `DATABASE_URL`: PostgreSQL / Supabase connection string (`postgresql://...`). Leave unset locally to use `instance/skills_check.db`.
- `MAX_UPLOAD_SIZE_MB`: Maximum upload size in MB (default `5`).
- `HF_API_TOKEN` / `OPENAI_API_KEY` / `GEMINI_API_KEY`: Optional external AI enhancement tokens.
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`: Optional SMTP credentials to enable Email Notifications in Settings.

---

## 11. Database Setup

Schema migrations live in `backend/migrations/001_init.sql` (`users`, `user_sessions`, `analyses`, `schema_migrations`) and run automatically and idempotently on application startup via `db.init_db()`.

- **Local Development:** Uses SQLite (`instance/skills_check.db`) automatically when `DATABASE_URL` is unset.
- **Production / Serverless (Supabase / PostgreSQL):** Set `DATABASE_URL` (with `?sslmode=require` for Supabase) in your hosting environment variables. Local filesystem storage is never relied upon for persistent user data in production.

---

## 12. API Documentation

| Method | Endpoint | Auth / Access | Description |
| --- | --- | --- | --- |
| `GET` | `/api/health` | Public | Health check, storage backend status, capability flags |
| `POST` | `/api/auth/register` | Public | Register user (`name`, `email`, `password`, optional `claim_session_id`) |
| `POST` | `/api/auth/login` | Public | Authenticate user and set HTTP-only session cookie |
| `POST` | `/api/auth/logout` | Cookie / Bearer | Revoke session token and clear cookie |
| `GET` | `/api/auth/me` | Optional | Return current authenticated user profile |
| `PUT` | `/api/auth/preferences` | Authenticated | Persist user settings (`darkMode`, `autoAnalysis`, `emailNotif`) |
| `POST` | `/upload-resume` | Public / Auth | Multipart upload (`resume`, `jobRole`, optional `jobDescription` / `jdFile`) |
| `GET` / `POST` | `/api/job-match` | Owner / Guest Token | Get or compute JD comparison for `session_id` |
| `GET` | `/api/resume-summary` | Owner / Guest Token | Skill comparison, sections, structure metrics, suggestions |
| `GET` | `/api/ats-analysis` | Owner / Guest Token | ATS estimate, NLP scores, section scores, formatting, simulator |
| `GET` | `/api/recommended-roles` | Owner / Guest Token | Best-fit role, reasons, cross-role table, sample profiles |
| `GET` | `/api/suggested-courses` | Owner / Guest Token | Prioritized courses and documentation links |
| `GET` | `/api/learning-roadmap` | Owner / Guest Token | Beginner, Intermediate, and Advanced roadmap stages |
| `GET` | `/api/report/pdf` | Owner / Guest Token | Downloadable PDF analysis report |
| `GET` | `/api/history` | Authenticated | List user's saved resume analyses |
| `DELETE` | `/api/history/<id>` | Authenticated | Delete an analysis owned by the user |
| `POST` | `/api/history/claim` | Authenticated | Attach current guest session analysis to user history |

---

## 13. Screenshots

Run the application locally (`python backend/app.py`) and visit `http://localhost:5000`:
- **Resume Upload & Optional JD Input:** `public/page.html`
- **Skill Analysis Dashboard:** `public/page3.html`
- **ATS & NLP Analysis:** `public/ats-analysis.html`
- **Job Description Matcher:** `public/job-match.html`
- **Learning Roadmap (Beginner / Intermediate / Advanced):** `public/learning-roadmap.html`
- **Analysis History & Auth:** `public/history.html`, `public/auth.html`

---

## 14. Automated Tests

Run the full `pytest` suite covering PDF/DOCX extraction, upload security validation, TF-IDF & semantic JD matching, auth/authorization, history CRUD, and PDF export:

```bash
python -m pytest -v
```

---

## 15. Deployment Instructions (Vercel)

1. Push the repository to GitHub (ensure `.env` and personal resumes are never committed).
2. Import the project in **Vercel**.
3. Configure Environment Variables in Vercel Project Settings:
   - `FLASK_ENV=production`
   - `SECRET_KEY=<long-random-secret>`
   - `DATABASE_URL=<supabase-or-postgres-connection-string>`
   - `CORS_ORIGINS=https://your-project.vercel.app`
   - Optional: `HF_API_TOKEN`, `OPENAI_API_KEY` or `GEMINI_API_KEY`
4. Vercel routes `/upload-resume` and `/api/*` via `api/index.py` and serves static assets from `public/` per `vercel.json`.

> **Note on Serverless ML Constraints:** Full PyTorch + `sentence-transformers` exceeds Vercel's 250 MB serverless bundle limit. By default, Skills Check runs its lightweight `scikit-learn` TF-IDF + LSA semantic fallback on Vercel, and optionally upgrades to `all-MiniLM-L6-v2` via `HF_API_TOKEN` (zero bundle overhead) or local `SentenceTransformer` when self-hosted.

---

## 16. Future Enhancements

- Optional OCR microservice integration (e.g., Tesseract / Document AI) for scanned image-only PDFs.
- Side-by-side multi-version resume diffing across historical uploads.
- Interactive live job board API integration (e.g., Adzuna / Greenhouse public feeds) with explicit source attribution.
