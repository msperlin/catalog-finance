"""Tests for the Flask app, YAML schema validation, and AI agent endpoints."""

from __future__ import annotations

import pytest

from app import create_app


@pytest.fixture()
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_healthz(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    data = r.get_json()
    assert data["status"] == "ok"
    assert data["topics"] >= 9
    assert data["sources"] >= 25
    assert data["mcp_servers"] >= 5


def test_index_html_and_discovery_links(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.content_type
    assert b'href="/catalog.json"' in r.data
    assert b'href="/llms.txt"' in r.data
    assert r.headers["Access-Control-Allow-Origin"] == "*"


def test_index_includes_needs_finder_wizard(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b'data-view="landing"' in r.data
    assert b'id="landing-view"' in r.data
    assert b'id="catalog-view"' in r.data
    assert b'id="needs-wizard"' in r.data
    assert b'id="nav-browse-btn"' in r.data
    assert b'id="hero-browse-btn"' in r.data
    assert b'id="wizard-browse-btn"' in r.data
    assert b'Browse data' in r.data
    assert b'id="open-wizard-btn"' in r.data
    assert b"Question 1 of 4 \xc2\xb7 Region" in r.data
    assert b"Question 2 of 4 \xc2\xb7 Topic" in r.data
    assert b'data-step="0"' in r.data
    assert b'data-step="3"' in r.data
    assert b'data-topic="equities"' in r.data
    assert b'data-topic-section="corporate-filings"' in r.data


def test_content_negotiation_json(client):
    r = client.get("/", headers={"Accept": "application/json"})
    assert r.status_code == 200
    assert "application/json" in r.content_type
    payload = r.get_json()
    assert "topics" in payload
    assert "mcp_servers" in payload
    assert "deprecated" not in payload


def test_content_negotiation_markdown(client):
    r = client.get("/", headers={"Accept": "text/markdown"})
    assert r.status_code == 200
    assert "text/markdown" in r.content_type
    assert b"SEC EDGAR" in r.data


def test_llms_txt_and_full(client):
    r = client.get("/llms.txt")
    assert r.status_code == 200
    assert "text/markdown" in r.content_type
    assert b"/llms-full.txt" in r.data
    assert b"/catalog.json" in r.data
    assert b"/topics/corporate-filings.md" in r.data

    r_full = client.get("/llms-full.txt")
    assert r_full.status_code == 200
    assert b"cvm-mcp" in r_full.data

    r_cat = client.get("/CATALOG.md")
    assert r_cat.status_code == 200
    assert r_cat.data == r_full.data


def test_catalog_json_and_schema(client):
    r = client.get("/catalog.json")
    assert r.status_code == 200
    assert r.headers["Access-Control-Allow-Origin"] == "*"
    data = r.get_json()
    assert data["meta"]["maintainer"] == "Marcelo S. Perlin"

    rs = client.get("/catalog.schema.json")
    assert rs.status_code == 200
    schema = rs.get_json()
    assert "properties" in schema
    assert "topics" in schema["properties"]


def test_api_sources_filters(client):
    r = client.get("/api/sources?region=BR&auth=no-auth&msperlin=true")
    assert r.status_code == 200
    data = r.get_json()
    assert data["count"] >= 4
    ids = {s["id"] for s in data["sources"]}
    assert {"cvm-open-data", "bcb-sgs-olinda", "tesouro-direto-anbima", "rfb-cnpj"}.issubset(ids)

    r_sec = client.get("/api/sources?q=edgar")
    assert r_sec.status_code == 200
    assert any(s["id"] == "sec-edgar" for s in r_sec.get_json()["sources"])

    r_mcp = client.get("/api/sources?ecosystem=mcp")
    assert r_mcp.status_code == 200
    assert r_mcp.get_json()["count"] >= 5


def test_topic_endpoints(client):
    r_md = client.get("/topics/corporate-filings.md")
    assert r_md.status_code == 200
    assert b"data.sec.gov/api/xbrl/companyfacts" in r_md.data

    r_js = client.get("/topics/corporate-filings.json")
    assert r_js.status_code == 200
    assert r_js.get_json()["slug"] == "corporate-filings"

    assert client.get("/topics/does-not-exist.json").status_code == 404


def test_concepts_section_and_endpoints(client):
    r_html = client.get("/")
    assert r_html.status_code == 200
    assert b'id="concepts"' in r_html.data
    assert b'href="#concepts"' in r_html.data
    assert b"Common Empirical Research Designs" in r_html.data
    assert b"Data Hygiene Checklist for Graduate Research" in r_html.data

    r_md = client.get("/concepts.md")
    assert r_md.status_code == 200
    assert "text/markdown" in r_md.content_type
    assert b"Event Studies" in r_md.data
    assert b"survivorship bias" in r_md.data.lower()

    r_js = client.get("/concepts.json")
    assert r_js.status_code == 200
    concepts = r_js.get_json()
    assert len(concepts["data_types"]) == 9
    assert len(concepts["research_designs"]) >= 5
    assert len(concepts["hygiene_rules"]) >= 5

    # Every concept data type should reference a valid topic slug
    cat = client.get("/catalog.json").get_json()
    topic_slugs = {t["slug"] for t in cat["topics"]}
    for dt in concepts["data_types"]:
        assert dt["topic_slug"] in topic_slugs

    # llms.txt should link to concepts endpoints
    r_llms = client.get("/llms.txt")
    assert b"/concepts.md" in r_llms.data
    assert b"/concepts.json" in r_llms.data
