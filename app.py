"""Flask portfolio terminal web application backed by CockroachDB."""

from __future__ import annotations

import logging
import os

from flask import Flask, Response, jsonify, render_template, request

import db
import mailer

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

_db_initialized = False


def ensure_initialized() -> None:
    """Ensure CockroachDB schema and seed data exist once per process."""
    global _db_initialized
    if not _db_initialized:
        db.init_db_and_seed()
        _db_initialized = True


@app.before_request
def _init_on_first_request() -> None:
    if request.endpoint == "health":
        return
    ensure_initialized()


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint verifying CockroachDB connectivity."""
    try:
        with db.get_pool().connection() as conn:
            conn.execute("SELECT 1")
        return jsonify({"status": "ok", "database": "cockroachdb"}), 200
    except Exception as exc:
        logger.exception("Health check failed")
        return jsonify({"status": "error", "detail": str(exc)}), 503


@app.route("/googled15a12caf397fafa.html")
def google_site_verification():
    return Response("google-site-verification: googled15a12caf397fafa.html", mimetype="text/html")


@app.route("/robots.txt")
def robots_txt():
    body = "User-agent: *\nAllow: /\nDisallow: /mcp\nDisallow: /auth/\nSitemap: https://shiveshraj.onrender.com/sitemap.xml\n"
    return Response(body, mimetype="text/plain")


@app.route("/sitemap.xml")
def sitemap_xml():
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        '  <url><loc>https://shiveshraj.onrender.com/</loc><changefreq>weekly</changefreq><priority>1.0</priority></url>\n'
        '</urlset>\n'
    )
    return Response(xml, mimetype="application/xml")


@app.route("/")
def index():
    profile = db.get_profile() or db.DEFAULT_PROFILE
    skills = db.list_skills()
    projects = db.list_projects(page=1, limit=10)["projects"]
    experience = db.list_experience()
    education = db.list_education()
    return render_template(
        "index.html",
        profile=profile,
        skills=skills,
        projects=projects,
        experience=experience,
        education=education,
    )


@app.route("/api/profile", methods=["GET"])
def api_profile():
    profile = db.get_profile()
    if not profile:
        return jsonify({"error": "Profile not found"}), 404
    return jsonify(profile)


@app.route("/api/education", methods=["GET"])
def api_education():
    return jsonify({"education": db.list_education()})


@app.route("/api/experience", methods=["GET"])
def api_experience():
    return jsonify({"experience": db.list_experience()})


@app.route("/api/projects", methods=["GET"])
def api_projects():
    page = max(1, request.args.get("page", 1, type=int))
    limit = min(50, max(1, request.args.get("limit", 10, type=int)))
    return jsonify(db.list_projects(page=page, limit=limit))


@app.route("/api/skills", methods=["GET"])
def api_skills():
    return jsonify({"skills": db.list_skills()})


@app.route("/api/certificates", methods=["GET"])
def get_certificates():
    page = max(1, request.args.get("page", 1, type=int))
    limit = min(50, max(1, request.args.get("limit", 8, type=int)))
    return jsonify(db.list_certificates(page=page, limit=limit))


@app.route("/api/portfolio", methods=["GET"])
def api_portfolio():
    return jsonify(
        {
            "profile": db.get_profile(),
            "education": db.list_education(),
            "experience": db.list_experience(),
            "projects": db.list_projects()["projects"],
            "skills": db.list_skills(),
            "certificates": db.list_certificates()["certificates"],
        }
    )


@app.route("/api/contact", methods=["POST"])
def contact():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip()
    message = str(data.get("message", "")).strip()

    if not name or not email or not message:
        return jsonify({"error": "Name, email, and message are required."}), 400

    saved = db.create_message(name=name, email=email, message=message)
    mailer.send_contact_alert_async(saved)
    return jsonify({"success": True, "message": "Message sent successfully!", "id": saved["id"]})


if __name__ == "__main__":
    ensure_initialized()
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
