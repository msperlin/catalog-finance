"""Load, validate, and query the YAML catalog files."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

from app.models import Catalog, DataSource, EndpointItem, McpServerEntry, Topic

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"

REGION_PRIORITY = ("BR", "US", "GLOBAL", "EU")
REGION_LABELS: dict[str, str] = {
    "BR": "Brazil (BR)",
    "US": "United States (US)",
    "GLOBAL": "Global",
    "EU": "Europe (EU)",
    "UK": "United Kingdom (UK)",
    "JP": "Japan (JP)",
    "KR": "South Korea (KR)",
    "CA": "Canada (CA)",
}

_BINARY_EXTS = (".zip", ".gz", ".tar", ".tgz", ".parquet", ".xls", ".xlsx", ".pdf", ".7z", ".bz2")

_HTTP_CODE_RE = re.compile(r"\b([1-5]\d{2})\b")

# API version roots such as "/", "/v4", "/v4/" or "/api/v3/" that legitimately 404 without params
_API_VERSION_ROOT_RE = re.compile(r"^/(?:.*/)?v\d+(?:\.\d+)?/?$|^/$")

# Human-readable metadata for each classified endpoint check category.
# state is one of: "ok" (green), "notice" (amber, reachable but auth/rate/params), "issue" (red, real error)
STATUS_CATEGORIES: dict[str, tuple[str, str, str]] = {
    "healthy": ("ok", "Healthy", "Endpoint responded with HTTP 2xx/3xx."),
    "auth_required": ("notice", "Auth required", "Endpoint is reachable and requires an API key or credentials (HTTP 401)."),
    "access_restricted": ("notice", "Access restricted", "Server responded with HTTP 403 (bot protection or restricted access)."),
    "rate_limited": ("notice", "Rate limited", "Endpoint is reachable but rate-limited the automated check (HTTP 429)."),
    "params_required": ("notice", "Params / POST required", "API endpoint responded cleanly, requiring query parameters or a POST request."),
    "not_found": ("issue", "Not found (404)", "Server returned HTTP 404/410 for this URL."),
    "server_error": ("issue", "Server error (5xx)", "Remote server returned a 5xx error."),
    "timeout": ("issue", "Timeout", "Request timed out before the server responded."),
    "network_error": ("issue", "Network error", "Connection, DNS, or TLS error while contacting the host."),
    "error": ("issue", "Error", "Endpoint check failed."),
}


def _is_bare_root(url: str) -> bool:
    """True for API base URLs (``/``, ``/v4``, ``/v4/``, ``/api/v3/``) that 404 without a path or params."""
    if not url:
        return False
    parts = urlsplit(url)
    if parts.query:
        return False
    return bool(_API_VERSION_ROOT_RE.match(parts.path or "/"))


def classify_status(ok: bool, detail: str = "", url: str = "") -> dict[str, Any]:
    """Classify a URL check result into structured state, category, label, hint, and http_status."""
    detail_str = (detail or "").strip()
    m = _HTTP_CODE_RE.search(detail_str)
    http_status = int(m.group(1)) if m else None

    if ok:
        cat = "healthy"
    elif http_status == 401:
        cat = "auth_required"
    elif http_status == 403:
        cat = "access_restricted"
    elif http_status == 429:
        cat = "rate_limited"
    elif http_status in (400, 405, 415, 422):
        cat = "params_required"
    elif http_status in (404, 410):
        # Templated URLs and bare API roots (e.g. https://api.example.com/v4/) are expected
        # to 404 without parameters; they are not broken links.
        if "{" in url or "..." in url or _is_bare_root(url):
            cat = "params_required"
        else:
            cat = "not_found"
    elif http_status is not None and 500 <= http_status < 600:
        cat = "server_error"
    elif "timed out" in detail_str.lower() or "timeout" in detail_str.lower():
        cat = "timeout"
    elif any(tok in detail_str for tok in ("URLError", "SSLError", "ConnectionError", "gaierror", "RemoteDisconnected")):
        cat = "network_error"
    else:
        cat = "error"

    state, label, hint = STATUS_CATEGORIES[cat]
    return {
        "state": state,
        "category": cat,
        "category_label": label,
        "category_hint": hint,
        "http_status": http_status,
    }


def enrich_status_entry(info: dict[str, Any]) -> dict[str, Any]:
    """Ensure a status.json source entry has state/category/label/hint/http_status fields."""
    enriched = dict(info)
    classified = classify_status(
        bool(enriched.get("ok")),
        str(enriched.get("detail") or ""),
        str(enriched.get("url") or ""),
    )
    for k, v in classified.items():
        if enriched.get(k) is None:
            enriched[k] = v
    return enriched


def load_status(data_dir: Path | None = None) -> dict[str, Any]:
    """Load optional endpoint health status written by scripts/check_links.py --write-status."""
    root = data_dir or DEFAULT_DATA_DIR
    status_path = root / "status.json"
    if not status_path.exists():
        return {"checked_at": None, "sources": {}, "history": []}
    try:
        data = json.loads(status_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.setdefault("checked_at", None)
            raw_sources = data.get("sources")
            if isinstance(raw_sources, dict):
                data["sources"] = {
                    k: enrich_status_entry(v) if isinstance(v, dict) else v
                    for k, v in raw_sources.items()
                }
            else:
                data["sources"] = {}
            data.setdefault("history", [])
            return data
    except Exception:
        pass
    return {"checked_at": None, "sources": {}, "history": []}


def load_catalog(data_dir: Path | None = None) -> Catalog:
    root = data_dir or DEFAULT_DATA_DIR
    meta_raw = yaml.safe_load((root / "meta.yaml").read_text(encoding="utf-8"))

    examples_path = root / "examples.yaml"
    examples_raw: dict[str, Any] = (
        yaml.safe_load(examples_path.read_text(encoding="utf-8")) or {}
        if examples_path.exists()
        else {}
    )

    research_meta_path = root / "research_meta.yaml"
    research_meta_raw: dict[str, Any] = (
        yaml.safe_load(research_meta_path.read_text(encoding="utf-8")) or {}
        if research_meta_path.exists()
        else {}
    )

    topics: list[Topic] = []
    topics_dir = root / "topics"
    for path in sorted(topics_dir.glob("*.yaml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        for src in raw.get("sources", []):
            src_id = src.get("id")
            if src_id and src_id in examples_raw and not src.get("examples"):
                src["examples"] = examples_raw[src_id]
            if src_id and src_id in research_meta_raw:
                rm = research_meta_raw[src_id]
                for field in (
                    "frequency",
                    "survivorship_bias_free",
                    "point_in_time",
                    "history_start",
                    "citation_bibtex",
                    "license",
                    "redistribution",
                    "license_note",
                ):
                    if field in rm and (src.get(field) is None or src.get(field) == ""):
                        src[field] = rm[field]
        topics.append(Topic.model_validate(raw))
    topics.sort(key=lambda t: t.order)

    concepts_path = root / "concepts.yaml"
    concepts_raw = (
        yaml.safe_load(concepts_path.read_text(encoding="utf-8"))
        if concepts_path.exists()
        else {}
    )

    tutorials_path = root / "tutorials.yaml"
    tutorials_raw = (
        yaml.safe_load(tutorials_path.read_text(encoding="utf-8"))
        if tutorials_path.exists()
        else {}
    )

    recipes_path = root / "recipes.yaml"
    recipes_raw = (
        yaml.safe_load(recipes_path.read_text(encoding="utf-8"))
        if recipes_path.exists()
        else {}
    )

    return Catalog.model_validate(
        {
            "meta": meta_raw["meta"],
            "routing": meta_raw.get("routing", []),
            "topics": [t.model_dump() for t in topics],
            "concepts": concepts_raw or {},
            "tutorials": tutorials_raw or {},
            "recipes": recipes_raw or {},
            "mcp_servers": meta_raw.get("mcp_servers", []),
        }
    )


def find_source(catalog: Catalog, source_id: str) -> tuple[Topic, DataSource] | None:
    """Return (topic, source) for a given source ID, or None if not found."""
    target = source_id.strip().lower()
    for t in catalog.topics:
        for s in t.sources:
            if s.id.lower() == target:
                return t, s
    return None


def get_all_regions(catalog: Catalog) -> list[str]:
    """Return distinct regions present across catalog sources, canonical order first."""
    found = {r.upper() for t in catalog.topics for s in t.sources for r in s.region}
    ordered = [r for r in REGION_PRIORITY if r in found]
    extras = sorted(r for r in found if r not in REGION_PRIORITY)
    return ordered + extras


def get_effective_bibtex(source: DataSource, last_verified: str = "") -> tuple[str, bool]:
    """Return (bibtex_str, is_auto_generated) for any data source."""
    if source.citation_bibtex and source.citation_bibtex.strip():
        return source.citation_bibtex.rstrip(), False

    safe_key = re.sub(r"[^a-zA-Z0-9]+", "_", source.id).strip("_") or "dataset"
    year_str = ""
    if last_verified and re.match(r"^\d{4}", last_verified):
        year_str = last_verified[:4]
    else:
        year_str = str(datetime.now(timezone.utc).year)
    url = source.portal_url or (source.endpoints[0].url if source.endpoints else "")
    title = source.name.replace("{", "").replace("}", "")
    accessed = last_verified or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines = [
        f"@misc{{{safe_key}_{year_str},",
        f"  title = {{{{{title}}}}},",
    ]
    if url:
        lines.append(f"  howpublished = {{\\url{{{url}}}}},")
    lines.extend(
        [
            f"  year = {{{year_str}}},",
            f"  note = {{Accessed via Data Catalog for Finance ({accessed})}}",
            "}",
        ]
    )
    return "\n".join(lines), True


def find_related_sources(
    catalog: Catalog, topic: Topic, source: DataSource, limit: int = 5
) -> list[dict[str, Any]]:
    """Rank peer sources in the same topic as alternatives or upgrades."""
    src_regions = {r.upper() for r in source.region}
    src_is_paid = source.auth in ("paid", "freemium")
    src_has_sb_risk = source.survivorship_bias_free is False
    free_auth = {"no-auth", "user-agent", "free-key"}

    scored: list[tuple[tuple[int, int, int, int, str], dict[str, Any]]] = []
    for peer in topic.sources:
        if peer.id == source.id:
            continue
        peer_regions = {r.upper() for r in peer.region}
        overlap = len(src_regions & peer_regions)
        is_free_upgrade = 1 if (src_is_paid and peer.auth in free_auth) else 0
        is_sbf_upgrade = 1 if (src_has_sb_risk and peer.survivorship_bias_free is True) else 0
        is_free = 1 if peer.auth in free_auth else 0
        if is_sbf_upgrade:
            reason = "Survivorship-bias-free upgrade"
        elif is_free_upgrade:
            reason = "Free alternative"
        elif peer.survivorship_bias_free is True and overlap:
            reason = "Survivorship-bias-free"
        elif overlap:
            reason = "Same topic & region"
        else:
            reason = "Same topic"

        scored.append(
            (
                (-(is_sbf_upgrade * 4 + is_free_upgrade * 3 + overlap * 2 + is_free), -overlap, -is_free, 0, peer.name.lower()),
                {
                    "id": peer.id,
                    "name": peer.name,
                    "region": peer.region,
                    "auth": peer.auth,
                    "history_start": peer.history_start,
                    "survivorship_bias_free": peer.survivorship_bias_free,
                    "summary": peer.summary,
                    "badge_reason": reason,
                },
            )
        )
    scored.sort(key=lambda item: item[0])
    return [item[1] for item in scored[:limit]]


def find_related_crosswalks(catalog: Catalog, source_id: str) -> list[dict[str, Any]]:
    """Return identifier crosswalks whose bridge_source_id matches source_id."""
    target = source_id.strip().lower()
    return [
        cw.model_dump()
        for cw in catalog.concepts.crosswalks
        if cw.bridge_source_id.strip().lower() == target
    ]


def find_related_mcp_servers(catalog: Catalog, source: DataSource) -> list[McpServerEntry]:
    """Return structured MCP server entries associated with a given source."""
    mcp_hay = " ".join(source.access.mcp).lower()
    matched: list[McpServerEntry] = []
    seen: set[str] = set()
    for m in catalog.mcp_servers:
        key = m.slug or m.name
        by_id = source.id in m.source_ids
        by_name = bool(m.slug and m.slug.lower() in mcp_hay) or (m.name.lower().split(" (")[0] in mcp_hay)
        if (by_id or by_name) and key not in seen:
            seen.add(key)
            matched.append(m)
    return matched


def is_previewable_endpoint(source: DataSource, ep: EndpointItem) -> bool:
    """True only for concrete, non-binary, zero-auth or user-agent HTTPS endpoints."""
    if source.auth not in ("no-auth", "user-agent"):
        return False
    url = (ep.url or "").strip()
    if not url.startswith("https://"):
        return False
    if "{" in url or "}" in url or "..." in url:
        return False
    path = urlsplit(url).path.lower()
    if path.endswith(_BINARY_EXTS):
        return False
    return True


def build_curl_example(source: DataSource) -> str:
    """Generate a copyable curl command for the first concrete eligible endpoint."""
    if source.auth not in ("no-auth", "user-agent"):
        return ""
    for ep in source.endpoints:
        if is_previewable_endpoint(source, ep):
            if source.auth == "user-agent":
                return (
                    f'curl -sL -H "User-Agent: ResearchProject your.email@university.edu" \\\n'
                    f'  "{ep.url}" | head -c 1200'
                )
            return f'curl -sL "{ep.url}" | head -c 1200'
    return ""


def _mcp_key(m: McpServerEntry) -> str:
    if m.slug:
        return m.slug
    return re.sub(r"[^a-z0-9]+", "-", m.name.lower()).strip("-")


def build_mcp_client_configs(mcp_servers: list[McpServerEntry]) -> dict[str, Any]:
    """Build copy-ready client configs for Claude Desktop, Cursor, VS Code, and Claude Code."""
    claude_desktop: dict[str, Any] = {"mcpServers": {}}
    cursor: dict[str, Any] = {"mcpServers": {}}
    vscode: dict[str, Any] = {"servers": {}}
    cli_lines: list[str] = []

    for m in mcp_servers:
        key = _mcp_key(m)
        if m.transport == "http" and m.endpoint_url:
            cd_entry: dict[str, Any] = {"type": "http", "url": m.endpoint_url}
            cur_entry: dict[str, Any] = {"url": m.endpoint_url}
            vs_entry: dict[str, Any] = {"type": "http", "url": m.endpoint_url}
            cli_lines.append(f"claude mcp add --transport http {key} {m.endpoint_url}")
        elif m.command:
            cd_entry = {"command": m.command, "args": list(m.args)}
            cur_entry = {"command": m.command, "args": list(m.args)}
            vs_entry = {"type": "stdio", "command": m.command, "args": list(m.args)}
            if m.env:
                cd_entry["env"] = dict(m.env)
                cur_entry["env"] = dict(m.env)
                vs_entry["env"] = dict(m.env)
            env_flags = " ".join(f'-e {k}="{v}"' for k, v in m.env.items())
            cmd_str = " ".join([m.command, *m.args])
            cli_lines.append(f"claude mcp add {env_flags + ' ' if env_flags else ''}{key} -- {cmd_str}")
        else:
            # Fallback if an entry lacks structured metadata
            inst = m.install.strip()
            url_match = re.search(r"https?://[^\s)]+", inst)
            if url_match:
                u = url_match.group(0)
                cd_entry = {"type": "http", "url": u}
                cur_entry = {"url": u}
                vs_entry = {"type": "http", "url": u}
                cli_lines.append(f"claude mcp add --transport http {key} {u}")
            elif inst.startswith(("uvx ", "npx ")):
                parts = inst.split()
                cd_entry = {"command": parts[0], "args": parts[1:]}
                cur_entry = {"command": parts[0], "args": parts[1:]}
                vs_entry = {"type": "stdio", "command": parts[0], "args": parts[1:]}
                cli_lines.append(f"claude mcp add {key} -- {inst}")
            else:
                cd_entry = {"note": inst}
                cur_entry = {"note": inst}
                vs_entry = {"note": inst}
                cli_lines.append(f"# {key}: {inst}")

        claude_desktop["mcpServers"][key] = cd_entry
        cursor["mcpServers"][key] = cur_entry
        vscode["servers"][key] = vs_entry

    return {
        "claude_desktop": claude_desktop,
        "cursor": cursor,
        "vscode": vscode,
        "claude_code": "\n".join(cli_lines),
    }


def filter_sources(
    catalog: Catalog,
    *,
    region: str | None = None,
    auth: str | None = None,
    topic: str | None = None,
    ecosystem: str | None = None,
    frequency: str | None = None,
    license: str | None = None,
    redistribution: str | None = None,
    survivorship_bias_free: bool = False,
    point_in_time: bool = False,
    history_before: int | None = None,
    msperlin_only: bool = False,
    q: str | None = None,
) -> list[dict[str, Any]]:
    """Filter catalog sources for the /api/sources endpoint."""
    results: list[dict[str, Any]] = []
    region_u = region.upper().strip() if region else None
    auth_l = auth.lower().strip() if auth else None
    topic_l = topic.lower().strip() if topic else None
    eco_l = ecosystem.lower().strip() if ecosystem else None
    freq_l = frequency.lower().strip() if frequency else None
    lic_l = license.lower().strip() if license else None
    redist_l = redistribution.lower().strip() if redistribution else None
    q_l = q.lower().strip() if q else None

    for t in catalog.topics:
        if topic_l and t.slug.lower() != topic_l:
            continue
        for s in t.sources:
            if not _matches(
                s,
                region_u,
                auth_l,
                eco_l,
                freq_l,
                lic_l,
                redist_l,
                survivorship_bias_free,
                point_in_time,
                history_before,
                msperlin_only,
                q_l,
            ):
                continue
            item = s.model_dump()
            item["topic_slug"] = t.slug
            item["topic_title"] = t.title
            results.append(item)
    return results


def _matches(
    s: DataSource,
    region_u: str | None,
    auth_l: str | None,
    eco_l: str | None,
    freq_l: str | None,
    lic_l: str | None,
    redist_l: str | None,
    survivorship_bias_free: bool,
    point_in_time: bool,
    history_before: int | None,
    msperlin_only: bool,
    q_l: str | None,
) -> bool:
    if region_u and region_u not in [r.upper() for r in s.region]:
        return False
    if auth_l and s.auth.lower() != auth_l:
        return False
    if lic_l and s.license.lower() != lic_l:
        return False
    if redist_l and s.redistribution.lower() != redist_l:
        return False
    if msperlin_only and not s.msperlin:
        return False
    if survivorship_bias_free and s.survivorship_bias_free is not True:
        return False
    if point_in_time and s.point_in_time is not True:
        return False
    if history_before is not None and (s.history_start is None or s.history_start > history_before):
        return False
    if freq_l and freq_l not in [f.lower() for f in s.frequency]:
        return False
    if eco_l:
        eco_map = {
            "r": s.access.r,
            "python": s.access.python,
            "mcp": s.access.mcp,
            "direct": s.access.direct or s.endpoints,
        }
        if eco_l in eco_map and not eco_map[eco_l]:
            return False
    if q_l:
        haystack = " ".join(
            [
                s.id,
                s.name,
                s.summary,
                s.coverage,
                " ".join(s.tags),
                " ".join(s.access.r),
                " ".join(s.access.python),
                " ".join(s.access.mcp),
                " ".join(e.label + " " + e.url for e in s.endpoints),
            ]
        ).lower()
        if q_l not in haystack:
            return False
    return True
