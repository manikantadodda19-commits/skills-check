"""
Database & Persistent Storage Layer — Supports PostgreSQL (Supabase/Neon/RDS)
via DATABASE_URL and SQLite for local development and automated testing.
"""

import json
import os
import sqlite3
import ssl
import tempfile
import urllib.parse
from contextlib import contextmanager
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))
MIGRATIONS_DIR = os.path.join(BASE_DIR, "migrations")


def utc_now_iso():
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def get_storage_config():
    """Determine active database backend and connection target."""
    database_url = (os.environ.get("DATABASE_URL") or "").strip()
    if database_url.startswith("postgres://"):
        database_url = "postgresql://" + database_url[len("postgres://"):]

    if database_url.startswith("postgresql://"):
        return {"backend": "postgresql", "url": database_url, "persistent": True}

    custom_sqlite = (os.environ.get("SQLITE_DB_PATH") or "").strip()
    if custom_sqlite:
        return {"backend": "sqlite", "path": custom_sqlite, "persistent": True}

    if os.environ.get("VERCEL"):
        # Vercel /tmp is ephemeral across cold starts; DATABASE_URL should be set in production.
        return {
            "backend": "sqlite",
            "path": os.path.join(tempfile.gettempdir(), "skills_check.db"),
            "persistent": False,
        }

    instance_dir = os.path.join(PROJECT_ROOT, "instance")
    os.makedirs(instance_dir, exist_ok=True)
    return {
        "backend": "sqlite",
        "path": os.path.join(instance_dir, "skills_check.db"),
        "persistent": True,
    }


def _connect_pg8000(database_url):
    """Connect to PostgreSQL using pg8000.dbapi."""
    import pg8000.dbapi

    parsed = urllib.parse.urlparse(database_url)
    query = urllib.parse.parse_qs(parsed.query)
    sslmode = (query.get("sslmode", [""])[0] or "").lower()

    ssl_context = None
    hostname = parsed.hostname or "localhost"
    if sslmode == "disable":
        ssl_context = None
    elif sslmode in ("verify-ca", "verify-full"):
        ssl_context = ssl.create_default_context()
    elif sslmode == "require" or hostname not in ("localhost", "127.0.0.1", "::1"):
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE

    return pg8000.dbapi.connect(
        user=urllib.parse.unquote(parsed.username or ""),
        password=urllib.parse.unquote(parsed.password or ""),
        host=parsed.hostname or "localhost",
        port=parsed.port or 5432,
        database=(parsed.path or "/postgres").lstrip("/"),
        ssl_context=ssl_context,
    )


def _adapt_sql(sql, backend):
    """Convert SQLite-style '?' placeholders to PostgreSQL '%s' placeholders."""
    if backend == "postgresql":
        return sql.replace("?", "%s")
    return sql


@contextmanager
def get_connection():
    """Yield a database connection and commit/rollback cleanly."""
    cfg = get_storage_config()
    backend = cfg["backend"]

    if backend == "postgresql":
        conn = _connect_pg8000(cfg["url"])
    else:
        db_dir = os.path.dirname(os.path.abspath(cfg["path"]))
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        conn = sqlite3.connect(cfg["path"], timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn, backend
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        conn.close()


def _fetchall_dicts(cursor, backend):
    """Convert DBAPI cursor rows to list of dicts."""
    rows = cursor.fetchall()
    if not rows:
        return []
    if backend == "sqlite":
        return [dict(r) for r in rows]
    columns = [desc[0] for desc in cursor.description]
    return [dict(zip(columns, row)) for row in rows]


def _fetchone_dict(cursor, backend):
    """Convert single DBAPI cursor row to dict or None."""
    row = cursor.fetchone()
    if row is None:
        return None
    if backend == "sqlite":
        return dict(row)
    columns = [desc[0] for desc in cursor.description]
    return dict(zip(columns, row))


def init_db():
    """Run SQL migrations idempotently to ensure schema exists."""
    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL
            )
            """
        )

        cur.execute("SELECT version FROM schema_migrations")
        applied = {row[0] for row in cur.fetchall()}

        if os.path.isdir(MIGRATIONS_DIR):
            migration_files = sorted(
                f for f in os.listdir(MIGRATIONS_DIR) if f.endswith(".sql")
            )
            for filename in migration_files:
                if filename in applied:
                    continue
                path = os.path.join(MIGRATIONS_DIR, filename)
                with open(path, "r", encoding="utf-8") as fh:
                    sql_script = fh.read()
                for stmt in [s.strip() for s in sql_script.split(";") if s.strip()]:
                    cur.execute(stmt)
                if backend == "postgresql":
                    cur.execute(
                        "INSERT INTO schema_migrations (version, applied_at) VALUES (%s, %s) ON CONFLICT (version) DO NOTHING",
                        (filename, utc_now_iso()),
                    )
                else:
                    cur.execute(
                        "INSERT OR IGNORE INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                        (filename, utc_now_iso()),
                    )


# ============================================================
#  User & Session Operations
# ============================================================


def create_user(user_id, name, email, password_hash, preferences=None):
    """Insert a new user record."""
    prefs_json = json.dumps(preferences or {})
    now = utc_now_iso()
    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                INSERT INTO users (id, name, email, password_hash, preferences_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                backend,
            ),
            (user_id, name, email.lower().strip(), password_hash, prefs_json, now),
        )
    return {
        "id": user_id,
        "name": name,
        "email": email.lower().strip(),
        "preferences": preferences or {},
        "created_at": now,
    }


def get_user_by_email(email):
    """Fetch a user row by normalized email."""
    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            _adapt_sql("SELECT * FROM users WHERE email = ?", backend),
            (email.lower().strip(),),
        )
        return _fetchone_dict(cur, backend)


def get_user_by_id(user_id):
    """Fetch a user row by ID."""
    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            _adapt_sql("SELECT * FROM users WHERE id = ?", backend),
            (user_id,),
        )
        return _fetchone_dict(cur, backend)


def update_user_preferences(user_id, preferences):
    """Persist user preferences JSON."""
    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            _adapt_sql("UPDATE users SET preferences_json = ? WHERE id = ?", backend),
            (json.dumps(preferences), user_id),
        )


def create_user_session(token_hash, user_id, expires_at_iso):
    """Store a hashed authentication session token in DB."""
    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                INSERT INTO user_sessions (token_hash, user_id, expires_at, created_at)
                VALUES (?, ?, ?, ?)
                """,
                backend,
            ),
            (token_hash, user_id, expires_at_iso, utc_now_iso()),
        )


def get_user_by_session_token(token_hash):
    """Look up an active, non-expired user session."""
    now = utc_now_iso()
    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                SELECT u.id, u.name, u.email, u.preferences_json, u.created_at, s.expires_at
                FROM user_sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.token_hash = ? AND s.expires_at > ?
                """,
                backend,
            ),
            (token_hash, now),
        )
        row = _fetchone_dict(cur, backend)
        if not row:
            return None
        row["preferences"] = json.loads(row.pop("preferences_json") or "{}")
        return row


def delete_user_session(token_hash):
    """Revoke a session token on logout."""
    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            _adapt_sql("DELETE FROM user_sessions WHERE token_hash = ?", backend),
            (token_hash,),
        )


# ============================================================
#  Analysis Persistence Operations
# ============================================================


def save_analysis(
    analysis_id,
    filename,
    file_type,
    job_role,
    result_dict,
    user_id=None,
    guest_token_hash=None,
):
    """Persist a completed resume analysis."""
    now = utc_now_iso()
    jd_match = result_dict.get("jd_match") or {}
    has_jd = 1 if jd_match.get("has_job_description") else 0
    ats_score = int(result_dict.get("ats_score", 0))
    jd_score = jd_match.get("overall_match_score")
    semantic_score = jd_match.get("semantic_similarity")

    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                INSERT INTO analyses (
                    id, user_id, guest_token_hash, filename, file_type, job_role,
                    has_job_description, ats_score, jd_match_score, semantic_score,
                    result_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                backend,
            ),
            (
                analysis_id,
                user_id,
                guest_token_hash,
                filename,
                file_type,
                job_role,
                has_jd,
                ats_score,
                int(jd_score) if jd_score is not None else None,
                int(semantic_score) if semantic_score is not None else None,
                json.dumps(result_dict),
                now,
            ),
        )
    return now


def get_analysis_by_id(analysis_id):
    """Fetch a stored analysis record including parsed result JSON."""
    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            _adapt_sql("SELECT * FROM analyses WHERE id = ?", backend),
            (analysis_id,),
        )
        row = _fetchone_dict(cur, backend)
        if not row:
            return None
        row["result"] = json.loads(row.pop("result_json"))
        return row


def update_analysis_result(analysis_id, result_dict):
    """Update an existing analysis record (e.g. after running JD comparison)."""
    jd_match = result_dict.get("jd_match") or {}
    has_jd = 1 if jd_match.get("has_job_description") else 0
    jd_score = jd_match.get("overall_match_score")
    semantic_score = jd_match.get("semantic_similarity")

    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                UPDATE analyses
                SET has_job_description = ?, jd_match_score = ?, semantic_score = ?, result_json = ?
                WHERE id = ?
                """,
                backend,
            ),
            (
                has_jd,
                int(jd_score) if jd_score is not None else None,
                int(semantic_score) if semantic_score is not None else None,
                json.dumps(result_dict),
                analysis_id,
            ),
        )


def list_user_analyses(user_id, limit=50):
    """Return summary history items for an authenticated user (newest first)."""
    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                SELECT id, filename, file_type, job_role, has_job_description,
                       ats_score, jd_match_score, semantic_score, created_at
                FROM analyses
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                backend,
            ),
            (user_id, int(limit)),
        )
        return _fetchall_dicts(cur, backend)


def delete_analysis_for_user(analysis_id, user_id):
    """Delete an analysis owned by user_id. Returns True if a row was deleted."""
    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                "DELETE FROM analyses WHERE id = ? AND user_id = ?",
                backend,
            ),
            (analysis_id, user_id),
        )
        return cur.rowcount > 0


def claim_guest_analysis(analysis_id, guest_token_hash, user_id):
    """Attach an anonymous guest analysis to an authenticated user if token matches."""
    if not analysis_id or not guest_token_hash or not user_id:
        return False
    with get_connection() as (conn, backend):
        cur = conn.cursor()
        cur.execute(
            _adapt_sql(
                """
                UPDATE analyses
                SET user_id = ?, guest_token_hash = NULL
                WHERE id = ? AND user_id IS NULL AND guest_token_hash = ?
                """,
                backend,
            ),
            (user_id, analysis_id, guest_token_hash),
        )
        return cur.rowcount > 0
