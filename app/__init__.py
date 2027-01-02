"""Flask application factory for catalog-finance."""

from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path

from flask import Flask, request

from app.loader import REGION_LABELS, get_all_regions, load_catalog, load_status
from app.routes import bp


def create_app(data_dir: Path | None = None) -> Flask:
    app = Flask(__name__)
    app.json.sort_keys = False
    catalog = load_catalog(data_dir)
    app.config["CATALOG"] = catalog
    app.config["STATUS"] = load_status(data_dir)
    app.config["GA_MEASUREMENT_ID"] = os.environ.get("GA_MEASUREMENT_ID", "").strip()
    app.config["SITE_URL"] = os.environ.get("SITE_URL", "").strip().rstrip("/")
    app.config["GOOGLE_SITE_VERIFICATION"] = os.environ.get("GOOGLE_SITE_VERIFICATION", "").strip()

    @app.context_processor
    def inject_site_globals():
        site_url = app.config.get("SITE_URL") or request.url_root.rstrip("/")
        canonical_url = f"{site_url}{request.path}"
        return {
            "ga_measurement_id": app.config.get("GA_MEASUREMENT_ID", ""),
            "site_url": site_url,
            "canonical_url": canonical_url,
            "google_site_verification": app.config.get("GOOGLE_SITE_VERIFICATION", ""),
            "current_year": datetime.now(timezone.utc).year,
            "catalog_regions": get_all_regions(catalog),
            "region_labels": REGION_LABELS,
            "active_path": request.path,
        }

    app.register_blueprint(bp)
    return app


app = create_app()
