"""Flask routes for humans and AI agents."""

from __future__ import annotations

from flask import Blueprint, Response, abort, current_app, jsonify, render_template, request, send_from_directory

from app.loader import filter_sources
from app.models import Catalog
from app.renderers import (
    render_concepts_markdown,
    render_full_markdown,
    render_llms_txt,
    render_topic_markdown,
)

bp = Blueprint("catalog", __name__)


def _catalog() -> Catalog:
    return current_app.config["CATALOG"]


def _md_response(content: str) -> Response:
    return Response(content, mimetype="text/markdown; charset=utf-8")


@bp.after_app_request
def add_agent_headers(response: Response) -> Response:
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, HEAD, OPTIONS"
    response.headers.setdefault("Cache-Control", "public, max-age=300")
    return response


@bp.route("/")
def index():
    """Serve HTML to browsers, or negotiate JSON/Markdown for AI agents."""
    catalog = _catalog()
    best = request.accept_mimetypes.best_match(
        ["text/html", "application/json", "text/markdown", "text/plain"],
        default="text/html",
    )
    if best == "application/json" and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]:
        return jsonify(catalog.model_dump())
    if best in ("text/markdown", "text/plain") and request.accept_mimetypes[best] > request.accept_mimetypes["text/html"]:
        return _md_response(render_full_markdown(catalog))

    total_sources = sum(len(t.sources) for t in catalog.topics)
    return render_template(
        "index.html",
        catalog=catalog,
        total_sources=total_sources,
    )


@bp.route("/llms.txt")
def llms_txt():
    catalog = _catalog()
    base_url = request.url_root.rstrip("/")
    return _md_response(render_llms_txt(catalog, base_url=base_url))


@bp.route("/llms-full.txt")
@bp.route("/CATALOG.md")
def llms_full_txt():
    return _md_response(render_full_markdown(_catalog()))


@bp.route("/catalog.json")
def catalog_json():
    return jsonify(_catalog().model_dump())


@bp.route("/catalog.schema.json")
def catalog_schema_json():
    return jsonify(Catalog.model_json_schema())


@bp.route("/api/sources")
def api_sources():
    catalog = _catalog()
    msperlin_param = request.args.get("msperlin", "").lower() in ("1", "true", "yes")
    items = filter_sources(
        catalog,
        region=request.args.get("region"),
        auth=request.args.get("auth"),
        topic=request.args.get("topic"),
        ecosystem=request.args.get("ecosystem"),
        msperlin_only=msperlin_param,
        q=request.args.get("q"),
    )
    return jsonify(
        {
            "count": len(items),
            "filters": {
                k: v
                for k, v in {
                    "region": request.args.get("region"),
                    "auth": request.args.get("auth"),
                    "topic": request.args.get("topic"),
                    "ecosystem": request.args.get("ecosystem"),
                    "msperlin": msperlin_param or None,
                    "q": request.args.get("q"),
                }.items()
                if v is not None
            },
            "sources": items,
        }
    )


@bp.route("/topics/<slug>.md")
def topic_md(slug: str):
    topic = _find_topic(slug)
    return _md_response(render_topic_markdown(topic))


@bp.route("/topics/<slug>.json")
def topic_json(slug: str):
    topic = _find_topic(slug)
    return jsonify(topic.model_dump())


@bp.route("/concepts")
def concepts_page():
    catalog = _catalog()
    best = request.accept_mimetypes.best_match(
        ["text/html", "application/json", "text/markdown", "text/plain"],
        default="text/html",
    )
    if best == "application/json" and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]:
        return jsonify(catalog.concepts.model_dump())
    if best in ("text/markdown", "text/plain") and request.accept_mimetypes[best] > request.accept_mimetypes["text/html"]:
        return _md_response(render_concepts_markdown(catalog.concepts))
    return render_template("concepts.html", catalog=catalog)


@bp.route("/concepts.md")
def concepts_md():
    return _md_response(render_concepts_markdown(_catalog().concepts))


@bp.route("/concepts.json")
def concepts_json():
    return jsonify(_catalog().concepts.model_dump())


@bp.route("/tutorials")
def tutorials_page():
    """Serve beginner tutorials for Python, R, and MCP agents."""
    catalog = _catalog()
    best = request.accept_mimetypes.best_match(
        ["text/html", "application/json"],
        default="text/html",
    )
    if best == "application/json" and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]:
        return jsonify(catalog.tutorials.model_dump())
    return render_template("tutorials.html", catalog=catalog)


@bp.route("/tutorials.json")
def tutorials_json():
    return jsonify(_catalog().tutorials.model_dump())


@bp.route("/favicon.ico")
def favicon():
    return send_from_directory(
        current_app.static_folder,
        "favicon.svg",
        mimetype="image/svg+xml",
    )


@bp.route("/healthz")
def healthz():
    catalog = _catalog()
    return jsonify(
        {
            "status": "ok",
            "topics": len(catalog.topics),
            "sources": sum(len(t.sources) for t in catalog.topics),
            "mcp_servers": len(catalog.mcp_servers),
        }
    )


def _find_topic(slug: str):
    for t in _catalog().topics:
        if t.slug == slug:
            return t
    abort(404)
