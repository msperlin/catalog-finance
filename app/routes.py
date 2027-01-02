"""Flask routes for humans and AI agents."""

from __future__ import annotations

from datetime import datetime, timezone
import gzip
import json
import time
import urllib.error
import urllib.request
from xml.sax.saxutils import escape as xml_escape

from flask import Blueprint, Response, abort, current_app, jsonify, render_template, request, send_from_directory

from app.loader import (
    REGION_LABELS,
    build_curl_example,
    build_mcp_client_configs,
    enrich_status_entry,
    filter_sources,
    find_related_crosswalks,
    find_related_mcp_servers,
    find_related_sources,
    find_source,
    get_all_regions,
    get_effective_bibtex,
    is_previewable_endpoint,
)
from app.mcp_server import MCP_TOOLS, PROTOCOL_VERSION, handle_mcp_request
from app.models import Catalog
from app.renderers import (
    render_atom_feed,
    render_concepts_markdown,
    render_full_markdown,
    render_llms_txt,
    render_openapi_spec,
    render_recipes_markdown,
    render_routing_markdown,
    render_source_markdown,
    render_topic_markdown,
)

bp = Blueprint("catalog", __name__)

_PREVIEW_CACHE: dict[tuple[str, int], tuple[float, dict]] = {}
_PREVIEW_TTL_SECONDS = 900  # 15 minutes
_PREVIEW_MAX_BYTES = 16384  # 16 KB
_PREVIEW_CACHE_MAX_ITEMS = 128
_PREVIEW_USER_AGENT = "CatalogFinancePreview/1.0 contact@msperlin.com"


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
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, HEAD, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Accept, Mcp-Session-Id"
    if request.path != "/mcp":
        response.headers.setdefault("Cache-Control", "public, max-age=300")

    accept_enc = request.headers.get("Accept-Encoding", "").lower()
    if (
        "gzip" in accept_enc
        and response.status_code == 200
        and not response.direct_passthrough
        and "Content-Encoding" not in response.headers
    ):
        body = response.get_data()
        if len(body) >= 1024:
            compressed = gzip.compress(body, compresslevel=6)
            if len(compressed) < len(body):
                response.set_data(compressed)
                response.headers["Content-Encoding"] = "gzip"
                response.headers["Content-Length"] = str(len(compressed))
                vary = response.headers.get("Vary", "")
                if "accept-encoding" not in vary.lower():
                    response.headers["Vary"] = f"{vary}, Accept-Encoding" if vary else "Accept-Encoding"
    return response


def _catalog_jsonld(catalog: Catalog, base_url: str, total_sources: int) -> list[dict]:
    return [
        {
            "@context": "https://schema.org",
            "@type": "DataCatalog",
            "name": catalog.meta.title,
            "description": catalog.meta.description,
            "url": f"{base_url}/",
            "creator": {
                "@type": "Person",
                "name": catalog.meta.maintainer,
                "url": catalog.meta.maintainer_url,
            },
            "dateModified": catalog.meta.last_verified,
            "numberOfItems": total_sources,
        }
    ]


def _build_source_payload(catalog: Catalog, topic, source) -> dict:
    payload = source.model_dump()
    payload["topic_slug"] = topic.slug
    payload["topic_title"] = topic.title
    bib, bib_gen = get_effective_bibtex(source, catalog.meta.last_verified)
    payload["effective_bibtex"] = bib
    payload["bibtex_generated"] = bib_gen
    payload["curl_example"] = build_curl_example(source)
    payload["previewable_indices"] = [
        idx for idx, ep in enumerate(source.endpoints) if is_previewable_endpoint(source, ep)
    ]
    payload["related_sources"] = find_related_sources(catalog, topic, source, limit=5)
    payload["related_crosswalks"] = find_related_crosswalks(catalog, source.id)
    related_mcps = find_related_mcp_servers(catalog, source)
    payload["related_mcp_servers"] = [m.model_dump() for m in related_mcps]
    payload["mcp_configs"] = build_mcp_client_configs(related_mcps) if related_mcps else None
    raw_st = (_status().get("sources") or {}).get(source.id)
    payload["health_status"] = enrich_status_entry(raw_st) if isinstance(raw_st, dict) else None
    return payload


@bp.route("/")
def index():
    """Serve slimmed HTML to browsers, or negotiate JSON/Markdown for AI agents."""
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
    mcp_configs = build_mcp_client_configs(catalog.mcp_servers)
    return render_template(
        "index.html",
        catalog=catalog,
        total_sources=total_sources,
        status=_status(),
        mcp_configs=mcp_configs,
        jsonld_scripts=_catalog_jsonld(catalog, _base_url(), total_sources),
    )


@bp.route("/llms.txt")
def llms_txt():
    catalog = _catalog()
    return _md_response(render_llms_txt(catalog, base_url=_base_url()))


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


@bp.route("/api/search-index.json")
def api_search_index():
    """Compact search index for the sitewide Cmd/Ctrl+K command palette."""
    catalog = _catalog()
    return jsonify(
        {
            "sources": [
                {
                    "id": s.id,
                    "name": s.name,
                    "region": s.region,
                    "auth": s.auth,
                    "topic_slug": t.slug,
                    "tags": s.tags[:8],
                    "summary": s.summary[:140],
                }
                for t in catalog.topics
                for s in t.sources
            ],
            "topics": [
                {"slug": t.slug, "title": t.title, "count": len(t.sources)}
                for t in catalog.topics
            ],
            "recipes": [
                {"slug": r.slug, "title": r.title, "region": r.region, "summary": r.summary[:120]}
                for r in catalog.recipes.recipes
            ],
            "concepts": [
                {"slug": c.slug, "title": c.title}
                for c in catalog.concepts.data_types
            ],
            "tutorials": [
                {"slug": tut.slug, "title": tut.title}
                for tut in catalog.tutorials.tutorials
            ],
            "routing": [
                {"need": r.need, "source": r.source, "region": r.region}
                for r in catalog.routing
            ],
            "tools": [
                {"title": "Quick-Routing Decision Matrix", "sub": "46 task-to-source cheat sheet rows", "href": "/routing"},
                {"title": "Coverage & Overlap Matrix", "sub": "Topic × Region heatmap & historical timeline", "href": "/coverage"},
                {"title": "Financial Identifier Crosswalks", "sub": "Ticker, CIK, CUSIP, FIGI, LEI, CNPJ", "href": "/crosswalks"},
                {"title": "Catalog MCP Server (/mcp)", "sub": "Connect AI agents via Streamable HTTP MCP", "href": "/mcp"},
                {"title": "Suggest a Data Source", "sub": "Interactive YAML generator & GitHub issue link", "href": "/suggest"},
                {"title": "Endpoint Health & Status", "sub": "Automated link & API verification dashboard", "href": "/status"},
            ],
        }
    )


@bp.route("/api/stack")
def api_stack():
    """Return full details, combined BibTeX, packages, and MCP configs for selected source IDs."""
    catalog = _catalog()
    raw_ids = request.args.get("ids", "")
    ids = [i.strip() for i in raw_ids.split(",") if i.strip()][:10]
    sources_out = []
    matched_mcps_by_key: dict[str, object] = {}
    status_map = _status().get("sources") or {}

    for sid in ids:
        found = find_source(catalog, sid)
        if not found:
            continue
        topic, src = found
        bib, bib_gen = get_effective_bibtex(src, catalog.meta.last_verified)
        raw_st = status_map.get(src.id)
        st = enrich_status_entry(raw_st) if isinstance(raw_st, dict) else None
        for m in find_related_mcp_servers(catalog, src):
            matched_mcps_by_key[m.slug or m.name] = m
        sources_out.append(
            {
                "id": src.id,
                "name": src.name,
                "topic_slug": topic.slug,
                "topic_title": topic.title,
                "region": src.region,
                "auth": src.auth,
                "auth_note": src.auth_note,
                "summary": src.summary,
                "coverage": src.coverage,
                "license": src.license,
                "redistribution": src.redistribution,
                "license_note": src.license_note,
                "frequency": src.frequency,
                "history_start": src.history_start,
                "survivorship_bias_free": src.survivorship_bias_free,
                "point_in_time": src.point_in_time,
                "access": src.access.model_dump(),
                "endpoints": [e.model_dump() for e in src.endpoints[:3]],
                "gotchas": src.gotchas,
                "effective_bibtex": bib,
                "bibtex_generated": bib_gen,
                "health_status": st,
            }
        )

    matched_mcps = list(matched_mcps_by_key.values())
    if not matched_mcps:
        regions = {r for s in sources_out for r in s["region"]}
        matched_mcps = [m for m in catalog.mcp_servers if any(r in regions for r in m.region)]

    return jsonify(
        {
            "count": len(sources_out),
            "sources": sources_out,
            "mcp_servers": [m.model_dump() for m in matched_mcps],
            "mcp_configs": build_mcp_client_configs(matched_mcps),
            "combined_bibtex": "\n\n".join(s["effective_bibtex"] for s in sources_out),
        }
    )


@bp.route("/api/preview")
def api_preview():
    """Fetch a bounded, cached live sample preview for an allowlisted catalog endpoint."""
    source_id = request.args.get("source_id", "").strip()
    idx_raw = request.args.get("endpoint_idx", "0").strip()
    if not source_id:
        return jsonify({"ok": False, "error": "Missing source_id parameter"}), 400
    try:
        endpoint_idx = int(idx_raw)
    except ValueError:
        return jsonify({"ok": False, "error": "Invalid endpoint_idx parameter"}), 400

    found = find_source(_catalog(), source_id)
    if not found:
        return jsonify({"ok": False, "error": f"Source not found: {source_id}"}), 404
    _, source = found
    if endpoint_idx < 0 or endpoint_idx >= len(source.endpoints):
        return jsonify({"ok": False, "error": "Endpoint index out of range"}), 404

    ep = source.endpoints[endpoint_idx]
    if not is_previewable_endpoint(source, ep):
        return jsonify({"ok": False, "error": "Endpoint is not eligible for live preview (must be concrete, non-binary, no-auth/user-agent HTTPS)."}), 400

    cache_key = (source.id, endpoint_idx)
    now = time.monotonic()
    cached = _PREVIEW_CACHE.get(cache_key)
    if cached and (now - cached[0]) < _PREVIEW_TTL_SECONDS:
        return jsonify({**cached[1], "cached": True})

    req = urllib.request.Request(ep.url, headers={"User-Agent": _PREVIEW_USER_AGENT})
    started = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            status_code = getattr(resp, "status", 200)
            content_type = resp.headers.get("Content-Type", "")
            raw = resp.read(_PREVIEW_MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        latency_ms = int((time.monotonic() - started) * 1000)
        return jsonify(
            {
                "ok": False,
                "status_code": exc.code,
                "latency_ms": latency_ms,
                "url": ep.url,
                "error": f"Remote endpoint returned HTTP {exc.code}.",
            }
        )
    except Exception as exc:
        latency_ms = int((time.monotonic() - started) * 1000)
        return jsonify(
            {
                "ok": False,
                "latency_ms": latency_ms,
                "url": ep.url,
                "error": f"Request failed: {type(exc).__name__}",
            }
        )

    latency_ms = int((time.monotonic() - started) * 1000)
    truncated = len(raw) > _PREVIEW_MAX_BYTES
    text = raw[:_PREVIEW_MAX_BYTES].decode("utf-8", errors="replace")
    fmt = "text"
    preview_text = text[:2400]
    if "json" in content_type.lower() or text.lstrip().startswith(("{", "[")):
        fmt = "json"
        if not truncated:
            try:
                parsed = json.loads(text)
                preview_text = json.dumps(parsed, indent=2, ensure_ascii=False)[:2400]
                if len(json.dumps(parsed, indent=2, ensure_ascii=False)) > 2400:
                    truncated = True
            except Exception:
                pass
    elif "csv" in content_type.lower() or ep.url.lower().endswith(".csv"):
        fmt = "csv"
        lines = text.splitlines()
        preview_text = "\n".join(lines[:15])
        if len(lines) > 15:
            truncated = True

    result = {
        "ok": True,
        "status_code": status_code,
        "content_type": content_type,
        "latency_ms": latency_ms,
        "format": fmt,
        "preview": preview_text,
        "truncated": truncated,
        "url": ep.url,
        "cached": False,
    }
    if len(_PREVIEW_CACHE) >= _PREVIEW_CACHE_MAX_ITEMS:
        oldest_key = min(_PREVIEW_CACHE, key=lambda k: _PREVIEW_CACHE[k][0])
        _PREVIEW_CACHE.pop(oldest_key, None)
    _PREVIEW_CACHE[cache_key] = (now, result)
    return jsonify(result)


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
    return jsonify(render_openapi_spec(_catalog(), base_url=_base_url()))


@bp.route("/routing")
def routing_page():
    catalog = _catalog()
    best = request.accept_mimetypes.best_match(
        ["text/html", "application/json", "text/markdown", "text/plain"],
        default="text/html",
    )
    if best == "application/json" and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]:
        return jsonify({"routing": [r.model_dump() for r in catalog.routing]})
    if best in ("text/markdown", "text/plain") and request.accept_mimetypes[best] > request.accept_mimetypes["text/html"]:
        return _md_response(render_routing_markdown(catalog))
    return render_template("routing.html", catalog=catalog)


@bp.route("/routing.json")
def routing_json():
    return jsonify({"routing": [r.model_dump() for r in _catalog().routing]})


@bp.route("/routing.md")
def routing_md():
    return _md_response(render_routing_markdown(_catalog()))


@bp.route("/suggest")
def suggest_page():
    return render_template("suggest.html", catalog=_catalog())


@bp.route("/feed.xml")
def feed_xml():
    xml = render_atom_feed(_catalog(), base_url=_base_url())
    return Response(xml, mimetype="application/atom+xml; charset=utf-8")


@bp.route("/mcp", methods=["GET", "POST", "OPTIONS"])
def mcp_endpoint():
    if request.method == "OPTIONS":
        return Response("", status=204)

    catalog = _catalog()
    base_url = _base_url()
    if request.method == "POST":
        payload = request.get_json(silent=True)
        resp_body, status_code = handle_mcp_request(payload, catalog, _status(), base_url=base_url)
        if resp_body is None:
            return Response("", status=status_code)
        return jsonify(resp_body), status_code

    # GET /mcp
    best = request.accept_mimetypes.best_match(
        ["text/html", "application/json"],
        default="text/html",
    )
    if best == "application/json" and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]:
        return jsonify(
            {
                "name": "catalog-finance",
                "title": catalog.meta.title,
                "protocolVersion": PROTOCOL_VERSION,
                "transport": "streamable-http",
                "endpoint": f"{base_url}/mcp",
                "tools": [t["name"] for t in MCP_TOOLS],
            }
        )
    return render_template("mcp.html", catalog=catalog, tools=MCP_TOOLS, mcp_url=f"{base_url}/mcp")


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
                h_state = ("ok" if val else "issue") if isinstance(val, bool) else str(val)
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
                    "url": (info or {}).get("url") or s.health_check_url or s.portal_url or (s.endpoints[0].url if s.endpoints else ""),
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
    """Build dynamic Topic x Region coverage matrix and historical timeline payload."""
    regions = get_all_regions(catalog)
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
        "region_labels": {r: REGION_LABELS.get(r, r) for r in regions},
        "current_year": datetime.now(timezone.utc).year,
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
    catalog = _catalog()
    best = request.accept_mimetypes.best_match(
        ["text/html", "application/json", "text/markdown", "text/plain"],
        default="text/html",
    )
    if best == "application/json" and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]:
        return jsonify(_build_source_payload(catalog, topic, source))
    if best in ("text/markdown", "text/plain") and request.accept_mimetypes[best] > request.accept_mimetypes["text/html"]:
        return _md_response(render_source_markdown(topic, source))

    related_recipes = [r for r in catalog.recipes.recipes if source.id in r.sources]
    raw_source_status = _status().get("sources", {}).get(source.id)
    source_status = enrich_status_entry(raw_source_status) if isinstance(raw_source_status, dict) else None
    effective_bibtex, bibtex_generated = get_effective_bibtex(source, catalog.meta.last_verified)
    related_sources = find_related_sources(catalog, topic, source, limit=5)
    related_crosswalks = find_related_crosswalks(catalog, source.id)
    related_mcp_servers = find_related_mcp_servers(catalog, source)
    curl_example = build_curl_example(source)
    previewable_indices = {
        idx for idx, ep in enumerate(source.endpoints) if is_previewable_endpoint(source, ep)
    }
    base = _base_url()
    jsonld_scripts = [
        {
            "@context": "https://schema.org",
            "@type": "Dataset",
            "name": source.name,
            "description": source.summary,
            "url": f"{base}/sources/{source.id}",
            "isAccessibleForFree": source.auth in ("no-auth", "user-agent", "free-key"),
            "spatialCoverage": source.region,
            "keywords": source.tags,
            "isPartOf": {"@type": "DataCatalog", "name": catalog.meta.title, "url": f"{base}/"},
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Catalog", "item": f"{base}/"},
                {"@type": "ListItem", "position": 2, "name": topic.title, "item": f"{base}/topics/{topic.slug}"},
                {"@type": "ListItem", "position": 3, "name": source.name, "item": f"{base}/sources/{source.id}"},
            ],
        },
    ]
    return render_template(
        "source.html",
        catalog=catalog,
        topic=topic,
        source=source,
        related_recipes=related_recipes,
        related_sources=related_sources,
        related_crosswalks=related_crosswalks,
        related_mcp_servers=related_mcp_servers,
        mcp_configs=build_mcp_client_configs(related_mcp_servers) if related_mcp_servers else None,
        effective_bibtex=effective_bibtex,
        bibtex_generated=bibtex_generated,
        curl_example=curl_example,
        previewable_indices=previewable_indices,
        source_status=source_status,
        status_checked_at=_status().get("checked_at"),
        jsonld_scripts=jsonld_scripts,
    )


@bp.route("/sources/<source_id>.md")
def source_md(source_id: str):
    topic, source = _find_source_or_404(source_id)
    return _md_response(render_source_markdown(topic, source))


@bp.route("/sources/<source_id>.json")
def source_json(source_id: str):
    topic, source = _find_source_or_404(source_id)
    return jsonify(_build_source_payload(_catalog(), topic, source))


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


@bp.route("/topics/<slug>")
def topic_page(slug: str):
    catalog = _catalog()
    topic = _find_topic(slug)
    best = request.accept_mimetypes.best_match(
        ["text/html", "application/json", "text/markdown", "text/plain"],
        default="text/html",
    )
    if best == "application/json" and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]:
        return jsonify(topic.model_dump())
    if best in ("text/markdown", "text/plain") and request.accept_mimetypes[best] > request.accept_mimetypes["text/html"]:
        return _md_response(render_topic_markdown(topic))

    idx = next((i for i, t in enumerate(catalog.topics) if t.slug == topic.slug), 0)
    prev_topic = catalog.topics[idx - 1] if idx > 0 else None
    next_topic = catalog.topics[idx + 1] if idx + 1 < len(catalog.topics) else None
    topic_source_ids = {s.id for s in topic.sources}
    related_recipes = [r for r in catalog.recipes.recipes if any(sid in topic_source_ids for sid in r.sources)]
    base = _base_url()
    jsonld_scripts = [
        {
            "@context": "https://schema.org",
            "@type": "DataCatalog",
            "name": f"{topic.title} — {catalog.meta.title}",
            "description": topic.description,
            "url": f"{base}/topics/{topic.slug}",
            "numberOfItems": len(topic.sources),
            "dataset": [
                {"@type": "Dataset", "name": s.name, "url": f"{base}/sources/{s.id}"}
                for s in topic.sources[:25]
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Catalog", "item": f"{base}/"},
                {"@type": "ListItem", "position": 2, "name": topic.title, "item": f"{base}/topics/{topic.slug}"},
            ],
        },
    ]
    return render_template(
        "topic.html",
        catalog=catalog,
        topic=topic,
        prev_topic=prev_topic,
        next_topic=next_topic,
        related_recipes=related_recipes,
        status=_status(),
        jsonld_scripts=jsonld_scripts,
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
        ("/routing", "0.9"),
        ("/coverage", "0.8"),
        ("/recipes", "0.8"),
        ("/concepts", "0.8"),
        ("/crosswalks", "0.8"),
        ("/tutorials", "0.8"),
        ("/mcp", "0.8"),
        ("/suggest", "0.6"),
        ("/status", "0.6"),
    ]
    for topic in catalog.topics:
        urls.append((f"/topics/{topic.slug}", "0.85"))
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
