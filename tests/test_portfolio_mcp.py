"""Unit and integration tests for Flask app, DB cache/auth, mailer, and FastMCP."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from starlette.testclient import TestClient

import app as flask_app
import db
import mailer
import mcp_server
import server


def test_flask_health_and_api_routes(monkeypatch):
    """Verify Flask endpoints return expected paginated/structured payloads."""
    monkeypatch.setattr(flask_app, "_db_initialized", True)
    monkeypatch.setattr(flask_app.db, "get_profile", lambda: {"full_name": "Shivesh Raj", "headline": "Architect"})
    monkeypatch.setattr(flask_app.db, "list_education", lambda: [{"id": 1, "degree": "B.Tech"}])
    monkeypatch.setattr(flask_app.db, "list_experience", lambda: [{"id": 1, "role": "Architect", "highlights": []}])
    monkeypatch.setattr(
        flask_app.db,
        "list_projects",
        lambda page=None, limit=None: {
            "projects": [{"id": 1, "title": "Proj", "objective": "Obj", "skills": "Python"}],
            "page": page or 1,
            "limit": limit or 10,
            "total": 12,
            "has_more": True,
            "cached": True,
        },
    )
    monkeypatch.setattr(flask_app.db, "list_skills", lambda: [{"id": 1, "category": "Cloud", "tools": "Docker"}])
    monkeypatch.setattr(
        flask_app.db,
        "list_certificates",
        lambda page=None, limit=None: {
            "certificates": [{"title": "Cert", "issuer": "Org", "date_issued": "2026", "credential_id": "", "skills": "AI"}],
            "page": page or 1,
            "limit": limit or 8,
            "total": 1,
            "has_more": False,
        },
    )

    client = flask_app.app.test_client()

    assert client.get("/").status_code == 200
    assert client.get("/api/profile").get_json()["full_name"] == "Shivesh Raj"
    assert client.get("/api/education").get_json()["education"][0]["degree"] == "B.Tech"
    assert client.get("/api/experience").get_json()["experience"][0]["role"] == "Architect"
    proj_data = client.get("/api/projects?page=1&limit=10").get_json()
    assert proj_data["total"] == 12
    assert proj_data["has_more"] is True
    assert client.get("/api/skills").get_json()["skills"][0]["category"] == "Cloud"
    assert client.get("/api/certificates?page=1&limit=6").get_json()["total"] == 1


def test_contact_validation_and_smtp_dispatch(monkeypatch):
    monkeypatch.setattr(flask_app, "_db_initialized", True)
    client = flask_app.app.test_client()

    bad = client.post("/api/contact", json={"name": "", "email": "a@b.com", "message": "hi"})
    assert bad.status_code == 400

    sent_records = []
    monkeypatch.setattr(flask_app.db, "create_message", lambda name, email, message: {"id": 99, "name": name, "email": email, "message": message})
    monkeypatch.setattr(flask_app.mailer, "send_contact_alert_async", lambda rec: sent_records.append(rec))

    ok = client.post("/api/contact", json={"name": "Alice", "email": "alice@example.com", "message": "Hello"})
    assert ok.status_code == 200
    assert len(sent_records) == 1
    assert sent_records[0]["id"] == 99


def test_smtp_mailer_sends_tls_email(monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.gmail.com")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USE_TLS", "true")
    monkeypatch.setenv("SMTP_USER", "me@gmail.com")
    monkeypatch.setenv("SMTP_PASSWORD", "app-pass")
    monkeypatch.setenv("ALERT_EMAIL_TO", "me@gmail.com")

    mock_smtp = MagicMock()
    monkeypatch.setattr(mailer.db, "update_message_email_status", lambda *args, **kwargs: None)
    with patch("mailer._IPv4SMTP") as smtp_cls:
        smtp_cls.return_value.__enter__.return_value = mock_smtp
        ok = mailer.send_contact_alert({"id": 1, "name": "Bob", "email": "bob@test.com", "message": "Hi"})
        assert ok is True
        mock_smtp.starttls.assert_called_once()
        mock_smtp.login.assert_called_once_with("me@gmail.com", "app-pass")
        mock_smtp.send_message.assert_called_once()


def test_ttl_cache_behavior():
    db.invalidate_cache()
    db._cache_set("projects:1:10", {"projects": [], "total": 0}, ttl=60)
    assert db._cache_get("projects:1:10") == {"projects": [], "total": 0}
    db.invalidate_cache("projects:")
    assert db._cache_get("projects:1:10") is None


def test_mcp_db_bearer_auth_enforced(monkeypatch):
    monkeypatch.setattr(
        mcp_server.db,
        "verify_mcp_session_token",
        lambda tok, session_id=None: (tok == "valid-db-code", 1 if tok == "valid-db-code" else None),
    )
    monkeypatch.setattr(mcp_server.db, "bind_mcp_token_session", lambda token_id, session_id: None)
    asgi_app = mcp_server.create_app()
    with TestClient(asgi_app) as client:
        unauth = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        assert unauth.status_code == 401

        wrong = client.post(
            "/mcp",
            headers={"Authorization": "Bearer wrong-code"},
            json={"jsonrpc": "2.0", "id": 1, "method": "initialize"},
        )
        assert wrong.status_code == 401

        authed = client.post(
            "/mcp",
            headers={
                "Authorization": "Bearer valid-db-code",
                "Accept": "application/json, text/event-stream",
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "pytest", "version": "1.0"},
                },
            },
        )
        assert authed.status_code == 200


def test_unified_app_serves_web_and_protected_mcp(monkeypatch):
    monkeypatch.setattr(flask_app.db, "get_profile", lambda: {"full_name": "Shivesh Raj", "headline": "Architect"})
    monkeypatch.setattr(flask_app.db, "list_skills", lambda: [{"category": "Cloud", "tools": "Docker"}])
    monkeypatch.setattr(flask_app.db, "list_projects", lambda page=1, limit=10: {"projects": []})
    monkeypatch.setattr(flask_app.db, "list_experience", lambda: [])
    monkeypatch.setattr(flask_app.db, "list_education", lambda: [])
    monkeypatch.setattr(
        mcp_server.db,
        "verify_mcp_session_token",
        lambda tok, session_id=None: (tok == "valid-db-code", 1 if tok == "valid-db-code" else None),
    )
    monkeypatch.setattr(mcp_server.db, "bind_mcp_token_session", lambda token_id, session_id: None)

    unified = server.create_unified_app()
    with TestClient(unified) as client:
        assert client.get("/").status_code == 200
        assert client.get("/api/profile").json()["full_name"] == "Shivesh Raj"
        assert client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize"}).status_code == 401
        ok = client.post(
            "/mcp",
            headers={
                "Authorization": "Bearer valid-db-code",
                "Accept": "application/json, text/event-stream",
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "pytest", "version": "1.0"},
                },
            },
        )
        assert ok.status_code == 200
