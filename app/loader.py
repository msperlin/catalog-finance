"""Load, validate, and query the YAML catalog files."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

from app.models import Catalog, DataSource, Topic

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"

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
