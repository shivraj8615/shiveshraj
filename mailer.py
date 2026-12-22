"""Asynchronous Gmail/SMTP (with IPv4 + optional Resend HTTPS fallback) email alerting."""

from __future__ import annotations

import json
import logging
import os
import smtplib
import socket
import threading
import urllib.request
from email.message import EmailMessage
from typing import Any

import db

logger = logging.getLogger(__name__)


def _smtp_config() -> dict[str, Any]:
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com").strip()
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER", "").strip()
    password = os.environ.get("SMTP_PASSWORD", "").strip()
    sender = os.environ.get("SMTP_FROM", user).strip()
    recipient = os.environ.get("ALERT_EMAIL_TO", user).strip()
    use_tls = os.environ.get("SMTP_USE_TLS", "true").lower() == "true"
    resend_api_key = os.environ.get("RESEND_API_KEY", "").strip()
    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "sender": sender,
        "recipient": recipient,
        "use_tls": use_tls,
        "resend_api_key": resend_api_key,
    }


def is_smtp_configured() -> bool:
    cfg = _smtp_config()
    has_smtp = bool(cfg["host"] and cfg["user"] and cfg["password"] and cfg["recipient"])
    has_resend = bool(cfg["resend_api_key"] and cfg["recipient"])
    return has_smtp or has_resend


def _resolve_ipv4(host: str, port: int) -> str:
    """Resolve host to an IPv4 address to avoid IPv6 ENETUNREACH in containers."""
    try:
        infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        if infos:
            return infos[0][4][0]
    except Exception:
        pass
    return host


class _IPv4SMTP(smtplib.SMTP):
    """SMTP client that forces IPv4 TCP connection while preserving TLS hostname."""

    def _get_socket(self, host, port, timeout):
        ip = _resolve_ipv4(host, port)
        return socket.create_connection((ip, port), timeout, self.source_address)


class _IPv4SMTP_SSL(smtplib.SMTP_SSL):
    """SMTP_SSL client that forces IPv4 TCP connection while preserving TLS hostname."""

    def _get_socket(self, host, port, timeout):
        ip = _resolve_ipv4(host, port)
        new_socket = socket.create_connection((ip, port), timeout, self.source_address)
        return self.context.wrap_socket(new_socket, server_hostname=self._host)


def _send_via_resend(cfg: dict[str, Any], subject: str, body: str) -> bool:
    """Send email over HTTPS (port 443) via Resend API when SMTP ports are blocked."""
    api_key = cfg.get("resend_api_key", "")
    if not api_key:
        return False
    from_addr = cfg["sender"] or "Portfolio <onboarding@resend.dev>"
    payload = json.dumps(
        {
            "from": from_addr,
            "to": [cfg["recipient"]],
            "subject": subject,
            "text": body,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "portfolio-terminal/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return 200 <= resp.status < 300


def _send_email(subject: str, body: str, reply_to: str = "") -> None:
    cfg = _smtp_config()
    if cfg["host"] and cfg["user"] and cfg["password"]:
        email_msg = EmailMessage()
        email_msg["Subject"] = subject
        email_msg["From"] = cfg["sender"]
        email_msg["To"] = cfg["recipient"]
        if reply_to:
            email_msg["Reply-To"] = reply_to
        email_msg.set_content(body)

        try:
            if cfg["port"] == 465 and not cfg["use_tls"]:
                with _IPv4SMTP_SSL(cfg["host"], cfg["port"], timeout=15) as server:
                    server.login(cfg["user"], cfg["password"])
                    server.send_message(email_msg)
            else:
                with _IPv4SMTP(cfg["host"], cfg["port"], timeout=15) as server:
                    if cfg["use_tls"]:
                        server.starttls()
                    server.login(cfg["user"], cfg["password"])
                    server.send_message(email_msg)
            return
        except OSError as exc:
            if cfg.get("resend_api_key"):
                logger.warning("SMTP unreachable (%s); falling back to Resend HTTPS API.", exc)
                _send_via_resend(cfg, subject, body)
                return
            raise

    if cfg.get("resend_api_key"):
        _send_via_resend(cfg, subject, body)
        return

    raise RuntimeError("No email transport configured (SMTP or RESEND_API_KEY).")


def send_contact_alert(record: dict[str, Any]) -> bool:
    """Send an email alert for a saved contact message and update DB status."""
    msg_id = record.get("id")
    if not is_smtp_configured():
        logger.info("Email not configured; skipping alert for message id=%s", msg_id)
        if msg_id is not None:
            try:
                db.update_message_email_status(msg_id, False, "Email not configured")
            except Exception:
                logger.exception("Failed to record skipped email status for message id=%s", msg_id)
        return False

    subject = f"[Portfolio Contact] New message from {record.get('name', 'Visitor')}"
    body = "\n".join(
        [
            "New message received via Portfolio Terminal:",
            "",
            f"Message ID: {msg_id}",
            f"Name:       {record.get('name', '')}",
            f"Email:      {record.get('email', '')}",
            f"Timestamp:  {record.get('created_at', '')}",
            "",
            "Message:",
            record.get("message", ""),
        ]
    )

    try:
        _send_email(subject, body, reply_to=record.get("email", ""))
        logger.info("Sent email alert for contact message id=%s", msg_id)
        if msg_id is not None:
            db.update_message_email_status(msg_id, True, "")
        return True
    except Exception as exc:
        logger.exception("Failed to send email alert for contact message id=%s", msg_id)
        if msg_id is not None:
            try:
                db.update_message_email_status(msg_id, False, str(exc))
            except Exception:
                logger.exception("Failed to record email error for message id=%s", msg_id)
        return False


def send_contact_alert_async(record: dict[str, Any]) -> threading.Thread:
    """Dispatch send_contact_alert in a background daemon thread."""
    thread = threading.Thread(
        target=send_contact_alert,
        args=(record,),
        daemon=True,
        name=f"smtp-alert-{record.get('id', 'new')}",
    )
    thread.start()
    return thread


def send_mcp_token_email(
    label: str,
    raw_token: str,
    inactivity_minutes: int = 30,
    mcp_url: str = "http://localhost:5000/mcp",
) -> bool:
    """Email a single-use MCP auth token to ALERT_EMAIL_TO."""
    cfg = _smtp_config()
    if not is_smtp_configured():
        logger.warning("Email not configured; cannot email MCP auth token for label=%s", label)
        return False

    subject = f"[Portfolio MCP] One-Time Auth Token ({label})"
    body = "\n".join(
        [
            "A one-time MCP connection token has been generated for your Portfolio MCP server.",
            "",
            f"Endpoint:            {mcp_url}",
            f"Label:               {label}",
            f"Bearer Token:        {raw_token}",
            "Connection Limit:    Single MCP session (one-time connection)",
            f"Inactivity Timeout:  {inactivity_minutes} minutes",
            "",
            "Use header: Authorization: Bearer <token>",
        ]
    )

    try:
        _send_email(subject, body)
        logger.info("Emailed one-time MCP auth token (%s) to %s", label, cfg["recipient"])
        return True
    except Exception:
        logger.exception("Failed to email MCP auth token (%s)", label)
        return False
