"""Flask application factory for catalog-finance."""

from __future__ import annotations

from pathlib import Path

from flask import Flask

from app.loader import load_catalog, load_status
from app.routes import bp


def create_app(data_dir: Path | None = None) -> Flask:
    app = Flask(__name__)
    app.json.sort_keys = False
    app.config["CATALOG"] = load_catalog(data_dir)
    app.config["STATUS"] = load_status(data_dir)
    app.register_blueprint(bp)
    return app


app = create_app()
