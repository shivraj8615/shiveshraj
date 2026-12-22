"""Asynchronous Gmail/SMTP email alerting for portfolio contact messages."""

from __future__ import annotations

import logging
import os
import smtplib
import threading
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
    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "sender": sender,
        "recipient": recipient,
        "use_tls": use_tls,
    }


def is_smtp_configured() -> bool:
    cfg = _smtp_config()
    return bool(cfg["host"] and cfg["user"] and cfg["password"] and cfg["recipient"])


def send_contact_alert(record: dict[str, Any]) -> bool:
    """Send an SMTP email alert for a saved contact message and update DB status."""
    cfg = _smtp_config()
    msg_id = record.get("id")
    if not is_smtp_configured():
        logger.info("SMTP not configured; skipping email alert for message id=%s", msg_id)
        if msg_id is not None:
            try:
                db.update_message_email_status(msg_id, False, "SMTP not configured")
            except Exception:
                logger.exception("Failed to record skipped email status for message id=%s", msg_id)
        return False

    email_msg = EmailMessage()
    email_msg["Subject"] = f"[Portfolio Contact] New message from {record.get('name', 'Visitor')}"
    email_msg["From"] = cfg["sender"]
    email_msg["To"] = cfg["recipient"]
    email_msg["Reply-To"] = record.get("email", "")
    email_msg.set_content(
        "\n".join(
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
    )

    try:
        if cfg["port"] == 465 and not cfg["use_tls"]:
            with smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=15) as server:
                server.login(cfg["user"], cfg["password"])
                server.send_message(email_msg)
        else:
            with smtplib.SMTP(cfg["host"], cfg["port"], timeout=15) as server:
                if cfg["use_tls"]:
                    server.starttls()
                server.login(cfg["user"], cfg["password"])
                server.send_message(email_msg)
        logger.info("Sent SMTP alert for contact message id=%s", msg_id)
        if msg_id is not None:
            db.update_message_email_status(msg_id, True, "")
        return True
    except Exception as exc:
        logger.exception("Failed to send SMTP alert for contact message id=%s", msg_id)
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
    mcp_url: str = "http://localhost:8001/mcp",
) -> bool:
    """Email a single-use MCP auth token to ALERT_EMAIL_TO via Gmail SMTP."""
    cfg = _smtp_config()
    if not is_smtp_configured():
        logger.warning("SMTP not configured; cannot email MCP auth token for label=%s", label)
        return False

    email_msg = EmailMessage()
    email_msg["Subject"] = f"[Portfolio MCP] One-Time Auth Token ({label})"
    email_msg["From"] = cfg["sender"]
    email_msg["To"] = cfg["recipient"]
    email_msg.set_content(
        "\n".join(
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
    )

    try:
        if cfg["port"] == 465 and not cfg["use_tls"]:
            with smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=15) as server:
                server.login(cfg["user"], cfg["password"])
                server.send_message(email_msg)
        else:
            with smtplib.SMTP(cfg["host"], cfg["port"], timeout=15) as server:
                if cfg["use_tls"]:
                    server.starttls()
                server.login(cfg["user"], cfg["password"])
                server.send_message(email_msg)
        logger.info("Emailed one-time MCP auth token (%s) to %s", label, cfg["recipient"])
        return True
    except Exception:
        logger.exception("Failed to email MCP auth token (%s)", label)
        return False
