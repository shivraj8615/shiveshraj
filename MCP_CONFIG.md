# Portfolio MCP Server — Connection & Configuration Guide

The FastMCP server exposes structured CockroachDB CRUD tools over **Streamable HTTP** at:

```text
<YOUR_MCP_BASE_URL>/mcp
```

- **Local Docker**: `http://localhost:5000/mcp`
- **Render / Production**: `https://<your-render-service>.onrender.com/mcp`

Both the portfolio website (`https://<your-render-service>.onrender.com/`) and the MCP server (`https://<your-render-service>.onrender.com/mcp`) run in a **single container** on one port.

---

## 1. Authentication (One-Time + 30-Min Inactivity)

Every MCP connection is protected by a DB-backed Bearer token stored as a SHA-256 hash in `mcp_auth_tokens`:
- **Single-session**: Locked to the first `mcp-session-id` established via `initialize` (a second client cannot reuse the same token).
- **30-minute inactivity timeout**: Automatically invalidated after 30 minutes without requests.
- **Email delivery**: On startup, the server emails a fresh one-time token to `ALERT_EMAIL_TO`.

To request a new one-time token anytime:

```bash
curl -X POST https://<your-mcp-service>.onrender.com/auth/request-token
```

*(Locally: `curl -X POST http://localhost:5000/auth/request-token`)*

Check your configured inbox (`ALERT_EMAIL_TO`) for the Bearer token.

---

## 2. Coding Agent Configuration (`mcpServers` JSON)

Use this configuration in Claude Code, Cursor, Antigravity, or any MCP-compatible coding agent:

```json
{
  "mcpServers": {
    "portfolio-db": {
      "type": "streamable-http",
      "url": "https://<your-mcp-service>.onrender.com/mcp",
      "headers": {
        "Authorization": "Bearer <ONE_TIME_TOKEN_FROM_EMAIL>"
      }
    }
  }
}
```

For local testing, replace the URL with `http://localhost:5000/mcp`.

---

## 3. MCP Inspector Configuration

### Option A — Import Config (`mcpServers` JSON)
Paste the JSON from Section 2 into **Import Config**.

### Option B — Import `server.json`
```json
{
  "name": "portfolio-db",
  "remotes": [
    {
      "type": "streamable-http",
      "url": "https://<your-mcp-service>.onrender.com/mcp"
    }
  ]
}
```
Then add the header `Authorization: Bearer <ONE_TIME_TOKEN_FROM_EMAIL>` in the server's settings before clicking **Connect**.

---

## 4. Available MCP Tools

| Category | Tools |
| --- | --- |
| **Snapshot** | `get_portfolio_snapshot` |
| **Profile** | `get_profile`, `update_profile` |
| **Education** | `list_education`, `add_education`, `update_education`, `delete_education` |
| **Experience** | `list_experience`, `add_experience`, `update_experience`, `delete_experience` |
| **Projects** | `list_projects`, `add_project`, `update_project`, `delete_project` |
| **Skills** | `list_skills`, `add_skill`, `update_skill`, `delete_skill` |
| **Certificates** | `list_certificates`, `add_certificate`, `update_certificate`, `delete_certificate` |
| **Messages** | `list_messages`, `delete_message` |
| **Auth Tokens** | `list_auth_tokens`, `create_auth_token`, `revoke_auth_token` |

---

## 5. Health Check & Environment Variables

- **Health endpoint** (unauthenticated, for Render/Docker): `GET <YOUR_MCP_BASE_URL>/health`
- **Required env vars**:
  - `DATABASE_URL` — CockroachDB connection string (`sslmode=verify-full`)
  - `SMTP_HOST`, `SMTP_PORT`, `SMTP_USE_TLS`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `ALERT_EMAIL_TO` — Gmail SMTP settings for emailing one-time tokens and contact alerts
  - `MCP_PUBLIC_URL` *(optional)* — Public `https://<your-mcp-service>.onrender.com/mcp` URL shown in token emails
