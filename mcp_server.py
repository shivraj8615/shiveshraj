"""Authenticated FastMCP server for managing portfolio data in CockroachDB."""

from __future__ import annotations

import logging
import os
import threading
import time
from typing import Any

import uvicorn
from fastmcp import FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

import db
import mailer

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

mcp = FastMCP(
    name="portfolio-db-mcp",
    instructions=(
        "Manage Shivesh Raj's portfolio data stored in CockroachDB. "
        "Use the structured tools to inspect or update profile, education, "
        "experience, projects, skills, certificates, contact messages, and MCP auth tokens."
    ),
)


# ---------------------------------------------------------------------------
# Portfolio Read & Snapshot Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def get_portfolio_snapshot() -> dict[str, Any]:
    """Return the complete portfolio snapshot from CockroachDB."""
    return {
        "profile": db.get_profile(),
        "education": db.list_education(),
        "experience": db.list_experience(),
        "projects": db.list_projects()["projects"],
        "skills": db.list_skills(),
        "certificates": db.list_certificates()["certificates"],
    }


# ---------------------------------------------------------------------------
# Profile Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def get_profile() -> dict[str, Any]:
    """Get the current portfolio profile."""
    profile = db.get_profile()
    if not profile:
        raise ValueError("Profile not found in database.")
    return profile


@mcp.tool()
def update_profile(
    full_name: str | None = None,
    headline: str | None = None,
    bio: str | None = None,
    core_strengths: str | None = None,
    location: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    linkedin_url: str | None = None,
    github_url: str | None = None,
    vision: str | None = None,
    host_label: str | None = None,
    role_banner: str | None = None,
    credentials_banner: str | None = None,
) -> dict[str, Any]:
    """Update one or more fields on the portfolio profile."""
    return db.update_profile(
        {
            "full_name": full_name,
            "headline": headline,
            "bio": bio,
            "core_strengths": core_strengths,
            "location": location,
            "email": email,
            "phone": phone,
            "linkedin_url": linkedin_url,
            "github_url": github_url,
            "vision": vision,
            "host_label": host_label,
            "role_banner": role_banner,
            "credentials_banner": credentials_banner,
        }
    )


# ---------------------------------------------------------------------------
# Education Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def list_education() -> list[dict[str, Any]]:
    """List all education entries ordered by sort_order."""
    return db.list_education()


@mcp.tool()
def add_education(
    degree: str,
    institution: str,
    period: str = "",
    cgpa_or_grade: str = "",
    details: str = "",
    sort_order: int = 0,
) -> dict[str, Any]:
    """Add a new education entry."""
    return db.create_education(
        degree=degree,
        institution=institution,
        period=period,
        cgpa_or_grade=cgpa_or_grade,
        details=details,
        sort_order=sort_order,
    )


@mcp.tool()
def update_education(
    education_id: int,
    degree: str | None = None,
    institution: str | None = None,
    period: str | None = None,
    cgpa_or_grade: str | None = None,
    details: str | None = None,
    sort_order: int | None = None,
) -> dict[str, Any]:
    """Update an existing education entry by ID."""
    return db.update_education(
        education_id,
        {
            "degree": degree,
            "institution": institution,
            "period": period,
            "cgpa_or_grade": cgpa_or_grade,
            "details": details,
            "sort_order": sort_order,
        },
    )


@mcp.tool()
def delete_education(education_id: int) -> dict[str, Any]:
    """Delete an education entry by ID."""
    deleted = db.delete_education(education_id)
    return {"deleted": deleted, "education_id": education_id}


# ---------------------------------------------------------------------------
# Experience Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def list_experience() -> list[dict[str, Any]]:
    """List all professional experience entries ordered by sort_order."""
    return db.list_experience()


@mcp.tool()
def add_experience(
    role: str,
    company: str,
    period_location: str = "",
    highlights: list[str] | None = None,
    sort_order: int = 0,
) -> dict[str, Any]:
    """Add a new professional experience entry."""
    return db.create_experience(
        role=role,
        company=company,
        period_location=period_location,
        highlights=highlights,
        sort_order=sort_order,
    )


@mcp.tool()
def update_experience(
    experience_id: int,
    role: str | None = None,
    company: str | None = None,
    period_location: str | None = None,
    highlights: list[str] | None = None,
    sort_order: int | None = None,
) -> dict[str, Any]:
    """Update an existing professional experience entry by ID."""
    return db.update_experience(
        experience_id,
        {
            "role": role,
            "company": company,
            "period_location": period_location,
            "highlights": highlights,
            "sort_order": sort_order,
        },
    )


@mcp.tool()
def delete_experience(experience_id: int) -> dict[str, Any]:
    """Delete a professional experience entry by ID."""
    deleted = db.delete_experience(experience_id)
    return {"deleted": deleted, "experience_id": experience_id}


# ---------------------------------------------------------------------------
# Project Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def list_projects(page: int | None = None, limit: int | None = None) -> dict[str, Any]:
    """List portfolio projects (optionally paginated with page and limit)."""
    return db.list_projects(page=page, limit=limit)


@mcp.tool()
def add_project(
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
    """Add a new portfolio project."""
    return db.create_project(
        title=title,
        description=description,
        objective=objective,
        skills=skills,
        repo_url=repo_url,
        demo_url=demo_url,
        category=category,
        period=period,
        highlights=highlights,
        source=source,
        sort_order=sort_order,
    )


@mcp.tool()
def update_project(
    project_id: int,
    title: str | None = None,
    description: str | None = None,
    objective: str | None = None,
    skills: str | None = None,
    repo_url: str | None = None,
    demo_url: str | None = None,
    category: str | None = None,
    period: str | None = None,
    highlights: list[str] | None = None,
    source: str | None = None,
    sort_order: int | None = None,
) -> dict[str, Any]:
    """Update an existing portfolio project by ID."""
    return db.update_project(
        project_id,
        {
            "title": title,
            "description": description,
            "objective": objective,
            "skills": skills,
            "repo_url": repo_url,
            "demo_url": demo_url,
            "category": category,
            "period": period,
            "highlights": highlights,
            "source": source,
            "sort_order": sort_order,
        },
    )


@mcp.tool()
def delete_project(project_id: int) -> dict[str, Any]:
    """Delete a portfolio project by ID."""
    deleted = db.delete_project(project_id)
    return {"deleted": deleted, "project_id": project_id}


# ---------------------------------------------------------------------------
# Skills Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def list_skills() -> list[dict[str, Any]]:
    """List all skill categories ordered by sort_order."""
    return db.list_skills()


@mcp.tool()
def add_skill(category: str, tools: str, sort_order: int = 0) -> dict[str, Any]:
    """Add a new skill category and tools list."""
    return db.create_skill(category=category, tools=tools, sort_order=sort_order)


@mcp.tool()
def update_skill(
    skill_id: int,
    category: str | None = None,
    tools: str | None = None,
    sort_order: int | None = None,
) -> dict[str, Any]:
    """Update an existing skill category by ID."""
    return db.update_skill(
        skill_id,
        {"category": category, "tools": tools, "sort_order": sort_order},
    )


@mcp.tool()
def delete_skill(skill_id: int) -> dict[str, Any]:
    """Delete a skill category by ID."""
    deleted = db.delete_skill(skill_id)
    return {"deleted": deleted, "skill_id": skill_id}


# ---------------------------------------------------------------------------
# Certificate Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def list_certificates(page: int | None = None, limit: int | None = None) -> dict[str, Any]:
    """List certificates (optionally paginated with page and limit)."""
    return db.list_certificates(page=page, limit=limit)


@mcp.tool()
def add_certificate(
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
    """Add a new certification with complete metadata."""
    return db.create_certificate(
        title=title,
        issuer=issuer,
        date_issued=date_issued,
        expiry_date=expiry_date,
        credential_id=credential_id,
        credential_url=credential_url,
        skills=skills,
        description=description,
        sort_order=sort_order,
    )


@mcp.tool()
def update_certificate(
    certificate_id: int,
    title: str | None = None,
    issuer: str | None = None,
    date_issued: str | None = None,
    expiry_date: str | None = None,
    credential_id: str | None = None,
    credential_url: str | None = None,
    skills: str | None = None,
    description: str | None = None,
    sort_order: int | None = None,
) -> dict[str, Any]:
    """Update an existing certification by ID."""
    return db.update_certificate(
        certificate_id,
        {
            "title": title,
            "issuer": issuer,
            "date_issued": date_issued,
            "expiry_date": expiry_date,
            "credential_id": credential_id,
            "credential_url": credential_url,
            "skills": skills,
            "description": description,
            "sort_order": sort_order,
        },
    )


@mcp.tool()
def delete_certificate(certificate_id: int) -> dict[str, Any]:
    """Delete a certification by ID."""
    deleted = db.delete_certificate(certificate_id)
    return {"deleted": deleted, "certificate_id": certificate_id}


# ---------------------------------------------------------------------------
# Contact Message Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def list_messages(limit: int = 50) -> list[dict[str, Any]]:
    """List recent contact form messages submitted via the website."""
    return db.list_messages(limit=limit)


@mcp.tool()
def delete_message(message_id: int) -> dict[str, Any]:
    """Delete a contact message by ID."""
    deleted = db.delete_message(message_id)
    return {"deleted": deleted, "message_id": message_id}


# ---------------------------------------------------------------------------
# Auth Token Management Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def list_auth_tokens() -> list[dict[str, Any]]:
    """List active and revoked MCP auth token records (hashes are never exposed)."""
    return db.list_mcp_tokens()


@mcp.tool()
def create_auth_token(
    label: str,
    custom_code: str | None = None,
    expires_at: str | None = None,
) -> dict[str, Any]:
    """Create a new DB-backed MCP auth code; returns the raw token once."""
    return db.create_mcp_token(label=label, raw_token=custom_code, expires_at=expires_at)


@mcp.tool()
def revoke_auth_token(token_id: int) -> dict[str, Any]:
    """Revoke an MCP auth token by ID."""
    revoked = db.revoke_mcp_token(token_id)
    return {"revoked": revoked, "token_id": token_id}


# ---------------------------------------------------------------------------
# Authenticated ASGI Application
# ---------------------------------------------------------------------------

_token_request_lock = threading.Lock()
_last_token_request_at = 0.0


def issue_and_email_one_time_token(label: str = "mcp-connection") -> dict[str, Any]:
    """Generate a single-connection, 30-min inactivity token and email it."""
    created = db.create_mcp_token(
        label=label,
        one_time=True,
        inactivity_minutes=30,
    )
    sent = mailer.send_mcp_token_email(
        label=label,
        raw_token=created["token"],
        inactivity_minutes=30,
        mcp_url=os.environ.get("MCP_PUBLIC_URL", "http://localhost:8001/mcp"),
    )
    return {"id": created["id"], "label": label, "email_sent": sent}


class BearerAuthMiddleware(BaseHTTPMiddleware):
    """Enforce DB-backed single-connection + 30-min inactivity Bearer auth."""

    async def dispatch(self, request: Request, call_next):
        if request.url.path in ("/health", "/auth/request-token"):
            return await call_next(request)

        auth_header = request.headers.get("authorization", "")
        api_key = request.headers.get("x-api-key", "")

        presented = ""
        if auth_header.lower().startswith("bearer "):
            presented = auth_header[7:].strip()
        elif api_key:
            presented = api_key.strip()

        req_session_id = request.headers.get("mcp-session-id")
        ok, token_id = db.verify_mcp_session_token(presented, session_id=req_session_id)
        if not ok:
            return JSONResponse(
                {"error": "Unauthorized: valid active single-session Bearer token required."},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )

        response = await call_next(request)
        resp_session_id = response.headers.get("mcp-session-id")
        if token_id is not None and resp_session_id and not req_session_id:
            db.bind_mcp_token_session(token_id, resp_session_id)
        return response


async def request_token_endpoint(_request: Request) -> JSONResponse:
    """Issue a new one-time MCP auth token and email it to ALERT_EMAIL_TO."""
    global _last_token_request_at
    now = time.monotonic()
    with _token_request_lock:
        if now - _last_token_request_at < 15.0:
            return JSONResponse(
                {"error": "Please wait 15 seconds before requesting another token."},
                status_code=429,
            )
        _last_token_request_at = now

    result = issue_and_email_one_time_token(label="mcp-on-demand")
    return JSONResponse(
        {
            "sent": result["email_sent"],
            "token_id": result["id"],
            "message": "One-time MCP auth token emailed (valid for 1 connection, expires after 30 min inactivity).",
        }
    )


async def health_endpoint(_request: Request) -> JSONResponse:
    """Health check endpoint verifying CockroachDB connectivity."""
    try:
        with db.get_pool().connection() as conn:
            conn.execute("SELECT 1")
        return JSONResponse({"status": "ok", "service": "portfolio-mcp", "database": "cockroachdb"})
    except Exception as exc:
        logger.exception("MCP health check failed")
        return JSONResponse({"status": "error", "detail": str(exc)}, status_code=503)


def create_app():
    """Build the authenticated Starlette/ASGI app for FastMCP."""
    http_app = mcp.http_app(transport="streamable-http")
    http_app.router.routes.insert(0, Route("/health", health_endpoint, methods=["GET"]))
    http_app.router.routes.insert(1, Route("/auth/request-token", request_token_endpoint, methods=["POST"]))
    http_app.add_middleware(BearerAuthMiddleware)
    return http_app


if __name__ == "__main__":
    db.init_db_and_seed()
    issue_and_email_one_time_token(label="mcp-startup")
    host = os.environ.get("MCP_HOST", "0.0.0.0")
    port = int(os.environ.get("MCP_PORT", "8001"))
    asgi_app = create_app()
    uvicorn.run(asgi_app, host=host, port=port)
