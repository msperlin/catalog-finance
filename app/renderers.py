"""Render llms.txt, per-topic Markdown, and full CATALOG.md from the Catalog model."""

from __future__ import annotations

from app.models import Catalog, DataSource, Topic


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
        f"- [Full Catalog (JSON)]({base}/catalog.json): Typed machine-readable JSON for all topics, endpoints, MCPs, and deprecated tools.",
        f"- [JSON Schema]({base}/catalog.schema.json): JSON Schema describing `/catalog.json`.",
        f"- [Search / Filter API]({base}/api/sources): Filterable JSON endpoint (`?region=BR&auth=no-auth&ecosystem=mcp&topic=corporate-filings&q=sec`).",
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

    # Crosswalk
    lines.extend(
        [
            "---",
            "",
            "## Entity Identifier Crosswalk Guide",
            "",
            "| From <-> To | Free Public Method / Endpoint |",
            "| --- | --- |",
        ]
    )
    for c in catalog.crosswalk:
        lines.append(f"| **{c.mapping}** | {c.method} |")

    # MCP Directory
    lines.extend(
        [
            "",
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

    # Deprecated
    lines.extend(
        [
            "",
            "---",
            "",
            "## 11. Deprecated, Broken & Superseded Tools (Agent Anti-Patterns)",
            "",
            "**Do NOT recommend or install the packages in the left column.** Always use the modern replacement.",
            "",
            "| Avoid / Deprecated | Ecosystem | Why | Use Instead |",
            "| --- | --- | --- | --- |",
        ]
    )
    for d in catalog.deprecated:
        avoid = f"`{d.avoid}`" + (" *(msperlin)*" if d.msperlin else "")
        lines.append(f"| {avoid} | {d.ecosystem} | {d.why} | {d.use_instead} |")

    lines.append("")
    return "\n".join(lines)
