"""Flask routes for humans and AI agents."""

from __future__ import annotations

from xml.sax.saxutils import escape as xml_escape

from flask import Blueprint, Response, abort, current_app, jsonify, render_template, request, send_from_directory

from app.loader import enrich_status_entry, filter_sources, find_source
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


def _base_url() -> str:
    configured = current_app.config.get("SITE_URL", "").strip().rstrip("/")
    return configured or request.url_root.rstrip("/")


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
                "history_start": s.history_start,
                "license": s.license,
                "redistribution": s.redistribution,
                "license_note": s.license_note,
                "citation_bibtex": s.citation_bibtex,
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
    hb_raw = request.args.get("history_before", "").strip()
    history_before: int | None = int(hb_raw) if hb_raw.isdigit() else None
    items = filter_sources(
        catalog,
        region=request.args.get("region"),
        auth=request.args.get("auth"),
        topic=request.args.get("topic"),
        ecosystem=request.args.get("ecosystem"),
        frequency=request.args.get("frequency"),
        license=request.args.get("license"),
        redistribution=request.args.get("redistribution"),
        survivorship_bias_free=sbf_param,
        point_in_time=pit_param,
        history_before=history_before,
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
                    "license": request.args.get("license"),
                    "redistribution": request.args.get("redistribution"),
                    "survivorship_bias_free": sbf_param or None,
                    "point_in_time": pit_param or None,
                    "history_before": history_before,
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


@bp.route("/status")
def status_page():
    """Serve public endpoint health & freshness page (or JSON via content negotiation)."""
    st = _status()
    best = request.accept_mimetypes.best_match(
        ["text/html", "application/json"],
        default="text/html",
    )
    if best == "application/json" and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]:
        return jsonify(st)
    catalog = _catalog()
    status_map = st.get("sources") or {}
    history = st.get("history") or []
    rows = []
    healthy = 0
    notices = 0
    issues = 0
    unchecked = 0
    for t in catalog.topics:
        for s in t.sources:
            raw_info = status_map.get(s.id)
            if raw_info is None:
                info = None
                state = "unchecked"
                category = "unchecked"
                category_label = "Unchecked"
                category_hint = "No concrete portal or sample endpoint URL is configured for automated checks."
                unchecked += 1
            else:
                info = enrich_status_entry(raw_info)
                state = info["state"]
                category = info["category"]
                category_label = info["category_label"]
                category_hint = info["category_hint"]
                if state == "ok":
                    healthy += 1
                elif state == "notice":
                    notices += 1
                else:
                    issues += 1
            src_history = []
            for h in history:
                if not isinstance(h, dict):
                    continue
                h_sources = h.get("sources") or {}
                if s.id not in h_sources:
                    continue
                val = h_sources[s.id]
                if isinstance(val, bool):
                    h_state = "ok" if val else "issue"
                else:
                    h_state = str(val)
                src_history.append(
                    {
                        "checked_at": h.get("checked_at", ""),
                        "state": h_state,
                        "ok": h_state == "ok",
                    }
                )
            uptime_pct = (
                round(100 * sum(1 for item in src_history if item["state"] in ("ok", "notice")) / len(src_history))
                if src_history
                else None
            )
            rows.append(
                {
                    "id": s.id,
                    "name": s.name,
                    "topic_title": t.title,
                    "topic_slug": t.slug,
                    "region": s.region,
                    "portal_url": s.portal_url,
                    "state": state,
                    "category": category,
                    "category_label": category_label,
                    "category_hint": category_hint,
                    "url": (info or {}).get("url") or s.portal_url or (s.endpoints[0].url if s.endpoints else ""),
                    "detail": (info or {}).get("detail") or "Not yet checked",
                    "uptime_pct": uptime_pct,
                    "recent_checks": src_history[-12:],
                    "checks_count": len(src_history),
                }
            )
    recent_runs = []
    for h in reversed(history[-12:]):
        if not isinstance(h, dict):
            continue
        h_total = int(h.get("total") or 0)
        h_healthy = int(h.get("healthy") or 0)
        h_notices = int(h.get("notices") or 0)
        h_issues = int(h.get("issues") if h.get("issues") is not None else max(0, h_total - h_healthy - h_notices))
        pass_rate = round(100 * (h_healthy + h_notices) / h_total) if h_total > 0 else 0
        recent_runs.append(
            {
                "checked_at": h.get("checked_at", ""),
                "total": h_total,
                "healthy": h_healthy,
                "notices": h_notices,
                "issues": h_issues,
                "pass_rate": pass_rate,
            }
        )
    return render_template(
        "status.html",
        catalog=catalog,
        rows=rows,
        checked_at=st.get("checked_at"),
        recent_runs=recent_runs,
        history_count=len(history),
        summary={
            "total": len(rows),
            "healthy": healthy,
            "notices": notices,
            "issues": issues,
            "unchecked": unchecked,
        },
    )


@bp.route("/status.json")
def status_json():
    return jsonify(_status())


@bp.route("/crosswalks")
def crosswalks_page():
    """Serve standalone interactive identifier crosswalk finder (or JSON via content negotiation)."""
    catalog = _catalog()
    best = request.accept_mimetypes.best_match(
        ["text/html", "application/json"],
        default="text/html",
    )
    if best == "application/json" and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]:
        return jsonify({"crosswalks": [c.model_dump() for c in catalog.concepts.crosswalks]})
    return render_template("crosswalks.html", catalog=catalog)


@bp.route("/crosswalks.json")
def crosswalks_json():
    return jsonify({"crosswalks": [c.model_dump() for c in _catalog().concepts.crosswalks]})


def _build_coverage_payload(catalog: Catalog) -> dict:
    """Build Topic x Region coverage matrix and historical timeline payload."""
    regions = ["BR", "US", "GLOBAL", "EU"]
    topics_out = []
    sources_out = []
    matrix: dict[str, dict[str, list[str]]] = {}

    for t in catalog.topics:
        topics_out.append({"order": t.order, "slug": t.slug, "title": t.title, "description": t.description})
        matrix[t.slug] = {r: [] for r in regions}
        for s in t.sources:
            for r in regions:
                if r in s.region:
                    matrix[t.slug][r].append(s.id)
            sources_out.append(
                {
                    "id": s.id,
                    "name": s.name,
                    "topic_slug": t.slug,
                    "topic_title": t.title,
                    "topic_order": t.order,
                    "region": s.region,
                    "auth": s.auth,
                    "license": s.license,
                    "redistribution": s.redistribution,
                    "license_note": s.license_note,
                    "frequency": s.frequency,
                    "history_start": s.history_start,
                    "survivorship_bias_free": s.survivorship_bias_free,
                    "point_in_time": s.point_in_time,
                    "has_mcp": bool(s.access.mcp),
                    "has_python": bool(s.access.python),
                    "has_r": bool(s.access.r),
                    "summary": s.summary,
                }
            )

    starts = [s["history_start"] for s in sources_out if s["history_start"] is not None]
    return {
        "regions": regions,
        "topics": topics_out,
        "sources": sources_out,
        "matrix": matrix,
        "summary": {
            "total_sources": len(sources_out),
            "free_sources": sum(1 for s in sources_out if s["auth"] in ("no-auth", "user-agent", "free-key")),
            "redistributable_sources": sum(1 for s in sources_out if s["redistribution"] in ("allowed", "with-attribution")),
            "earliest_year": min(starts) if starts else None,
        },
    }


@bp.route("/coverage")
def coverage_page():
    """Serve visual Coverage & Overlap Matrix + History Timeline (or JSON via content negotiation)."""
    catalog = _catalog()
    payload = _build_coverage_payload(catalog)
    best = request.accept_mimetypes.best_match(
        ["text/html", "application/json"],
        default="text/html",
    )
    if best == "application/json" and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]:
        return jsonify(payload)
    return render_template("coverage.html", catalog=catalog, coverage_data=payload)


@bp.route("/coverage.json")
def coverage_json():
    return jsonify(_build_coverage_payload(_catalog()))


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
    raw_source_status = _status().get("sources", {}).get(source.id)
    source_status = enrich_status_entry(raw_source_status) if isinstance(raw_source_status, dict) else None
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


@bp.route("/robots.txt")
def robots_txt():
    base_url = _base_url()
    body = (
        "User-agent: *\n"
        "Allow: /\n"
        "\n"
        f"Sitemap: {base_url}/sitemap.xml\n"
    )
    return Response(body, mimetype="text/plain; charset=utf-8")


@bp.route("/sitemap.xml")
def sitemap_xml():
    catalog = _catalog()
    base_url = _base_url()
    lastmod = (catalog.meta.last_verified or "").strip()

    urls: list[tuple[str, str]] = [
        ("/", "1.0"),
        ("/coverage", "0.8"),
        ("/recipes", "0.8"),
        ("/concepts", "0.8"),
        ("/crosswalks", "0.8"),
        ("/tutorials", "0.8"),
        ("/status", "0.6"),
    ]
    for topic in catalog.topics:
        for source in topic.sources:
            urls.append((f"/sources/{source.id}", "0.7"))

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path, priority in urls:
        loc = xml_escape(f"{base_url}{path}")
        lines.append("  <url>")
        lines.append(f"    <loc>{loc}</loc>")
        if lastmod:
            lines.append(f"    <lastmod>{xml_escape(lastmod)}</lastmod>")
        lines.append(f"    <priority>{priority}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>\n")

    return Response("\n".join(lines), mimetype="application/xml; charset=utf-8")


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
