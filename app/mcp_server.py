"""Zero-dependency read-only MCP Streamable HTTP server (JSON-RPC 2.0)."""

from __future__ import annotations

import json
from typing import Any

from app.loader import (
    build_mcp_client_configs,
    enrich_status_entry,
    filter_sources,
    find_related_crosswalks,
    find_related_mcp_servers,
    find_related_sources,
    find_source,
    get_all_regions,
    get_effective_bibtex,
)
from app.models import Catalog
from app.renderers import (
    render_concepts_markdown,
    render_llms_txt,
    render_recipes_markdown,
    render_routing_markdown,
    render_topic_markdown,
)

PROTOCOL_VERSION = "2025-03-26"

MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "search_sources",
        "description": "Search and filter curated public financial and economic data sources across regions, topics, auth levels, ecosystems, frequencies, and research metadata.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "q": {"type": "string", "description": "Free-text query (e.g., 'yield curve', 'sec', 'fii', 'options')."},
                "region": {"type": "string", "description": "Region code (e.g., BR, US, EU, GLOBAL, UK, JP, KR, CA)."},
                "topic": {"type": "string", "description": "Topic slug (e.g., equities, corporate-filings, fixed-income, macro-central-banks)."},
                "auth": {"type": "string", "enum": ["no-auth", "user-agent", "free-key", "freemium", "paid"]},
                "ecosystem": {"type": "string", "enum": ["python", "r", "mcp", "direct"]},
                "frequency": {"type": "string", "enum": ["tick", "intraday", "daily", "weekly", "monthly", "quarterly", "annual", "event-driven", "snapshot"]},
                "survivorship_bias_free": {"type": "boolean"},
                "point_in_time": {"type": "boolean"},
                "license": {"type": "string", "enum": ["public-domain", "open-data", "academic-research", "personal-non-commercial", "commercial-restricted"]},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 15},
            },
        },
    },
    {
        "name": "get_source",
        "description": "Get full metadata, endpoints, Python/R/MCP quick-start examples, gotchas, BibTeX citation, alternatives, and health status for a single catalog source ID.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "source_id": {"type": "string", "description": "Source ID (e.g., 'sec-edgar', 'cvm-open-data', 'fred')."},
            },
            "required": ["source_id"],
        },
    },
    {
        "name": "recommend_data_stack",
        "description": "Given a natural-language research goal (e.g., 'Brazilian event study' or 'US corporate bond spreads'), recommend matching routing rows, data sources, identifier crosswalks, and research recipes.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "goal": {"type": "string", "description": "Describe what you want to analyze or build."},
                "region": {"type": "string", "description": "Optional region filter (BR, US, EU, GLOBAL, UK, JP, KR, CA)."},
                "free_only": {"type": "boolean", "default": False},
            },
            "required": ["goal"],
        },
    },
    {
        "name": "find_crosswalk",
        "description": "Find free public identifier crosswalk bridges (Ticker, CIK, CUSIP, ISIN, FIGI, LEI, CD_CVM, CNPJ) with starter Python code.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "region": {"type": "string", "description": "Optional region (US, BR, GLOBAL)."},
                "from_id": {"type": "string", "description": "Identifier you currently have (e.g., 'ticker', 'cusip', 'cnpj')."},
                "to_id": {"type": "string", "description": "Identifier you need (e.g., 'cik', 'figi', 'lei', 'cd_cvm')."},
            },
        },
    },
    {
        "name": "get_recipe",
        "description": "List available multi-source empirical finance recipes or retrieve full Python, R, and AI Agent prompt code for a specific recipe slug.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string", "description": "Optional recipe slug (omit to list all recipes)."},
            },
        },
    },
    {
        "name": "generate_mcp_config",
        "description": "Generate ready-to-paste MCP server configuration for Claude Desktop, Cursor, VS Code, or Claude Code CLI, optionally filtered by region.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "region": {"type": "string", "description": "Optional region code (e.g., BR, US, GLOBAL, KR, EU)."},
                "client": {"type": "string", "enum": ["all", "claude_desktop", "cursor", "vscode", "claude_code"], "default": "all"},
            },
        },
    },
]


def _text_result(req_id: Any, payload: Any, *, is_error: bool = False) -> dict[str, Any]:
    text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False, indent=2)
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "result": {
            "content": [{"type": "text", "text": text}],
            "isError": is_error,
        },
    }


def _rpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": code, "message": message},
    }


def _call_tool(
    name: str,
    args: dict[str, Any],
    catalog: Catalog,
    status: dict[str, Any],
) -> tuple[Any, bool]:
    if name == "search_sources":
        items = filter_sources(
            catalog,
            region=args.get("region"),
            auth=args.get("auth"),
            topic=args.get("topic"),
            ecosystem=args.get("ecosystem"),
            frequency=args.get("frequency"),
            license=args.get("license"),
            survivorship_bias_free=bool(args.get("survivorship_bias_free")),
            point_in_time=bool(args.get("point_in_time")),
            q=args.get("q"),
        )
        limit = max(1, min(50, int(args.get("limit") or 15)))
        compact = [
            {
                "id": s["id"],
                "name": s["name"],
                "topic_slug": s["topic_slug"],
                "region": s["region"],
                "auth": s["auth"],
                "summary": s["summary"],
                "frequency": s["frequency"],
                "history_start": s["history_start"],
                "survivorship_bias_free": s["survivorship_bias_free"],
                "python": s["access"]["python"],
                "r": s["access"]["r"],
                "mcp": s["access"]["mcp"],
                "portal_url": s["portal_url"],
            }
            for s in items[:limit]
        ]
        return {
            "total_matches": len(items),
            "returned": len(compact),
            "available_regions": get_all_regions(catalog),
            "sources": compact,
        }, False

    if name == "get_source":
        source_id = str(args.get("source_id") or "").strip()
        if not source_id:
            return {"error": "Missing required argument: source_id"}, True
        found = find_source(catalog, source_id)
        if not found:
            return {"error": f"Source not found: {source_id}"}, True
        topic, source = found
        bib, bib_gen = get_effective_bibtex(source, catalog.meta.last_verified)
        raw_st = (status.get("sources") or {}).get(source.id)
        payload = source.model_dump()
        payload["topic_slug"] = topic.slug
        payload["topic_title"] = topic.title
        payload["effective_bibtex"] = bib
        payload["bibtex_generated"] = bib_gen
        payload["health_status"] = enrich_status_entry(raw_st) if isinstance(raw_st, dict) else None
        payload["alternatives"] = find_related_sources(catalog, topic, source, limit=4)
        payload["related_crosswalks"] = find_related_crosswalks(catalog, source.id)
        payload["related_mcp_servers"] = [m.model_dump() for m in find_related_mcp_servers(catalog, source)]
        return payload, False

    if name == "recommend_data_stack":
        goal = str(args.get("goal") or "").strip()
        if not goal:
            return {"error": "Missing required argument: goal"}, True
        region = str(args.get("region") or "").strip().upper() or None
        free_only = bool(args.get("free_only"))
        tokens = [t for t in goal.lower().split() if len(t) >= 2]
        free_auth = {"no-auth", "user-agent", "free-key"}

        def score_text(text: str) -> int:
            low = text.lower()
            return sum(1 for tok in tokens if tok in low)

        routing_hits = []
        for r in catalog.routing:
            sc = score_text(f"{r.need} {r.source} {r.region} {r.r} {r.python} {r.mcp}")
            if region and region not in r.region.upper():
                continue
            if sc > 0:
                routing_hits.append((sc, r.model_dump()))
        routing_hits.sort(key=lambda x: -x[0])

        source_hits = []
        for t in catalog.topics:
            for s in t.sources:
                if region and region not in [x.upper() for x in s.region]:
                    continue
                if free_only and s.auth not in free_auth:
                    continue
                sc = score_text(f"{s.id} {s.name} {s.summary} {s.coverage} {' '.join(s.tags)} {t.title}")
                if sc > 0:
                    source_hits.append((sc, {
                        "id": s.id,
                        "name": s.name,
                        "topic_slug": t.slug,
                        "region": s.region,
                        "auth": s.auth,
                        "summary": s.summary,
                        "python": s.access.python,
                        "r": s.access.r,
                        "mcp": s.access.mcp,
                    }))
        source_hits.sort(key=lambda x: -x[0])

        recipe_hits = []
        for rec in catalog.recipes.recipes:
            if region and region not in [x.upper() for x in rec.region]:
                continue
            sc = score_text(f"{rec.title} {rec.summary} {rec.question} {' '.join(rec.sources)}")
            if sc > 0:
                recipe_hits.append((sc, {
                    "slug": rec.slug,
                    "title": rec.title,
                    "region": rec.region,
                    "sources": rec.sources,
                    "summary": rec.summary,
                }))
        recipe_hits.sort(key=lambda x: -x[0])

        return {
            "goal": goal,
            "region": region,
            "routing_matches": [item for _, item in routing_hits[:5]],
            "recommended_sources": [item for _, item in source_hits[:8]],
            "matching_recipes": [item for _, item in recipe_hits[:3]],
        }, False

    if name == "find_crosswalk":
        reg = str(args.get("region") or "").strip().upper()
        from_q = str(args.get("from_id") or "").strip().lower()
        to_q = str(args.get("to_id") or "").strip().lower()
        matches = []
        for cw in catalog.concepts.crosswalks:
            if reg and cw.region.upper() != reg and cw.region.upper() != "GLOBAL":
                continue
            if from_q and from_q not in cw.from_id.lower() and not cw.from_id.lower().startswith("any"):
                continue
            if to_q and to_q not in cw.to_id.lower() and "unified" not in cw.to_id.lower():
                continue
            matches.append(cw.model_dump())
        return {"count": len(matches), "crosswalks": matches}, False

    if name == "get_recipe":
        slug = str(args.get("slug") or "").strip().lower()
        if not slug:
            return {
                "count": len(catalog.recipes.recipes),
                "recipes": [
                    {
                        "slug": r.slug,
                        "title": r.title,
                        "region": r.region,
                        "difficulty": r.difficulty,
                        "sources": r.sources,
                        "summary": r.summary,
                    }
                    for r in catalog.recipes.recipes
                ],
            }, False
        for r in catalog.recipes.recipes:
            if r.slug.lower() == slug:
                return r.model_dump(), False
        return {"error": f"Recipe not found: {slug}"}, True

    if name == "generate_mcp_config":
        reg = str(args.get("region") or "").strip().upper()
        client = str(args.get("client") or "all").strip().lower()
        servers = [
            m for m in catalog.mcp_servers
            if not reg or reg in [x.upper() for x in m.region]
        ]
        configs = build_mcp_client_configs(servers)
        if client in configs:
            return {"region": reg or "ALL", "count": len(servers), "client": client, "config": configs[client]}, False
        return {"region": reg or "ALL", "count": len(servers), "configs": configs}, False

    return {"error": f"Unknown tool: {name}"}, True


def _list_resources(catalog: Catalog) -> list[dict[str, Any]]:
    resources = [
        {"uri": "catalog://llms.txt", "name": "LLM Index (llms.txt)", "mimeType": "text/markdown"},
        {"uri": "catalog://routing", "name": "Quick-Routing Decision Matrix", "mimeType": "text/markdown"},
        {"uri": "catalog://concepts", "name": "Concepts & Identifier Crosswalks", "mimeType": "text/markdown"},
        {"uri": "catalog://recipes", "name": "Research Recipes", "mimeType": "text/markdown"},
    ]
    for t in catalog.topics:
        resources.append(
            {"uri": f"catalog://topics/{t.slug}", "name": f"{t.order}. {t.title}", "mimeType": "text/markdown"}
        )
    return resources


def _read_resource(uri: str, catalog: Catalog, base_url: str) -> str | None:
    if uri == "catalog://llms.txt":
        return render_llms_txt(catalog, base_url=base_url)
    if uri == "catalog://routing":
        return render_routing_markdown(catalog)
    if uri == "catalog://concepts":
        return render_concepts_markdown(catalog.concepts)
    if uri == "catalog://recipes":
        return render_recipes_markdown(catalog.recipes)
    if uri.startswith("catalog://topics/"):
        slug = uri.split("catalog://topics/", 1)[1].strip()
        for t in catalog.topics:
            if t.slug == slug:
                return render_topic_markdown(t)
    return None


def handle_mcp_request(
    payload: Any,
    catalog: Catalog,
    status: dict[str, Any],
    base_url: str = "",
) -> tuple[dict[str, Any] | None, int]:
    """Process a single JSON-RPC 2.0 MCP message and return (response_dict | None, http_status)."""
    if not isinstance(payload, dict):
        return _rpc_error(None, -32600, "Invalid JSON-RPC request"), 400

    req_id = payload.get("id")
    method = payload.get("method")
    params = payload.get("params") if isinstance(payload.get("params"), dict) else {}

    if not isinstance(method, str) or not method:
        return _rpc_error(req_id, -32600, "Missing or invalid method"), 400

    if method.startswith("notifications/"):
        return None, 202

    if method == "initialize":
        return (
            {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {
                        "tools": {},
                        "resources": {},
                    },
                    "serverInfo": {
                        "name": "catalog-finance",
                        "title": catalog.meta.title,
                        "version": catalog.meta.last_verified,
                    },
                },
            },
            200,
        )

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}, 200

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}, 200

    if method == "tools/call":
        tool_name = params.get("name")
        tool_args = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        if not isinstance(tool_name, str) or not tool_name:
            return _rpc_error(req_id, -32602, "Missing tool name"), 400
        try:
            result_data, is_error = _call_tool(tool_name, tool_args, catalog, status)
        except Exception as exc:
            return _text_result(req_id, {"error": str(exc)}, is_error=True), 200
        return _text_result(req_id, result_data, is_error=is_error), 200

    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": _list_resources(catalog)}}, 200

    if method == "resources/read":
        uri = params.get("uri")
        if not isinstance(uri, str) or not uri:
            return _rpc_error(req_id, -32602, "Missing resource uri"), 400
        text = _read_resource(uri, catalog, base_url)
        if text is None:
            return _rpc_error(req_id, -32002, f"Resource not found: {uri}"), 404
        return (
            {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"contents": [{"uri": uri, "mimeType": "text/markdown", "text": text}]},
            },
            200,
        )

    return _rpc_error(req_id, -32601, f"Method not found: {method}"), 200
