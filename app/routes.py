"""Flask routes for humans and AI agents."""

from __future__ import annotations

from flask import Blueprint, Response, abort, current_app, jsonify, render_template, request, send_from_directory

from app.loader import filter_sources, find_source
from app.models import Catalog
from app.renderers import (
    render_concepts_markdown,
    render_full_markdown,
    render_llms_txt,
    render_openapi_spec,
    render_recipes_markdown,
    render_source_markdown,
    render_topic_markdown,
)

bp = Blueprint("catalog", __name__)


def _catalog() -> Catalog:
    return current_app.config["CATALOG"]


def _status() -> dict:
    return current_app.config.get("STATUS", {"checked_at": None, "sources": {}})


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
    bootstrap_data = {
        "sources": [
            {
                "id": s.id,
                "name": s.name,
                "topic_slug": t.slug,
                "topic_title": t.title,
                "region": s.region,
                "auth": s.auth,
                "auth_note": s.auth_note,
                "summary": s.summary,
                "coverage": s.coverage,
                "frequency": s.frequency,
                "survivorship_bias_free": s.survivorship_bias_free,
                "point_in_time": s.point_in_time,
                "portal_url": s.portal_url,
                "access": s.access.model_dump(),
                "endpoints": [e.model_dump() for e in s.endpoints],
                "gotchas": s.gotchas,
            }
            for t in catalog.topics
            for s in t.sources
        ],
        "mcp_servers": [m.model_dump() for m in catalog.mcp_servers],
        "topics": [{"slug": t.slug, "title": t.title} for t in catalog.topics],
        "recipes": [{"slug": r.slug, "title": r.title, "summary": r.summary} for r in catalog.recipes.recipes],
        "concepts": [{"slug": c.slug, "title": c.title} for c in catalog.concepts.data_types],
        "tutorials": [{"slug": tut.slug, "title": tut.title} for tut in catalog.tutorials.tutorials],
    }
    return render_template(
        "index.html",
        catalog=catalog,
        total_sources=total_sources,
        status=_status(),
        bootstrap_data=bootstrap_data,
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
    sbf_param = request.args.get("survivorship_bias_free", "").lower() in ("1", "true", "yes")
    pit_param = request.args.get("point_in_time", "").lower() in ("1", "true", "yes")
    items = filter_sources(
        catalog,
        region=request.args.get("region"),
        auth=request.args.get("auth"),
        topic=request.args.get("topic"),
        ecosystem=request.args.get("ecosystem"),
        frequency=request.args.get("frequency"),
        survivorship_bias_free=sbf_param,
        point_in_time=pit_param,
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
                    "frequency": request.args.get("frequency"),
                    "survivorship_bias_free": sbf_param or None,
                    "point_in_time": pit_param or None,
                    "msperlin": msperlin_param or None,
                    "q": request.args.get("q"),
                }.items()
                if v is not None
            },
            "sources": items,
        }
    )


@bp.route("/openapi.json")
def openapi_json():
    base_url = request.url_root.rstrip("/")
    return jsonify(render_openapi_spec(_catalog(), base_url=base_url))


@bp.route("/status.json")
def status_json():
    return jsonify(_status())


@bp.route("/sources/<source_id>")
def source_page(source_id: str):
    topic, source = _find_source_or_404(source_id)
    best = request.accept_mimetypes.best_match(
        ["text/html", "application/json", "text/markdown", "text/plain"],
        default="text/html",
    )
    if best == "application/json" and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]:
        payload = source.model_dump()
        payload["topic_slug"] = topic.slug
        payload["topic_title"] = topic.title
        return jsonify(payload)
    if best in ("text/markdown", "text/plain") and request.accept_mimetypes[best] > request.accept_mimetypes["text/html"]:
        return _md_response(render_source_markdown(topic, source))

    catalog = _catalog()
    related_recipes = [r for r in catalog.recipes.recipes if source.id in r.sources]
    source_status = _status().get("sources", {}).get(source.id)
    return render_template(
        "source.html",
        catalog=catalog,
        topic=topic,
        source=source,
        related_recipes=related_recipes,
        source_status=source_status,
        status_checked_at=_status().get("checked_at"),
    )


@bp.route("/sources/<source_id>.md")
def source_md(source_id: str):
    topic, source = _find_source_or_404(source_id)
    return _md_response(render_source_markdown(topic, source))


@bp.route("/sources/<source_id>.json")
def source_json(source_id: str):
    topic, source = _find_source_or_404(source_id)
    payload = source.model_dump()
    payload["topic_slug"] = topic.slug
    payload["topic_title"] = topic.title
    return jsonify(payload)


@bp.route("/recipes")
def recipes_page():
    catalog = _catalog()
    best = request.accept_mimetypes.best_match(
        ["text/html", "application/json", "text/markdown", "text/plain"],
        default="text/html",
    )
    if best == "application/json" and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]:
        return jsonify(catalog.recipes.model_dump())
    if best in ("text/markdown", "text/plain") and request.accept_mimetypes[best] > request.accept_mimetypes["text/html"]:
        return _md_response(render_recipes_markdown(catalog.recipes))
    source_lookup = {s.id: s.name for t in catalog.topics for s in t.sources}
    return render_template("recipes.html", catalog=catalog, source_lookup=source_lookup)


@bp.route("/recipes.md")
def recipes_md():
    return _md_response(render_recipes_markdown(_catalog().recipes))


@bp.route("/recipes.json")
def recipes_json():
    return jsonify(_catalog().recipes.model_dump())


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


def _find_source_or_404(source_id: str):
    found = find_source(_catalog(), source_id)
    if not found:
        abort(404)
    return found
