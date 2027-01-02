"""Render llms.txt, per-topic Markdown, and full CATALOG.md from the Catalog model."""

from __future__ import annotations

from typing import Any
from xml.sax.saxutils import escape as xml_escape

from app.loader import get_all_regions, get_effective_bibtex
from app.models import Catalog, ConceptsGuide, DataSource, RecipesGuide, Topic


def _fmt_regions(regions: list[str]) -> str:
    return " ".join(f"`[{r}]`" for r in regions)


def render_llms_txt(catalog: Catalog, base_url: str = "") -> str:
    base = base_url.rstrip("/")
    lines = [
        f"# {catalog.meta.title}",
        "",
        f"> {catalog.meta.description}",
        "",
        f"Maintainer: {catalog.meta.maintainer} ({catalog.meta.maintainer_url})  ",
        f"Last verified: {catalog.meta.last_verified}",
        "",
        "## Agent Endpoints",
        "",
        f"- [Full Catalog (Markdown)]({base}/llms-full.txt): Complete catalog in a single Markdown document.",
        f"- [Full Catalog (JSON)]({base}/catalog.json): Typed machine-readable JSON for all topics, endpoints, concepts, recipes, and MCPs.",
        f"- [JSON Schema]({base}/catalog.schema.json): JSON Schema describing `/catalog.json`.",
        f"- [OpenAPI 3.1 Spec]({base}/openapi.json): Machine-readable API specification for tool-calling agents and custom GPTs.",
        f"- [Catalog MCP Server (Streamable HTTP)]({base}/mcp): Read-only MCP endpoint with 6 tools (`search_sources`, `get_source`, `recommend_data_stack`, `find_crosswalk`, `get_recipe`, `generate_mcp_config`).",
        f"- [Quick-Routing Decision Matrix]({base}/routing) ([Markdown]({base}/routing.md) · [JSON]({base}/routing.json)): 46-row task-to-source routing table.",
        f"- [Search / Filter API]({base}/api/sources): Filterable JSON endpoint (`?region=BR&auth=no-auth&ecosystem=mcp&topic=corporate-filings&frequency=daily&license=open-data&redistribution=allowed&survivorship_bias_free=true&q=sec`).",
        f"- [Coverage & Overlap Matrix]({base}/coverage) ([JSON]({base}/coverage.json)): Visual Topic × Region coverage matrix and historical start-year timeline across all sources.",
        f"- [Single Source Slice]({base}/sources/sec-edgar.md) ([JSON]({base}/sources/sec-edgar.json)): Fetch a single source by ID (`/sources/<id>.md` or `.json`).",
        f"- [Research Recipes (Markdown)]({base}/recipes.md) ([JSON]({base}/recipes.json)): Multi-source empirical finance workflows with Python, R, and AI prompts.",
        f"- [Concepts & Identifier Crosswalks (Markdown)]({base}/concepts.md) ([JSON]({base}/concepts.json)): Financial data types, empirical research designs, data hygiene rules, and ID crosswalks (interactive finder at `{base}/crosswalks`).",
        f"- [Suggest a Source (YAML Generator)]({base}/suggest): Interactive form to generate schema-valid YAML contributions.",
        f"- [Atom Update Feed]({base}/feed.xml): Subscribe to catalog updates and new research recipes.",
        f"- [Endpoint Health Status]({base}/status) ([JSON]({base}/status.json)): Latest automated link/endpoint verification status.",
        "",
        "## Topics (Markdown & JSON)",
        "",
    ]
    for topic in catalog.topics:
        lines.append(
            f"- [{topic.order}. {topic.title}]({base}/topics/{topic.slug}.md) "
            f"([JSON]({base}/topics/{topic.slug}.json)): {topic.description}"
        )
    lines.extend(
        [
            "",
            "## Agent Usage Rules",
            "",
        ]
    )
    for rule in catalog.meta.agent_rules:
        lines.append(f"- {rule}")
    lines.append("")
    return "\n".join(lines)


def _render_source_md(s: DataSource) -> list[str]:
    badge = f"{_fmt_regions(s.region)} · `{s.auth}`"
    if s.msperlin:
        badge += " · `msperlin`"
    lines = [f"### {s.name} {badge}", "", s.summary]
    if s.coverage:
        lines.append(f"- **Coverage:** {s.coverage}")
    meta_flags: list[str] = []
    if s.frequency:
        meta_flags.append("Frequency: " + ", ".join(s.frequency))
    if s.history_start is not None:
        meta_flags.append(f"History from: {s.history_start}")
    if s.survivorship_bias_free is True:
        meta_flags.append("Survivorship-bias-free: Yes")
    elif s.survivorship_bias_free is False:
        meta_flags.append("Survivorship-bias-free: No")
    if s.point_in_time is True:
        meta_flags.append("Point-in-time: Yes")
    if meta_flags:
        lines.append("- **Research Metadata:** " + " · ".join(meta_flags))
    if s.license or s.redistribution or s.license_note:
        lic_parts = []
        if s.license:
            lic_parts.append(f"`{s.license}`")
        if s.redistribution:
            lic_parts.append(f"redistribution: `{s.redistribution}`")
        lic_str = " · ".join(lic_parts)
        if s.license_note:
            lic_str = f"{lic_str} — {s.license_note}" if lic_str else s.license_note
        lines.append(f"- **License:** {lic_str}")
    if s.auth_note:
        lines.append(f"- **Auth / Rate Limit:** {s.auth_note}")
    if s.portal_url:
        lines.append(f"- **Portal / Repo:** {s.portal_url}")
    if s.endpoints:
        lines.append("")
        lines.append("| Endpoint | URL | Notes |")
        lines.append("| --- | --- | --- |")
        for ep in s.endpoints:
            lines.append(f"| {ep.label} | `{ep.url}` | {ep.notes or '—'} |")
        lines.append("")
    if s.key_series:
        lines.append("- **Key Series IDs:** " + " · ".join(f"`{k}`" for k in s.key_series))
    if s.access.r:
        lines.append("- **R:** " + " · ".join(s.access.r))
    if s.access.python:
        lines.append("- **Python:** " + " · ".join(s.access.python))
    if s.access.mcp:
        lines.append("- **MCP:** " + " · ".join(s.access.mcp))
    if s.gotchas:
        lines.append("- **Gotchas:**")
        for g in s.gotchas:
            lines.append(f"  - {g}")
    lines.append("")
    return lines


def render_concepts_markdown(concepts: ConceptsGuide) -> str:
    lines = [
        f"## {concepts.title}",
        "",
    ]
    if concepts.subtitle:
        lines.append(f"*{concepts.subtitle}*")
        lines.append("")
    if concepts.intro:
        lines.append(concepts.intro)
        lines.append("")

    if concepts.data_types:
        lines.extend(["### Types of Financial & Economic Data", ""])
        for dt in concepts.data_types:
            lines.append(f"#### {dt.title} (`{dt.frequency}`)")
            lines.append("")
            lines.append(f"*{dt.tagline}* {dt.what_it_is}")
            lines.append("")
            if dt.variables:
                lines.append("- **Typical Variables:** " + "; ".join(dt.variables))
            if dt.research_uses:
                lines.append("- **Research Uses:**")
                for use in dt.research_uses:
                    lines.append(f"  - {use}")
            if dt.pitfalls:
                lines.append("- **Common Pitfalls:**")
                for pitfall in dt.pitfalls:
                    lines.append(f"  - {pitfall}")
            lines.append("")

    if concepts.research_designs:
        lines.extend(
            [
                "### Common Empirical Research Designs",
                "",
                "| Research Design | Core Question | Typical Methods | Data Needed | Example |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for rd in concepts.research_designs:
            needed = ", ".join(rd.data_needed)
            lines.append(
                f"| **{rd.name}** | {rd.core_question} | {rd.typical_methods} | {needed} | {rd.example} |"
            )
        lines.append("")

    if concepts.hygiene_rules:
        lines.extend(["### Data Hygiene Checklist for Graduate Research", ""])
        for rule in concepts.hygiene_rules:
            lines.append(f"- **{rule.title}:** {rule.explanation}")
        lines.append("")

    if concepts.crosswalks:
        lines.extend(
            [
                "### Financial Identifier Crosswalks",
                "",
                "| Region | From ID | To ID | Bridge Source | Auth | Notes |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for cw in concepts.crosswalks:
            lines.append(
                f"| `{cw.region}` | {cw.from_id} | {cw.to_id} | {cw.bridge_source} | `{cw.auth}` | {cw.notes} |"
            )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_source_markdown(topic: Topic, source: DataSource) -> str:
    lines = [
        f"# {source.name}",
        "",
        f"> Topic: **{topic.title}** (`{topic.slug}`) · ID: `{source.id}`",
        "",
    ]
    lines.extend(_render_source_md(source))
    if source.examples.python:
        lines.extend(["#### Quick-Start Example (Python)", "", "```python", source.examples.python.rstrip(), "```", ""])
    if source.examples.r:
        lines.extend(["#### Quick-Start Example (R)", "", "```r", source.examples.r.rstrip(), "```", ""])
    if source.examples.mcp:
        lines.extend(["#### Quick-Start Example (MCP / AI Agent)", "", "```text", source.examples.mcp.rstrip(), "```", ""])
    bib, _ = get_effective_bibtex(source)
    if bib:
        lines.extend(["#### Academic Citation (BibTeX)", "", "```bibtex", bib.rstrip(), "```", ""])
    return "\n".join(lines).rstrip() + "\n"


def render_routing_markdown(catalog: Catalog) -> str:
    lines = [
        "## Agent Quick-Routing Decision Matrix",
        "",
        "| What You Need | Best Public Source | Region | Auth | R | Python | MCP |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in catalog.routing:
        lines.append(
            f"| {row.need} | {row.source} | `{row.region}` | `{row.auth}` | {row.r} | {row.python} | {row.mcp} |"
        )
    lines.append("")
    return "\n".join(lines)


def render_atom_feed(catalog: Catalog, base_url: str = "") -> str:
    base = base_url.rstrip("/") or "https://catalog-finance.example.com"
    updated = (catalog.meta.last_verified or "2027-01-01").strip()
    updated_iso = updated if "T" in updated else f"{updated}T00:00:00Z"
    total_sources = sum(len(t.sources) for t in catalog.topics)

    entries: list[tuple[str, str, str, str]] = [
        (
            f"{base}/#update-{updated}",
            f"{catalog.meta.title} updated ({total_sources} sources across {len(catalog.topics)} topics)",
            f"{base}/?browse=1",
            f"{catalog.meta.description} Currently tracking {total_sources} data sources, {len(catalog.recipes.recipes)} research recipes, and {len(catalog.mcp_servers)} MCP servers.",
        )
    ]
    for r in reversed(catalog.recipes.recipes[-5:]):
        entries.append(
            (
                f"{base}/recipes#recipe-{r.slug}",
                f"Research Recipe: {r.title}",
                f"{base}/recipes#recipe-{r.slug}",
                r.summary,
            )
        )
    for t in catalog.topics:
        for s in t.sources[-2:]:
            entries.append(
                (
                    f"{base}/sources/{s.id}",
                    f"Source: {s.name} [{', '.join(s.region)}] ({s.auth})",
                    f"{base}/sources/{s.id}",
                    s.summary,
                )
            )

    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<feed xmlns="http://www.w3.org/2005/Atom">',
        f"  <title>{xml_escape(catalog.meta.title)}</title>",
        f"  <subtitle>{xml_escape(catalog.meta.description)}</subtitle>",
        f'  <id>{xml_escape(base)}/feed.xml</id>',
        f'  <link href="{xml_escape(base)}/feed.xml" rel="self" type="application/atom+xml"/>',
        f'  <link href="{xml_escape(base)}/" rel="alternate" type="text/html"/>',
        f"  <updated>{xml_escape(updated_iso)}</updated>",
        f"  <author><name>{xml_escape(catalog.meta.maintainer)}</name><uri>{xml_escape(catalog.meta.maintainer_url)}</uri></author>",
    ]
    for eid, title, link, summary in entries[:20]:
        lines.extend(
            [
                "  <entry>",
                f"    <id>{xml_escape(eid)}</id>",
                f"    <title>{xml_escape(title)}</title>",
                f'    <link href="{xml_escape(link)}"/>',
                f"    <updated>{xml_escape(updated_iso)}</updated>",
                f"    <summary>{xml_escape(summary)}</summary>",
                "  </entry>",
            ]
        )
    lines.append("</feed>\n")
    return "\n".join(lines)


def render_recipes_markdown(recipes: RecipesGuide) -> str:
    lines = [f"## {recipes.title}", ""]
    if recipes.subtitle:
        lines.extend([f"*{recipes.subtitle}*", ""])
    for r in recipes.recipes:
        regions = _fmt_regions(r.region) if r.region else ""
        lines.append(f"### {r.title} {regions} · `{r.difficulty}`")
        lines.append("")
        lines.append(r.summary)
        lines.append("")
        if r.question:
            lines.append(f"- **Research Question:** {r.question}")
        if r.sources:
            lines.append("- **Sources Combined:** " + ", ".join(f"`{s}`" for s in r.sources))
        if r.join_keys:
            lines.append("- **Join Keys:** " + "; ".join(r.join_keys))
        if r.pitfalls:
            lines.append("- **Pitfalls:**")
            for p in r.pitfalls:
                lines.append(f"  - {p}")
        if r.python:
            lines.extend(["", "```python", r.python.rstrip(), "```"])
        if r.r:
            lines.extend(["", "```r", r.r.rstrip(), "```"])
        if r.agent_prompt:
            lines.extend(["", "**AI Agent Prompt:**", "", f"> {r.agent_prompt.strip()}"])
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_openapi_spec(catalog: Catalog, base_url: str = "") -> dict[str, Any]:
    server_url = base_url.rstrip("/") or "https://catalog-finance.example.com"
    return {
        "openapi": "3.1.0",
        "info": {
            "title": catalog.meta.title,
            "version": catalog.meta.last_verified,
            "description": catalog.meta.description,
            "contact": {"name": catalog.meta.maintainer, "url": catalog.meta.maintainer_url},
        },
        "servers": [{"url": server_url}],
        "paths": {
            "/api/sources": {
                "get": {
                    "operationId": "searchSources",
                    "summary": "Search and filter financial data sources",
                    "parameters": [
                        {"name": "region", "in": "query", "schema": {"type": "string", "enum": get_all_regions(catalog)}},
                        {"name": "auth", "in": "query", "schema": {"type": "string", "enum": ["no-auth", "user-agent", "free-key", "freemium", "paid"]}},
                        {"name": "topic", "in": "query", "schema": {"type": "string"}},
                        {"name": "ecosystem", "in": "query", "schema": {"type": "string", "enum": ["python", "r", "mcp", "direct"]}},
                        {"name": "frequency", "in": "query", "schema": {"type": "string", "enum": ["tick", "intraday", "daily", "weekly", "monthly", "quarterly", "annual", "event-driven", "snapshot"]}},
                        {"name": "survivorship_bias_free", "in": "query", "schema": {"type": "boolean"}},
                        {"name": "point_in_time", "in": "query", "schema": {"type": "boolean"}},
                        {"name": "history_before", "in": "query", "schema": {"type": "integer"}, "description": "Filter sources whose historical coverage starts on or before this year (e.g. 2000)"},
                        {"name": "msperlin", "in": "query", "schema": {"type": "boolean"}},
                        {"name": "license", "in": "query", "schema": {"type": "string", "enum": ["public-domain", "open-data", "academic-research", "personal-non-commercial", "commercial-restricted"]}, "description": "Data license category"},
                        {"name": "redistribution", "in": "query", "schema": {"type": "string", "enum": ["allowed", "with-attribution", "no-redistribution"]}, "description": "Redistribution policy"},
                        {"name": "q", "in": "query", "schema": {"type": "string"}, "description": "Free-text search across names, tags, packages, and endpoints"},
                    ],
                    "responses": {"200": {"description": "Filtered list of financial data sources"}},
                }
            },
            "/sources/{source_id}.json": {
                "get": {
                    "operationId": "getSource",
                    "summary": "Get full metadata, endpoints, examples, and gotchas for a single source",
                    "parameters": [{"name": "source_id", "in": "path", "required": True, "schema": {"type": "string"}}],
                    "responses": {"200": {"description": "Single source payload"}, "404": {"description": "Source not found"}},
                }
            },
            "/topics/{slug}.json": {
                "get": {
                    "operationId": "getTopic",
                    "summary": "Get all sources within a single topic",
                    "parameters": [{"name": "slug", "in": "path", "required": True, "schema": {"type": "string"}}],
                    "responses": {"200": {"description": "Topic payload"}, "404": {"description": "Topic not found"}},
                }
            },
            "/recipes.json": {
                "get": {
                    "operationId": "getRecipes",
                    "summary": "Get multi-source empirical finance research recipes (Python, R, and AI prompts)",
                    "responses": {"200": {"description": "Recipes guide"}},
                }
            },
            "/concepts.json": {
                "get": {
                    "operationId": "getConcepts",
                    "summary": "Get financial data types, empirical research designs, hygiene rules, and identifier crosswalks",
                    "responses": {"200": {"description": "Concepts guide"}},
                }
            },
            "/catalog.json": {
                "get": {
                    "operationId": "getFullCatalog",
                    "summary": "Get the entire finance data catalog in one JSON payload",
                    "responses": {"200": {"description": "Full catalog"}},
                }
            },
            "/status.json": {
                "get": {
                    "operationId": "getEndpointStatus",
                    "summary": "Get latest automated endpoint health check results",
                    "responses": {"200": {"description": "Health check summary"}},
                }
            },
            "/coverage.json": {
                "get": {
                    "operationId": "getCoverageMatrix",
                    "summary": "Get Topic x Region coverage matrix, overlap statistics, and historical timeline data",
                    "responses": {"200": {"description": "Coverage matrix and timeline dataset"}},
                }
            },
            "/routing.json": {
                "get": {
                    "operationId": "getRoutingMatrix",
                    "summary": "Get the Quick-Routing Decision Matrix mapping research needs to best public sources",
                    "responses": {"200": {"description": "Quick-routing decision matrix"}},
                }
            },
            "/api/search-index.json": {
                "get": {
                    "operationId": "getSearchIndex",
                    "summary": "Get compact search index across sources, topics, recipes, concepts, tutorials, and routing rows",
                    "responses": {"200": {"description": "Compact search index"}},
                }
            },
            "/api/preview": {
                "get": {
                    "operationId": "previewEndpoint",
                    "summary": "Fetch a bounded live sample preview for an eligible zero-auth/user-agent catalog endpoint",
                    "parameters": [
                        {"name": "source_id", "in": "query", "required": True, "schema": {"type": "string"}},
                        {"name": "endpoint_idx", "in": "query", "schema": {"type": "integer", "default": 0}},
                    ],
                    "responses": {"200": {"description": "Sample response preview"}, "400": {"description": "Endpoint not eligible"}, "404": {"description": "Source or endpoint not found"}},
                }
            },
            "/mcp": {
                "post": {
                    "operationId": "mcpRpc",
                    "summary": "Read-only MCP Streamable HTTP JSON-RPC 2.0 endpoint",
                    "responses": {"200": {"description": "JSON-RPC response"}, "202": {"description": "Notification accepted"}},
                }
            },
            "/feed.xml": {
                "get": {
                    "operationId": "getAtomFeed",
                    "summary": "Atom 1.0 feed of catalog updates, recipes, and sources",
                    "responses": {"200": {"description": "Atom XML feed"}},
                }
            },
        },
    }


def render_topic_markdown(topic: Topic) -> str:
    lines = [
        f"## {topic.order}. {topic.title}",
        "",
        topic.description,
        "",
    ]
    for source in topic.sources:
        lines.extend(_render_source_md(source))
    return "\n".join(lines).rstrip() + "\n"


def render_full_markdown(catalog: Catalog) -> str:
    lines = [
        f"# {catalog.meta.title} (`CATALOG.md`)",
        "",
        "> **Machine-Readable Reference for AI Agents & Quant Researchers**  ",
        f"> **Scope:** {catalog.meta.description}  ",
        f"> **Maintainer:** {catalog.meta.maintainer} ([{catalog.meta.maintainer_url.replace('https://', '')}]({catalog.meta.maintainer_url}))  ",
        f"> **Last Verified:** {catalog.meta.last_verified}",
        "",
        "---",
        "",
        "## How AI Agents Should Use This File",
        "",
    ]
    for idx, rule in enumerate(catalog.meta.agent_rules, 1):
        lines.append(f"{idx}. {rule}")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 0. Agent Quick-Routing Decision Matrix",
            "",
            "| What You Need | Best Public Source | Region | Auth | R | Python | MCP |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for row in catalog.routing:
        lines.append(
            f"| {row.need} | {row.source} | `{row.region}` | `{row.auth}` | {row.r} | {row.python} | {row.mcp} |"
        )

    lines.append("")
    for topic in catalog.topics:
        lines.append("---")
        lines.append("")
        lines.append(render_topic_markdown(topic).rstrip())
        lines.append("")

    # Concepts guide
    if catalog.concepts.data_types or catalog.concepts.research_designs:
        lines.append("---")
        lines.append("")
        lines.append(render_concepts_markdown(catalog.concepts).rstrip())
        lines.append("")

    # Multi-source recipes
    if catalog.recipes.recipes:
        lines.append("---")
        lines.append("")
        lines.append(render_recipes_markdown(catalog.recipes).rstrip())
        lines.append("")

    # MCP Directory
    lines.extend(
        [
            "---",
            "",
            "## 10. Financial MCP Servers Directory",
            "",
            "| MCP Server | Region | Auth | Install / Connection | Data Covered |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for m in catalog.mcp_servers:
        name = f"**{m.name}**" + (" *(msperlin)*" if m.msperlin else "")
        if m.url:
            name = f"[{name}]({m.url})"
        lines.append(
            f"| {name} | {_fmt_regions(m.region)} | `{m.auth}` | `{m.install}` | {m.coverage} |"
        )

    lines.append("")
    return "\n".join(lines)
