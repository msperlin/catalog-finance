"""Load, validate, and query the YAML catalog files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from app.models import Catalog, DataSource, Topic

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_catalog(data_dir: Path | None = None) -> Catalog:
    root = data_dir or DEFAULT_DATA_DIR
    meta_raw = yaml.safe_load((root / "meta.yaml").read_text(encoding="utf-8"))

    examples_path = root / "examples.yaml"
    examples_raw: dict[str, Any] = (
        yaml.safe_load(examples_path.read_text(encoding="utf-8")) or {}
        if examples_path.exists()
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

    return Catalog.model_validate(
        {
            "meta": meta_raw["meta"],
            "routing": meta_raw.get("routing", []),
            "topics": [t.model_dump() for t in topics],
            "concepts": concepts_raw or {},
            "tutorials": tutorials_raw or {},
            "mcp_servers": meta_raw.get("mcp_servers", []),
        }
    )


def filter_sources(
    catalog: Catalog,
    *,
    region: str | None = None,
    auth: str | None = None,
    topic: str | None = None,
    ecosystem: str | None = None,
    msperlin_only: bool = False,
    q: str | None = None,
) -> list[dict[str, Any]]:
    """Filter catalog sources for the /api/sources endpoint."""
    results: list[dict[str, Any]] = []
    region_u = region.upper().strip() if region else None
    auth_l = auth.lower().strip() if auth else None
    topic_l = topic.lower().strip() if topic else None
    eco_l = ecosystem.lower().strip() if ecosystem else None
    q_l = q.lower().strip() if q else None

    for t in catalog.topics:
        if topic_l and t.slug.lower() != topic_l:
            continue
        for s in t.sources:
            if not _matches(s, region_u, auth_l, eco_l, msperlin_only, q_l):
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
    msperlin_only: bool,
    q_l: str | None,
) -> bool:
    if region_u and region_u not in [r.upper() for r in s.region]:
        return False
    if auth_l and s.auth.lower() != auth_l:
        return False
    if msperlin_only and not s.msperlin:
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
