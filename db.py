"""Shared CockroachDB database layer, schema migrations, TTL cache, and CRUD helpers."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import secrets
import threading
import time
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

logger = logging.getLogger(__name__)

DEFAULT_DATABASE_URL = "postgresql://root@localhost:26257/portfolio?sslmode=disable"
BASE_DIR = Path(__file__).resolve().parent
SEED_CERTIFICATES_PATH = BASE_DIR / "seed_certificates.json"
CACHE_TTL_SECONDS = int(os.environ.get("CACHE_TTL_SECONDS", "300"))

_pool: ConnectionPool | None = None
_cache_lock = threading.Lock()
_cache: dict[str, tuple[float, Any]] = {}


def get_database_url() -> str:
    """Return the CockroachDB URL, adding sslrootcert for verify-full if needed."""
    raw = os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL).strip()
    parsed = urlparse(raw)
    params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if params.get("sslmode") == "verify-full" and "sslrootcert" not in params:
        system_ca = "/etc/ssl/certs/ca-certificates.crt"
        params["sslrootcert"] = system_ca if Path(system_ca).exists() else "system"
        parsed = parsed._replace(query=urlencode(params))
        return urlunparse(parsed)
    return raw


def _admin_url_and_db_name(database_url: str) -> tuple[str, str]:
    """Return (url_pointing_to_defaultdb, target_db_name) for database creation."""
    parsed = urlparse(database_url)
    db_name = parsed.path.lstrip("/") or "portfolio"
    admin_parsed = parsed._replace(path="/defaultdb")
    return urlunparse(admin_parsed), db_name


def wait_for_db(max_attempts: int = 20, delay_seconds: float = 1.5) -> None:
    """Wait until CockroachDB accepts connections and ensure target DB exists."""
    database_url = get_database_url()
    admin_url, db_name = _admin_url_and_db_name(database_url)
    if not db_name.replace("_", "").isalnum():
        raise ValueError(f"Unsafe database name: {db_name!r}")

    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            try:
                with psycopg.connect(admin_url, autocommit=True, connect_timeout=8) as conn:
                    conn.execute(f"CREATE DATABASE IF NOT EXISTS {db_name}")
            except Exception as admin_exc:
                # Managed clusters may restrict defaultdb; try target DB directly
                logger.debug("Admin DB check skipped/failed (%s); trying target DB directly.", admin_exc)
            with psycopg.connect(database_url, autocommit=True, connect_timeout=8) as conn:
                conn.execute("SELECT 1")
            return
        except Exception as exc:  # pragma: no cover - startup retry
            last_error = exc
            logger.info("Waiting for CockroachDB (attempt %d/%d): %s", attempt, max_attempts, exc)
            time.sleep(delay_seconds)

    raise RuntimeError(f"Could not connect to CockroachDB after {max_attempts} attempts: {last_error}")


def get_pool() -> ConnectionPool:
    """Return a lazily initialized thread-safe connection pool."""
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            conninfo=get_database_url(),
            min_size=1,
            max_size=10,
            kwargs={"row_factory": dict_row, "autocommit": False},
        )
    return _pool


def close_pool() -> None:
    """Close the global connection pool if open."""
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


# ---------------------------------------------------------------------------
# In-memory TTL cache
# ---------------------------------------------------------------------------

def _cache_get(key: str) -> Any | None:
    now = time.monotonic()
    with _cache_lock:
        entry = _cache.get(key)
        if not entry:
            return None
        expires_at, value = entry
        if now >= expires_at:
            _cache.pop(key, None)
            return None
        return value


def _cache_set(key: str, value: Any, ttl: int = CACHE_TTL_SECONDS) -> None:
    with _cache_lock:
        _cache[key] = (time.monotonic() + ttl, value)


def invalidate_cache(prefix: str | None = None) -> None:
    """Clear all cached entries or entries matching a prefix."""
    with _cache_lock:
        if prefix is None:
            _cache.clear()
        else:
            for k in list(_cache.keys()):
                if k.startswith(prefix):
                    _cache.pop(k, None)


# ---------------------------------------------------------------------------
# Schema & Migrations
# ---------------------------------------------------------------------------

SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS profile (
        id INT8 PRIMARY KEY DEFAULT 1,
        full_name STRING NOT NULL,
        headline STRING NOT NULL,
        bio STRING NOT NULL,
        core_strengths STRING NOT NULL DEFAULT '',
        location STRING NOT NULL DEFAULT '',
        email STRING NOT NULL DEFAULT '',
        phone STRING NOT NULL DEFAULT '',
        linkedin_url STRING NOT NULL DEFAULT '',
        github_url STRING NOT NULL DEFAULT '',
        vision STRING NOT NULL DEFAULT '',
        host_label STRING NOT NULL DEFAULT 'mainframe.shivesh.dev',
        role_banner STRING NOT NULL DEFAULT '',
        credentials_banner STRING NOT NULL DEFAULT '',
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS education (
        id SERIAL PRIMARY KEY,
        degree STRING NOT NULL,
        institution STRING NOT NULL,
        period STRING NOT NULL DEFAULT '',
        cgpa_or_grade STRING NOT NULL DEFAULT '',
        details STRING NOT NULL DEFAULT '',
        sort_order INT8 NOT NULL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS experience (
        id SERIAL PRIMARY KEY,
        role STRING NOT NULL,
        company STRING NOT NULL,
        period_location STRING NOT NULL DEFAULT '',
        highlights JSONB NOT NULL DEFAULT '[]'::jsonb,
        sort_order INT8 NOT NULL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS projects (
        id SERIAL PRIMARY KEY,
        title STRING NOT NULL,
        description STRING NOT NULL,
        objective STRING NOT NULL DEFAULT '',
        skills STRING NOT NULL DEFAULT '',
        repo_url STRING NOT NULL DEFAULT '',
        demo_url STRING NOT NULL DEFAULT '',
        category STRING NOT NULL DEFAULT '',
        period STRING NOT NULL DEFAULT '',
        highlights JSONB NOT NULL DEFAULT '[]'::jsonb,
        source STRING NOT NULL DEFAULT 'manual',
        sort_order INT8 NOT NULL DEFAULT 0,
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS skills (
        id SERIAL PRIMARY KEY,
        category STRING NOT NULL,
        tools STRING NOT NULL,
        sort_order INT8 NOT NULL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS certificates (
        id SERIAL PRIMARY KEY,
        title STRING NOT NULL,
        issuer STRING NOT NULL,
        date_issued STRING NOT NULL DEFAULT '',
        expiry_date STRING NOT NULL DEFAULT '',
        credential_id STRING NOT NULL DEFAULT '',
        credential_url STRING NOT NULL DEFAULT '',
        skills STRING NOT NULL DEFAULT '',
        description STRING NOT NULL DEFAULT '',
        sort_order INT8 NOT NULL DEFAULT 0,
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS messages (
        id SERIAL PRIMARY KEY,
        name STRING NOT NULL,
        email STRING NOT NULL,
        message STRING NOT NULL,
        email_sent BOOL NOT NULL DEFAULT false,
        email_error STRING NOT NULL DEFAULT '',
        created_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS mcp_auth_tokens (
        id SERIAL PRIMARY KEY,
        label STRING NOT NULL,
        token_hash STRING NOT NULL UNIQUE,
        is_active BOOL NOT NULL DEFAULT true,
        expires_at TIMESTAMPTZ,
        created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        last_used_at TIMESTAMPTZ
    )
    """,
    # Idempotent column upgrades for pre-existing tables
    "ALTER TABLE projects ADD COLUMN IF NOT EXISTS objective STRING NOT NULL DEFAULT ''",
    "ALTER TABLE projects ADD COLUMN IF NOT EXISTS category STRING NOT NULL DEFAULT ''",
    "ALTER TABLE projects ADD COLUMN IF NOT EXISTS period STRING NOT NULL DEFAULT ''",
    "ALTER TABLE projects ADD COLUMN IF NOT EXISTS highlights JSONB NOT NULL DEFAULT '[]'::jsonb",
    "ALTER TABLE projects ADD COLUMN IF NOT EXISTS source STRING NOT NULL DEFAULT 'manual'",
    "ALTER TABLE projects ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT now()",
    "ALTER TABLE certificates ADD COLUMN IF NOT EXISTS expiry_date STRING NOT NULL DEFAULT ''",
    "ALTER TABLE certificates ADD COLUMN IF NOT EXISTS credential_url STRING NOT NULL DEFAULT ''",
    "ALTER TABLE certificates ADD COLUMN IF NOT EXISTS description STRING NOT NULL DEFAULT ''",
    "ALTER TABLE certificates ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT now()",
    "ALTER TABLE messages ADD COLUMN IF NOT EXISTS email_sent BOOL NOT NULL DEFAULT false",
    "ALTER TABLE messages ADD COLUMN IF NOT EXISTS email_error STRING NOT NULL DEFAULT ''",
    "ALTER TABLE mcp_auth_tokens ADD COLUMN IF NOT EXISTS one_time BOOL NOT NULL DEFAULT true",
    "ALTER TABLE mcp_auth_tokens ADD COLUMN IF NOT EXISTS bound_session_id STRING NOT NULL DEFAULT ''",
    "ALTER TABLE mcp_auth_tokens ADD COLUMN IF NOT EXISTS inactivity_minutes INT8 NOT NULL DEFAULT 30",
    # Indexes
    "CREATE INDEX IF NOT EXISTS idx_education_sort ON education (sort_order, id)",
    "CREATE INDEX IF NOT EXISTS idx_experience_sort ON experience (sort_order, id)",
    "CREATE INDEX IF NOT EXISTS idx_projects_sort ON projects (sort_order, id)",
    "CREATE INDEX IF NOT EXISTS idx_skills_sort ON skills (sort_order, id)",
    "CREATE INDEX IF NOT EXISTS idx_certificates_sort ON certificates (sort_order, id)",
    "CREATE INDEX IF NOT EXISTS idx_messages_created ON messages (created_at DESC)",
    "CREATE INDEX IF NOT EXISTS idx_mcp_tokens_active ON mcp_auth_tokens (token_hash, is_active)",
]


DEFAULT_PROFILE = {
    "id": 1,
    "full_name": "Shivesh Raj",
    "headline": "System Design and Architect",
    "bio": (
        "I am a Mechanical Engineer passionate about making processes smarter, faster, "
        "and more efficient through automation and digital transformation. With hands-on "
        "experience in Docker, Kubernetes, CI/CD pipelines, and cloud platforms (OCI & GCP), "
        "I specialize in bridging the gap between mechanical systems and cloud-native "
        "software solutions."
    ),
    "core_strengths": "Process Automation | Cloud-Native Deployments | CI/CD | Kubernetes | Mechanical Systems Optimization",
    "location": "Pune, Maharashtra, India",
    "email": "shiveshraj5902@gmail.com | rajshivesh@yahoo.com",
    "phone": "+91 6203117487",
    "linkedin_url": "https://www.linkedin.com/in/shivesh-raj-b14b3b151",
    "github_url": "https://github.com/shivraj8615",
    "vision": (
        "To leverage my engineering background and cloud expertise to drive impactful "
        "automation, optimize workflows, and contribute to smarter, more sustainable industries."
    ),
    "host_label": "mainframe.shivesh.dev",
    "role_banner": "System Design & Architect @ Forbes Marshall",
    "credentials_banner": "B.Tech ME (SMVDU) | ML Dev (Nvidia) | Researcher (IITG)",
}

DEFAULT_EDUCATION = [
    {
        "degree": "Bachelor of Technology in Mechanical Engineering",
        "institution": "Shri Mata Vaishno Devi University (SMVDU)",
        "period": "Nov 2020 - Aug 2024",
        "cgpa_or_grade": "CGPA: 7.7 / 10.0",
        "details": "Specialization: Machine Learning integration with CAD automation, Engineering Mechanics, Heat Transfer, Strength of Materials.",
        "sort_order": 1,
    },
    {
        "degree": "Intermediate (Science)",
        "institution": "Sri Chaitanya Junior College, Ameenpur",
        "period": "July 2018 - March 2020",
        "cgpa_or_grade": "",
        "details": "Focus: Physics, Chemistry, and Mathematics.",
        "sort_order": 2,
    },
]

DEFAULT_EXPERIENCE = [
    {
        "role": "Associate System Architect",
        "company": "Forbes Marshall",
        "period_location": "Aug 2025 - Present (Pune, India)",
        "highlights": [
            "Responsible for designing systems to automate the Sales and Engineering workflows.",
            "Integrating cross-functional teams and deploying containerized applications on OCI Container Instances & Oracle Kubernetes Engine (OKE).",
            "Designing dashboards, containerizing Django applications, and benchmarking platform performance.",
        ],
        "sort_order": 1,
    },
    {
        "role": "System Architect",
        "company": "Forbes Marshall",
        "period_location": "May 2025 - Aug 2025 (Pune, India)",
        "highlights": [
            "Designed automated sales-engineering pipelines and integrated containerized applications.",
        ],
        "sort_order": 2,
    },
    {
        "role": "Graduate Trainee",
        "company": "Forbes Marshall",
        "period_location": "Aug 2024 - May 2025 (Pune, India)",
        "highlights": [
            "Analyzed performance data for client plants to benchmark effect of custom engineering designs.",
            "Developed several analytics dashboards for the Energy Services Division.",
        ],
        "sort_order": 3,
    },
    {
        "role": "Research Assistant",
        "company": "Indian Institute of Technology (IIT), Guwahati",
        "period_location": "Jul 2022 - Nov 2022",
        "highlights": [
            "Calculated and optimized stiffness of mechanical materials with different degrees of freedom using Python and finite element data.",
        ],
        "sort_order": 4,
    },
    {
        "role": "ML Developer Intern",
        "company": "NVIDIA",
        "period_location": "Oct 2021 - Feb 2022",
        "highlights": [
            "Developed AI models related to scientific papers to test and showcase for prior GPU Technology Conference (GTC) events.",
        ],
        "sort_order": 5,
    },
]

DEFAULT_PROJECTS = [
    {
        "title": "Sample Webapp (Engineering Dashboard)",
        "description": "Minimal Django-based dashboard with Docker support. Scaled and deployed on OCI Container Instances, OKE (Oracle Kubernetes), Minikube, and GCP Cloud Run/GKE.",
        "objective": "Benchmark and standardize containerized engineering dashboard deployments across multi-cloud Kubernetes and serverless runtimes.",
        "skills": "Django, Docker, Kubernetes, GCP, OCI, CI/CD",
        "repo_url": "",
        "demo_url": "",
        "category": "Cloud & DevOps",
        "period": "",
        "highlights": [],
        "source": "seed",
        "sort_order": 1,
    },
    {
        "title": "PCB Defect Detector",
        "description": "Computer Vision model trained to detect defects in PCB boards (mouseholes, missing wires, short circuits). Trained using YOLOv5 under Ultralytics environment.",
        "objective": "Automate visual quality inspection of printed circuit boards to reduce manual defect-screening errors.",
        "skills": "PyTorch, YOLOv5, OpenCV, Computer Vision",
        "repo_url": "",
        "demo_url": "",
        "category": "AI & Computer Vision",
        "period": "",
        "highlights": [],
        "source": "seed",
        "sort_order": 2,
    },
    {
        "title": "Predictive Maintenance Model",
        "description": "Time-series regression model predicting fluid pressure failures in mechanical systems before the failure date. Developed using TensorFlow.",
        "objective": "Predict impending fluid pressure anomalies early enough to schedule preventive maintenance.",
        "skills": "TensorFlow, Time Series, Data Visualization",
        "repo_url": "",
        "demo_url": "",
        "category": "AI & Predictive Analytics",
        "period": "",
        "highlights": [],
        "source": "seed",
        "sort_order": 3,
    },
    {
        "title": "CAD Query Automation",
        "description": "CAD model of Bearing Pillow Block built via programmatic scripts using Python's CADQuery module, enabling parametric exports without GUI interaction.",
        "objective": "Replace repetitive manual CAD modeling with reproducible parametric Python scripts.",
        "skills": "CAD/CAM, Cad Customization, Python",
        "repo_url": "",
        "demo_url": "",
        "category": "CAD Automation",
        "period": "",
        "highlights": [],
        "source": "seed",
        "sort_order": 4,
    },
    {
        "title": "Soccer Player Agent (Unity ML Agents)",
        "description": "Reinforcement learning agent trained to navigate and score in a simulated soccer environment using Unity ML-Agents and PyTorch.",
        "objective": "Explore multi-agent reinforcement learning policies in continuous physics simulations.",
        "skills": "Unity ML-Agents, Reinforcement Learning, PyTorch",
        "repo_url": "",
        "demo_url": "",
        "category": "Reinforcement Learning",
        "period": "",
        "highlights": [],
        "source": "seed",
        "sort_order": 5,
    },
]

DEFAULT_SKILLS = [
    {
        "category": "Cloud & DevOps",
        "tools": "Docker, Kubernetes (OKE, GKE), Jenkins, GitHub Actions, OCI, GCP, CI/CD pipelines",
        "sort_order": 1,
    },
    {
        "category": "AI & Machine Learning",
        "tools": "TensorFlow, PyTorch, YOLOv5, RAG (Retrieval-Augmented Gen), NLP, Scikit-learn, Valohai (MLOps)",
        "sort_order": 2,
    },
    {
        "category": "CAD/CAM & Engineering",
        "tools": "CADQuery, FreeCAD, AutoCAD, TinkerCAD, Engineering Mechanics, Heat Transfer",
        "sort_order": 3,
    },
    {
        "category": "Databases & Storage",
        "tools": "SQL, SQLite, Neo4j (Graph DB), CockroachDB, MongoDB Basics, Dremio",
        "sort_order": 4,
    },
    {
        "category": "Languages & Frameworks",
        "tools": "Python, SQL, Django, Flask, FastAPI, OSINT techniques",
        "sort_order": 5,
    },
]


def _load_seed_certificates() -> list[dict[str, str]]:
    if SEED_CERTIFICATES_PATH.exists():
        with SEED_CERTIFICATES_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)
    return []


def hash_token(raw_token: str) -> str:
    """Return SHA-256 hex digest of an auth token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def init_db_and_seed() -> None:
    """Create/migrate tables and seed default portfolio data idempotently."""
    wait_for_db()
    pool = get_pool()
    with pool.connection() as conn:
        for stmt in SCHEMA_STATEMENTS:
            conn.execute(stmt)

        if conn.execute("SELECT COUNT(*) AS cnt FROM profile").fetchone()["cnt"] == 0:
            conn.execute(
                """
                INSERT INTO profile (
                    id, full_name, headline, bio, core_strengths, location, email, phone,
                    linkedin_url, github_url, vision, host_label, role_banner, credentials_banner
                ) VALUES (
                    %(id)s, %(full_name)s, %(headline)s, %(bio)s, %(core_strengths)s,
                    %(location)s, %(email)s, %(phone)s, %(linkedin_url)s, %(github_url)s,
                    %(vision)s, %(host_label)s, %(role_banner)s, %(credentials_banner)s
                )
                """,
                DEFAULT_PROFILE,
            )

        if conn.execute("SELECT COUNT(*) AS cnt FROM education").fetchone()["cnt"] == 0:
            for item in DEFAULT_EDUCATION:
                conn.execute(
                    """
                    INSERT INTO education (degree, institution, period, cgpa_or_grade, details, sort_order)
                    VALUES (%(degree)s, %(institution)s, %(period)s, %(cgpa_or_grade)s, %(details)s, %(sort_order)s)
                    """,
                    item,
                )

        if conn.execute("SELECT COUNT(*) AS cnt FROM experience").fetchone()["cnt"] == 0:
            for item in DEFAULT_EXPERIENCE:
                conn.execute(
                    """
                    INSERT INTO experience (role, company, period_location, highlights, sort_order)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        item["role"],
                        item["company"],
                        item["period_location"],
                        Jsonb(item["highlights"]),
                        item["sort_order"],
                    ),
                )

        if conn.execute("SELECT COUNT(*) AS cnt FROM projects").fetchone()["cnt"] == 0:
            for item in DEFAULT_PROJECTS:
                conn.execute(
                    """
                    INSERT INTO projects (
                        title, description, objective, skills, repo_url, demo_url,
                        category, period, highlights, source, sort_order
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        item["title"],
                        item["description"],
                        item["objective"],
                        item["skills"],
                        item["repo_url"],
                        item["demo_url"],
                        item["category"],
                        item["period"],
                        Jsonb(item["highlights"]),
                        item["source"],
                        item["sort_order"],
                    ),
                )

        if conn.execute("SELECT COUNT(*) AS cnt FROM skills").fetchone()["cnt"] == 0:
            for item in DEFAULT_SKILLS:
                conn.execute(
                    "INSERT INTO skills (category, tools, sort_order) VALUES (%(category)s, %(tools)s, %(sort_order)s)",
                    item,
                )

        if conn.execute("SELECT COUNT(*) AS cnt FROM certificates").fetchone()["cnt"] == 0:
            certs = _load_seed_certificates()
            for idx, cert in enumerate(certs, start=1):
                conn.execute(
                    """
                    INSERT INTO certificates (title, issuer, date_issued, credential_id, skills, sort_order)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        cert.get("title", ""),
                        cert.get("issuer", ""),
                        cert.get("date_issued", ""),
                        cert.get("credential_id", ""),
                        cert.get("skills", ""),
                        idx,
                    ),
                )

        # Bootstrap MCP_API_TOKEN into mcp_auth_tokens if provided and not yet stored
        bootstrap_token = os.environ.get("MCP_API_TOKEN", "").strip()
        if bootstrap_token:
            token_digest = hash_token(bootstrap_token)
            conn.execute(
                """
                INSERT INTO mcp_auth_tokens (label, token_hash, is_active)
                VALUES (%s, %s, true)
                ON CONFLICT (token_hash) DO NOTHING
                """,
                ("bootstrap-env-token", token_digest),
            )

        conn.commit()
    invalidate_cache()


# ---------------------------------------------------------------------------
# MCP Auth Token Helpers
# ---------------------------------------------------------------------------

def verify_mcp_token(raw_token: str) -> bool:
    """Validate a raw auth code against active, non-expired mcp_auth_tokens."""
    ok, _ = verify_mcp_session_token(raw_token, session_id=None)
    return ok


def verify_mcp_session_token(raw_token: str, session_id: str | None = None) -> tuple[bool, int | None]:
    """Validate a one-time + 30-min inactivity MCP auth token."""
    if not raw_token:
        return False, None
    digest = hash_token(raw_token)

    with get_pool().connection() as conn:
        row = conn.execute(
            """
            SELECT id, one_time, bound_session_id, inactivity_minutes,
                   COALESCE(last_used_at, created_at) AS last_activity,
                   (now() - COALESCE(last_used_at, created_at)) AS idle_duration
            FROM mcp_auth_tokens
            WHERE token_hash = %s
              AND is_active = true
              AND (expires_at IS NULL OR expires_at > now())
            """,
            (digest,),
        ).fetchone()
        if not row:
            return False, None

        inactivity_limit_secs = max(1, int(row["inactivity_minutes"] or 30)) * 60
        idle_seconds = row["idle_duration"].total_seconds()
        if idle_seconds > inactivity_limit_secs:
            conn.execute(
                "UPDATE mcp_auth_tokens SET is_active = false WHERE id = %s",
                (row["id"],),
            )
            conn.commit()
            return False, None

        if row["one_time"]:
            bound = (row["bound_session_id"] or "").strip()
            req_session = (session_id or "").strip()
            if bound:
                if not req_session or req_session != bound:
                    return False, None

        conn.execute(
            "UPDATE mcp_auth_tokens SET last_used_at = now() WHERE id = %s",
            (row["id"],),
        )
        conn.commit()
        return True, int(row["id"])


def bind_mcp_token_session(token_id: int, session_id: str) -> None:
    """Bind a one-time MCP auth token to its single established MCP session ID."""
    if not session_id:
        return
    with get_pool().connection() as conn:
        conn.execute(
            """
            UPDATE mcp_auth_tokens
            SET bound_session_id = %s, last_used_at = now()
            WHERE id = %s AND one_time = true AND bound_session_id = ''
            """,
            (session_id, token_id),
        )
        conn.commit()


def list_mcp_tokens() -> list[dict[str, Any]]:
    """List auth tokens metadata (never exposing hashes)."""
    with get_pool().connection() as conn:
        rows = conn.execute(
            """
            SELECT id, label, is_active, one_time, inactivity_minutes,
                   (bound_session_id != '') AS session_bound,
                   expires_at, created_at, last_used_at
            FROM mcp_auth_tokens
            ORDER BY id ASC
            """
        ).fetchall()
        return [_serialize_row(r) for r in rows]


def create_mcp_token(
    label: str,
    raw_token: str | None = None,
    expires_at: str | None = None,
    one_time: bool = True,
    inactivity_minutes: int = 30,
) -> dict[str, Any]:
    """Create a new DB-backed MCP auth token and return metadata + raw token once."""
    token_value = (raw_token or "").strip() or secrets.token_urlsafe(32)
    digest = hash_token(token_value)
    with get_pool().connection() as conn:
        row = conn.execute(
            """
            INSERT INTO mcp_auth_tokens (label, token_hash, is_active, one_time, inactivity_minutes, expires_at)
            VALUES (%s, %s, true, %s, %s, %s)
            RETURNING id, label, is_active, one_time, inactivity_minutes, expires_at, created_at, last_used_at
            """,
            (label, digest, one_time, inactivity_minutes, expires_at),
        ).fetchone()
        conn.commit()
    result = _serialize_row(row)
    result["token"] = token_value
    return result


def revoke_mcp_token(token_id: int) -> bool:
    """Deactivate an auth token by ID and invalidate auth cache."""
    with get_pool().connection() as conn:
        row = conn.execute(
            "UPDATE mcp_auth_tokens SET is_active = false WHERE id = %s RETURNING id",
            (token_id,),
        ).fetchone()
        conn.commit()
    invalidate_cache("auth:")
    return row is not None


# ---------------------------------------------------------------------------
# Read helpers
# ---------------------------------------------------------------------------

def get_profile() -> dict[str, Any] | None:
    with get_pool().connection() as conn:
        row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
        return _serialize_row(row) if row else None


def list_education() -> list[dict[str, Any]]:
    with get_pool().connection() as conn:
        rows = conn.execute("SELECT * FROM education ORDER BY sort_order ASC, id ASC").fetchall()
        return [_serialize_row(r) for r in rows]


def list_experience() -> list[dict[str, Any]]:
    with get_pool().connection() as conn:
        rows = conn.execute("SELECT * FROM experience ORDER BY sort_order ASC, id ASC").fetchall()
        return [_serialize_row(r) for r in rows]


def list_projects(page: int | None = None, limit: int | None = None) -> dict[str, Any]:
    """List projects with optional pagination and TTL caching."""
    cache_key = f"projects:{page}:{limit}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return {**cached, "cached": True}

    with get_pool().connection() as conn:
        total = conn.execute("SELECT COUNT(*) AS cnt FROM projects").fetchone()["cnt"]
        if page is not None and limit is not None:
            offset = max(0, (page - 1) * limit)
            rows = conn.execute(
                "SELECT * FROM projects ORDER BY sort_order ASC, id ASC LIMIT %s OFFSET %s",
                (limit, offset),
            ).fetchall()
            items = [_serialize_row(r) for r in rows]
            payload = {
                "projects": items,
                "page": page,
                "limit": limit,
                "total": total,
                "has_more": (offset + len(items)) < total,
            }
        else:
            rows = conn.execute("SELECT * FROM projects ORDER BY sort_order ASC, id ASC").fetchall()
            payload = {"projects": [_serialize_row(r) for r in rows], "total": total}

    _cache_set(cache_key, payload)
    return {**payload, "cached": False}


def list_skills() -> list[dict[str, Any]]:
    with get_pool().connection() as conn:
        rows = conn.execute("SELECT * FROM skills ORDER BY sort_order ASC, id ASC").fetchall()
        return [_serialize_row(r) for r in rows]


def list_certificates(page: int | None = None, limit: int | None = None) -> dict[str, Any]:
    """List certificates with optional pagination and TTL caching."""
    cache_key = f"certificates:{page}:{limit}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return {**cached, "cached": True}

    with get_pool().connection() as conn:
        total = conn.execute("SELECT COUNT(*) AS cnt FROM certificates").fetchone()["cnt"]
        if page is not None and limit is not None:
            offset = max(0, (page - 1) * limit)
            rows = conn.execute(
                "SELECT * FROM certificates ORDER BY sort_order ASC, id ASC LIMIT %s OFFSET %s",
                (limit, offset),
            ).fetchall()
            items = [_serialize_row(r) for r in rows]
            payload = {
                "certificates": items,
                "page": page,
                "limit": limit,
                "total": total,
                "has_more": (offset + len(items)) < total,
            }
        else:
            rows = conn.execute("SELECT * FROM certificates ORDER BY sort_order ASC, id ASC").fetchall()
            payload = {"certificates": [_serialize_row(r) for r in rows], "total": total}

    _cache_set(cache_key, payload)
    return {**payload, "cached": False}


def list_messages(limit: int = 50) -> list[dict[str, Any]]:
    with get_pool().connection() as conn:
        rows = conn.execute(
            "SELECT * FROM messages ORDER BY created_at DESC, id DESC LIMIT %s",
            (limit,),
        ).fetchall()
        return [_serialize_row(r) for r in rows]


# ---------------------------------------------------------------------------
# Write / CRUD helpers
# ---------------------------------------------------------------------------

def update_profile(fields: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        "full_name",
        "headline",
        "bio",
        "core_strengths",
        "location",
        "email",
        "phone",
        "linkedin_url",
        "github_url",
        "vision",
        "host_label",
        "role_banner",
        "credentials_banner",
    }
    updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
    if not updates:
        raise ValueError("No valid profile fields provided to update.")

    set_clauses = [f"{col} = %({col})s" for col in updates]
    set_clauses.append("updated_at = now()")
    sql = f"UPDATE profile SET {', '.join(set_clauses)} WHERE id = 1 RETURNING *"
    with get_pool().connection() as conn:
        row = conn.execute(sql, updates).fetchone()
        conn.commit()
        if not row:
            raise LookupError("Profile row (id=1) not found.")
        return _serialize_row(row)


def create_education(
    degree: str,
    institution: str,
    period: str = "",
    cgpa_or_grade: str = "",
    details: str = "",
    sort_order: int = 0,
) -> dict[str, Any]:
    with get_pool().connection() as conn:
        row = conn.execute(
            """
            INSERT INTO education (degree, institution, period, cgpa_or_grade, details, sort_order)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (degree, institution, period, cgpa_or_grade, details, sort_order),
        ).fetchone()
        conn.commit()
        return _serialize_row(row)


def update_education(item_id: int, fields: dict[str, Any]) -> dict[str, Any]:
    return _update_by_id(
        "education",
        item_id,
        fields,
        {"degree", "institution", "period", "cgpa_or_grade", "details", "sort_order"},
    )


def delete_education(item_id: int) -> bool:
    return _delete_by_id("education", item_id)


def create_experience(
    role: str,
    company: str,
    period_location: str = "",
    highlights: list[str] | None = None,
    sort_order: int = 0,
) -> dict[str, Any]:
    with get_pool().connection() as conn:
        row = conn.execute(
            """
            INSERT INTO experience (role, company, period_location, highlights, sort_order)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING *
            """,
            (role, company, period_location, Jsonb(highlights or []), sort_order),
        ).fetchone()
        conn.commit()
        return _serialize_row(row)


def update_experience(item_id: int, fields: dict[str, Any]) -> dict[str, Any]:
    processed = dict(fields)
    if "highlights" in processed and processed["highlights"] is not None:
        processed["highlights"] = Jsonb(processed["highlights"])
    return _update_by_id(
        "experience",
        item_id,
        processed,
        {"role", "company", "period_location", "highlights", "sort_order"},
    )


def delete_experience(item_id: int) -> bool:
    return _delete_by_id("experience", item_id)


def create_project(
    title: str,
    description: str,
    objective: str = "",
    skills: str = "",
    repo_url: str = "",
    demo_url: str = "",
    category: str = "",
    period: str = "",
    highlights: list[str] | None = None,
    source: str = "manual",
    sort_order: int = 0,
) -> dict[str, Any]:
    with get_pool().connection() as conn:
        row = conn.execute(
            """
            INSERT INTO projects (
                title, description, objective, skills, repo_url, demo_url,
                category, period, highlights, source, sort_order
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                title,
                description,
                objective,
                skills,
                repo_url,
                demo_url,
                category,
                period,
                Jsonb(highlights or []),
                source,
                sort_order,
            ),
        ).fetchone()
        conn.commit()
    invalidate_cache("projects:")
    return _serialize_row(row)


def update_project(item_id: int, fields: dict[str, Any]) -> dict[str, Any]:
    processed = dict(fields)
    if "highlights" in processed and processed["highlights"] is not None:
        processed["highlights"] = Jsonb(processed["highlights"])
    result = _update_by_id(
        "projects",
        item_id,
        processed,
        {
            "title",
            "description",
            "objective",
            "skills",
            "repo_url",
            "demo_url",
            "category",
            "period",
            "highlights",
            "source",
            "sort_order",
        },
        touch_updated_at=True,
    )
    invalidate_cache("projects:")
    return result


def delete_project(item_id: int) -> bool:
    deleted = _delete_by_id("projects", item_id)
    invalidate_cache("projects:")
    return deleted


def create_skill(category: str, tools: str, sort_order: int = 0) -> dict[str, Any]:
    with get_pool().connection() as conn:
        row = conn.execute(
            """
            INSERT INTO skills (category, tools, sort_order)
            VALUES (%s, %s, %s)
            RETURNING *
            """,
            (category, tools, sort_order),
        ).fetchone()
        conn.commit()
        return _serialize_row(row)


def update_skill(item_id: int, fields: dict[str, Any]) -> dict[str, Any]:
    return _update_by_id("skills", item_id, fields, {"category", "tools", "sort_order"})


def delete_skill(item_id: int) -> bool:
    return _delete_by_id("skills", item_id)


def create_certificate(
    title: str,
    issuer: str,
    date_issued: str = "",
    expiry_date: str = "",
    credential_id: str = "",
    credential_url: str = "",
    skills: str = "",
    description: str = "",
    sort_order: int = 0,
) -> dict[str, Any]:
    with get_pool().connection() as conn:
        row = conn.execute(
            """
            INSERT INTO certificates (
                title, issuer, date_issued, expiry_date, credential_id,
                credential_url, skills, description, sort_order
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                title,
                issuer,
                date_issued,
                expiry_date,
                credential_id,
                credential_url,
                skills,
                description,
                sort_order,
            ),
        ).fetchone()
        conn.commit()
    invalidate_cache("certificates:")
    return _serialize_row(row)


def update_certificate(item_id: int, fields: dict[str, Any]) -> dict[str, Any]:
    result = _update_by_id(
        "certificates",
        item_id,
        fields,
        {
            "title",
            "issuer",
            "date_issued",
            "expiry_date",
            "credential_id",
            "credential_url",
            "skills",
            "description",
            "sort_order",
        },
        touch_updated_at=True,
    )
    invalidate_cache("certificates:")
    return result


def delete_certificate(item_id: int) -> bool:
    deleted = _delete_by_id("certificates", item_id)
    invalidate_cache("certificates:")
    return deleted


def create_message(name: str, email: str, message: str) -> dict[str, Any]:
    with get_pool().connection() as conn:
        row = conn.execute(
            """
            INSERT INTO messages (name, email, message)
            VALUES (%s, %s, %s)
            RETURNING *
            """,
            (name, email, message),
        ).fetchone()
        conn.commit()
        return _serialize_row(row)


def update_message_email_status(message_id: int, email_sent: bool, email_error: str = "") -> None:
    with get_pool().connection() as conn:
        conn.execute(
            "UPDATE messages SET email_sent = %s, email_error = %s WHERE id = %s",
            (email_sent, email_error[:500], message_id),
        )
        conn.commit()


def delete_message(item_id: int) -> bool:
    return _delete_by_id("messages", item_id)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _update_by_id(
    table: str,
    item_id: int,
    fields: dict[str, Any],
    allowed_columns: set[str],
    touch_updated_at: bool = False,
) -> dict[str, Any]:
    updates = {k: v for k, v in fields.items() if k in allowed_columns and v is not None}
    if not updates:
        raise ValueError(f"No valid fields provided for updating {table}.")

    set_clauses = [f"{col} = %({col})s" for col in updates]
    if touch_updated_at:
        set_clauses.append("updated_at = now()")
    params = dict(updates)
    params["item_id"] = item_id
    sql = f"UPDATE {table} SET {', '.join(set_clauses)} WHERE id = %(item_id)s RETURNING *"
    with get_pool().connection() as conn:
        row = conn.execute(sql, params).fetchone()
        conn.commit()
        if not row:
            raise LookupError(f"{table} item id={item_id} not found.")
        return _serialize_row(row)


def _delete_by_id(table: str, item_id: int) -> bool:
    with get_pool().connection() as conn:
        row = conn.execute(f"DELETE FROM {table} WHERE id = %s RETURNING id", (item_id,)).fetchone()
        conn.commit()
        return row is not None


def _serialize_row(row: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, val in row.items():
        if hasattr(val, "isoformat"):
            result[key] = val.isoformat()
        else:
            result[key] = val
    return result
