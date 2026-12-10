#!/usr/bin/env python3
"""Export CATALOG.md from data/*.yaml so the GitHub Markdown stays in sync."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.loader import load_catalog  # noqa: E402
from app.renderers import render_full_markdown  # noqa: E402


def main() -> int:
    catalog = load_catalog(ROOT / "data")
    md = render_full_markdown(catalog)
    out = ROOT / "CATALOG.md"
    out.write_text(md, encoding="utf-8")
    print(f"Wrote {out} ({len(md):,} bytes, {len(catalog.topics)} topics)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
