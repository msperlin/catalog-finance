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
    assert b'id="hero-search-input"' in r.data
    assert b'class="preset-chip"' in r.data
    assert b'id="nav-browse-btn"' in r.data
    assert b'id="hero-browse-btn"' in r.data
    assert b'id="wizard-browse-btn"' in r.data
    assert b'Browse data' in r.data
    assert b'id="open-wizard-btn"' in r.data
    assert b"Step 1 of 4 \xc2\xb7 Goal &amp; Topic" in r.data
    assert b"Step 2 of 4 \xc2\xb7 Region &amp; Frequency" in r.data
    assert b"Step 3 of 4 \xc2\xb7 Tooling" in r.data
    assert b"Step 4 of 4 \xc2\xb7 Pricing &amp; Authentication" in r.data
    assert b'data-step="0"' in r.data
    assert b'data-step="3"' in r.data
    assert b'data-w-type="goal"' in r.data
    assert b'data-w-type="freq"' in r.data
    assert b'data-w-type="price"' in r.data
    assert b'id="topic-filter"' in r.data
    assert b'class="topic-jump-nav"' in r.data
    assert b'data-topic="equities"' in r.data
    assert b'data-topic-section="corporate-filings"' in r.data
    for reg in (b'value="KR"', b'value="JP"', b'value="UK"', b'value="CA"'):
        assert reg in r.data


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
    # Concepts should not appear inline on the default catalog page
    r_index = client.get("/")
    assert r_index.status_code == 200
    assert b'id="concepts"' not in r_index.data

    # Dedicated /concepts HTML page
    r_html = client.get("/concepts")
    assert r_html.status_code == 200
    assert "text/html" in r_html.content_type
    assert b'id="concepts"' in r_html.data
    assert b"Common Empirical Research Designs" in r_html.data
    assert b"Data Hygiene Checklist for Graduate Research" in r_html.data
    assert b'href="/?browse=1#equities"' in r_html.data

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


def test_tutorials_and_source_examples(client):
    r_index = client.get("/")
    assert r_index.status_code == 200
    assert b'href="/tutorials"' in r_index.data
    assert b'data-lazy-source=' in r_index.data

    r_src = client.get("/sources/sec-edgar")
    assert r_src.status_code == 200
    assert b'class="code-box"' in r_src.data

    # Dedicated /tutorials HTML page with Python, R, and MCP guides
    r_html = client.get("/tutorials")
    assert r_html.status_code == 200
    assert "text/html" in r_html.content_type
    assert b'data-tut="python"' in r_html.data
    assert b'data-tut="r"' in r_html.data
    assert b'data-tut="mcp"' in r_html.data

    # JSON endpoint
    r_js = client.get("/tutorials.json")
    assert r_js.status_code == 200
    tuts = r_js.get_json()
    assert [t["slug"] for t in tuts["tutorials"]] == ["python", "r", "mcp"]

    # Every catalog data source must have at least one quick-start example
    cat = client.get("/catalog.json").get_json()
    for topic in cat["topics"]:
        for src in topic["sources"]:
            ex = src["examples"]
            assert ex["python"] or ex["r"] or ex["mcp"], f"Missing example for {src['id']}"

    # llms.txt should link to concepts, recipes, openapi, and status endpoints
    r_llms = client.get("/llms.txt")
    assert b"/concepts.md" in r_llms.data
    assert b"/concepts.json" in r_llms.data
    assert b"/recipes.md" in r_llms.data
    assert b"/openapi.json" in r_llms.data
    assert b"/status.json" in r_llms.data


def test_recipes_and_crosswalks(client):
    r_html = client.get("/recipes")
    assert r_html.status_code == 200
    assert "text/html" in r_html.content_type
    assert b'data-recipe="us-fama-french-alpha"' in r_html.data
    assert b'data-recipe="brazil-event-study-nefin"' in r_html.data

    r_md = client.get("/recipes.md")
    assert r_md.status_code == 200
    assert "text/markdown" in r_md.content_type
    assert b"Fama-French" in r_md.data

    r_js = client.get("/recipes.json")
    assert r_js.status_code == 200
    recipes = r_js.get_json()["recipes"]
    assert len(recipes) >= 5

    # Every recipe source reference must exist in the catalog
    cat = client.get("/catalog.json").get_json()
    valid_ids = {s["id"] for t in cat["topics"] for s in t["sources"]}
    for rec in recipes:
        for sid in rec["sources"]:
            assert sid in valid_ids, f"Recipe {rec['slug']} references unknown source {sid}"

    # Identifier crosswalks in /concepts
    r_concepts = client.get("/concepts")
    assert b'id="crosswalks"' in r_concepts.data
    assert b"Financial Identifier Crosswalks" in r_concepts.data
    concepts_js = client.get("/concepts.json").get_json()
    assert len(concepts_js["crosswalks"]) >= 6


def test_source_permalinks_and_content_negotiation(client):
    r_html = client.get("/sources/sec-edgar")
    assert r_html.status_code == 200
    assert "text/html" in r_html.content_type
    assert b"SEC EDGAR" in r_html.data
    assert b"Report broken link" in r_html.data

    r_md = client.get("/sources/sec-edgar.md")
    assert r_md.status_code == 200
    assert "text/markdown" in r_md.content_type
    assert b"# SEC EDGAR" in r_md.data

    r_js = client.get("/sources/sec-edgar.json")
    assert r_js.status_code == 200
    payload = r_js.get_json()
    assert payload["id"] == "sec-edgar"
    assert payload["topic_slug"] == "corporate-filings"
    assert payload["survivorship_bias_free"] is True

    r_neg = client.get("/sources/sec-edgar", headers={"Accept": "application/json"})
    assert r_neg.status_code == 200
    assert r_neg.get_json()["id"] == "sec-edgar"

    assert client.get("/sources/non-existent-source").status_code == 404


def test_research_metadata_filters_openapi_status_and_ui_tools(client):
    # Every source should have frequency metadata populated
    cat = client.get("/catalog.json").get_json()
    for t in cat["topics"]:
        for s in t["sources"]:
            assert len(s["frequency"]) >= 1, f"Missing frequency metadata for {s['id']}"

    # API filters for frequency, survivorship_bias_free, and point_in_time
    r_sbf = client.get("/api/sources?region=BR&survivorship_bias_free=true&frequency=daily")
    assert r_sbf.status_code == 200
    ids = {s["id"] for s in r_sbf.get_json()["sources"]}
    assert "b3-market-data" in ids
    assert "yahoo-finance" not in ids

    r_pit = client.get("/api/sources?point_in_time=true")
    assert r_pit.status_code == 200
    assert r_pit.get_json()["count"] >= 10

    # OpenAPI 3.1 spec & status endpoint
    r_oa = client.get("/openapi.json")
    assert r_oa.status_code == 200
    oa = r_oa.get_json()
    assert oa["openapi"] == "3.1.0"
    assert "/api/sources" in oa["paths"]
    assert "/recipes.json" in oa["paths"]

    r_st = client.get("/status.json")
    assert r_st.status_code == 200
    assert "sources" in r_st.get_json()

    # Main UI includes Compare, Export for AI Agent, Cmd+K, Share link, and research filters
    r_idx = client.get("/")
    assert b'id="open-agent-export-btn"' in r_idx.data
    assert b'id="compare-bar"' in r_idx.data
    assert b'id="cmdk-modal"' in r_idx.data
    assert b'id="copy-share-url-btn"' in r_idx.data
    assert b'id="freq-filter"' in r_idx.data
    assert b'data-filter="sbf"' in r_idx.data


def test_google_analytics_tag_injection(monkeypatch):
    # Without GA_MEASUREMENT_ID, no Google tag should be rendered
    monkeypatch.delenv("GA_MEASUREMENT_ID", raising=False)
    app_off = create_app()
    app_off.config["TESTING"] = True
    with app_off.test_client() as c:
        r = c.get("/")
        assert b"googletagmanager.com" not in r.data

    # With a GA4 ID (G-...), gtag.js should be rendered on HTML pages
    monkeypatch.setenv("GA_MEASUREMENT_ID", "G-TEST123456")
    app_on = create_app()
    app_on.config["TESTING"] = True
    with app_on.test_client() as c:
        for path in ("/", "/recipes", "/concepts", "/tutorials", "/sources/sec-edgar", "/status", "/crosswalks"):
            r = c.get(path)
            assert r.status_code == 200
            assert b"https://www.googletagmanager.com/gtag/js?id=G-TEST123456" in r.data
            assert b"gtag('config', 'G-TEST123456');" in r.data

    # With a GTM ID (GTM-...), standard GTM loader snippet should be rendered
    monkeypatch.setenv("GA_MEASUREMENT_ID", "GTM-NM7GT3J6")
    app_gtm = create_app()
    app_gtm.config["TESTING"] = True
    with app_gtm.test_client() as c:
        for path in ("/", "/recipes", "/concepts", "/tutorials", "/sources/sec-edgar", "/status", "/crosswalks"):
            r = c.get(path)
            assert r.status_code == 200
            assert b"https://www.googletagmanager.com/gtm.js?id=" in r.data
            assert b"gtm.start" in r.data
            assert b"event:'gtm.js'" in r.data
            assert b"GTM-NM7GT3J6" in r.data
            assert b"gtag('config'" not in r.data


def test_bibtex_and_history_start_metadata(client):
    # Ken French should expose history_start=1926 and BibTeX citation across HTML, MD, JSON
    r_js = client.get("/sources/ken-french.json")
    assert r_js.status_code == 200
    kf = r_js.get_json()
    assert kf["history_start"] == 1926
    assert "@article{fama1993common" in kf["citation_bibtex"]

    r_html = client.get("/sources/ken-french")
    assert r_html.status_code == 200
    assert b"History from 1926" in r_html.data
    assert b'id="bibtex-citation"' in r_html.data
    assert b"Copy BibTeX" in r_html.data
    assert b"template=report-source-issue.yml" in r_html.data

    r_md = client.get("/sources/ken-french.md")
    assert r_md.status_code == 200
    assert b"History from: 1926" in r_md.data
    assert b"#### Academic Citation (BibTeX)" in r_md.data

    # API history_before filter
    r_hist = client.get("/api/sources?history_before=1950")
    assert r_hist.status_code == 200
    ids = {s["id"] for s in r_hist.get_json()["sources"]}
    assert "ken-french" in ids
    assert "shiller-damodaran-goyal" in ids
    assert "defillama" not in ids

    # Index has history filter and shareable URL aliases
    r_idx = client.get("/")
    assert b'id="history-filter"' in r_idx.data
    assert b"history_before" in r_idx.data
    assert b'href="/suggest"' in r_idx.data


def test_crosswalks_finder_and_status_page(client):
    # Standalone /crosswalks page and /crosswalks.json
    r_cw = client.get("/crosswalks")
    assert r_cw.status_code == 200
    assert "text/html" in r_cw.content_type
    assert b'id="crosswalk-finder"' in r_cw.data
    assert b'id="cw-have"' in r_cw.data
    assert b'id="cw-need"' in r_cw.data
    assert b"cw-copy-btn" in r_cw.data

    r_cw_js = client.get("/crosswalks.json")
    assert r_cw_js.status_code == 200
    cws = r_cw_js.get_json()["crosswalks"]
    assert len(cws) >= 6
    assert all(cw["example_code"] for cw in cws)

    # /concepts also includes the interactive finder
    r_concepts = client.get("/concepts")
    assert b'id="crosswalk-finder"' in r_concepts.data

    # Public /status HTML page + JSON content negotiation
    r_st = client.get("/status")
    assert r_st.status_code == 200
    assert "text/html" in r_st.content_type
    assert b"Endpoint Health" in r_st.data
    assert b'id="status-tbody"' in r_st.data

    r_st_neg = client.get("/status", headers={"Accept": "application/json"})
    assert r_st_neg.status_code == 200
    assert "sources" in r_st_neg.get_json()


def test_structured_footer_across_pages(client):
    for path in ("/", "/recipes", "/concepts", "/crosswalks", "/tutorials", "/status", "/sources/sec-edgar"):
        r = client.get(path)
        assert r.status_code == 200
        assert b'class="site-footer"' in r.data
        assert b"Learn &amp; Research" in r.data
        assert b"Developers &amp; AI Agents" in r.data
        assert b"Quality &amp; Contribute" in r.data
        assert b'href="/concepts"' in r.data
        assert b'href="/tutorials"' in r.data
        assert b'href="/crosswalks"' in r.data
        assert b'href="/status"' in r.data


def test_robots_and_sitemap_default(client):
    r_robots = client.get("/robots.txt")
    assert r_robots.status_code == 200
    assert "text/plain" in r_robots.content_type
    assert b"User-agent: *" in r_robots.data
    assert b"Allow: /" in r_robots.data
    assert b"Sitemap: http://localhost/sitemap.xml" in r_robots.data

    r_sm = client.get("/sitemap.xml")
    assert r_sm.status_code == 200
    assert "application/xml" in r_sm.content_type
    assert b"<urlset" in r_sm.data
    assert b"<loc>http://localhost/</loc>" in r_sm.data
    assert b"<loc>http://localhost/recipes</loc>" in r_sm.data
    assert b"<loc>http://localhost/concepts</loc>" in r_sm.data
    assert b"<loc>http://localhost/tutorials</loc>" in r_sm.data
    assert b"<loc>http://localhost/crosswalks</loc>" in r_sm.data
    assert b"<loc>http://localhost/status</loc>" in r_sm.data
    assert b"<loc>http://localhost/sources/sec-edgar</loc>" in r_sm.data


def test_seo_site_url_canonical_and_verification(monkeypatch):
    monkeypatch.setenv("SITE_URL", "https://catalog.example.com/")
    monkeypatch.setenv("GOOGLE_SITE_VERIFICATION", "verify-token-123")
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as c:
        r_robots = c.get("/robots.txt")
        assert b"Sitemap: https://catalog.example.com/sitemap.xml" in r_robots.data

        r_sm = c.get("/sitemap.xml")
        assert b"<loc>https://catalog.example.com/</loc>" in r_sm.data
        assert b"<loc>https://catalog.example.com/sources/sec-edgar</loc>" in r_sm.data

        for path in ("/", "/recipes", "/concepts", "/tutorials", "/sources/sec-edgar", "/status", "/crosswalks"):
            r = c.get(f"{path}?browse=1")
            assert r.status_code == 200
            expected = f'<link rel="canonical" href="https://catalog.example.com{path}" />'.encode()
            assert expected in r.data
            assert b'<meta name="google-site-verification" content="verify-token-123" />' in r.data
            assert b'<meta property="og:title"' in r.data


def test_status_history_and_uptime(tmp_path):
    import json
    from app.loader import classify_status
    from scripts.check_links import _load_existing_history

    # Differentiated issue classification
    assert classify_status(True, "OK   200")["category"] == "healthy"
    c401 = classify_status(False, "FAIL 401", "https://brapi.dev/api/quote/{ticker}?token={KEY}")
    assert c401["state"] == "notice"
    assert c401["category"] == "auth_required"
    assert c401["category_label"] == "Auth required"
    assert c401["http_status"] == 401

    c403 = classify_status(False, "FAIL 403", "https://example.com/docs")
    assert c403["state"] == "notice"
    assert c403["category"] == "access_restricted"

    c429 = classify_status(False, "FAIL 429", "https://api.example.com")
    assert c429["state"] == "notice"
    assert c429["category"] == "rate_limited"

    c405 = classify_status(False, "FAIL 405", "https://api.openfigi.com/v3/mapping")
    assert c405["state"] == "notice"
    assert c405["category"] == "params_required"

    c404 = classify_status(False, "FAIL 404", "https://example.com/missing")
    assert c404["state"] == "issue"
    assert c404["category"] == "not_found"

    # A bare API root is expected to 404 without parameters, so it is a notice, not an issue
    c404_root = classify_status(False, "FAIL 404", "https://community-api.coinmetrics.io/v4/")
    assert c404_root["state"] == "notice"
    assert c404_root["category"] == "params_required"

    c503 = classify_status(False, "FAIL 503", "https://example.com")
    assert c503["state"] == "issue"
    assert c503["category"] == "server_error"

    cto = classify_status(False, "ERR  URLError: <urlopen error timed out>", "https://example.com")
    assert cto["state"] == "issue"
    assert cto["category"] == "timeout"

    # Legacy status.json without history should backfill one entry with classified states
    legacy_file = tmp_path / "status.json"
    legacy_file.write_text(
        json.dumps(
            {
                "checked_at": "2026-12-01T09:00:00Z",
                "sources": {
                    "sec-edgar": {"ok": True, "url": "https://www.sec.gov", "detail": "OK 200"},
                    "brapi": {"ok": False, "url": "https://brapi.dev", "detail": "FAIL 401"},
                    "yahoo-finance": {"ok": False, "url": "https://finance.yahoo.com", "detail": "ERR timed out"},
                },
            }
        ),
        encoding="utf-8",
    )
    backfilled = _load_existing_history(legacy_file)
    assert len(backfilled) == 1
    assert backfilled[0]["checked_at"] == "2026-12-01T09:00:00Z"
    assert backfilled[0]["healthy"] == 1
    assert backfilled[0]["notices"] == 1
    assert backfilled[0]["issues"] == 1
    assert backfilled[0]["sources"] == {"sec-edgar": "ok", "brapi": "notice", "yahoo-finance": "issue"}

    # App /status and /sources/<id> render differentiated issue types & history
    app = create_app()
    app.config["TESTING"] = True
    app.config["STATUS"] = {
        "checked_at": "2026-12-11T11:23:24Z",
        "sources": {
            "sec-edgar": {"ok": True, "url": "https://www.sec.gov", "detail": "OK 200"},
            "brapi": {"ok": False, "url": "https://brapi.dev/api/quote/{ticker}?token={KEY}", "detail": "FAIL 401"},
            "yahoo-finance": {"ok": False, "url": "https://finance.yahoo.com", "detail": "ERR timed out"},
        },
        "history": [
            {
                "checked_at": "2026-12-04T09:00:00Z",
                "total": 3,
                "healthy": 2,
                "notices": 1,
                "issues": 0,
                "sources": {"sec-edgar": "ok", "brapi": "notice", "yahoo-finance": "ok"},
            },
            {
                "checked_at": "2026-12-11T11:23:24Z",
                "total": 3,
                "healthy": 1,
                "notices": 1,
                "issues": 1,
                "sources": {"sec-edgar": "ok", "brapi": "notice", "yahoo-finance": "issue"},
            },
        ],
    }
    with app.test_client() as c:
        r_js = c.get("/status.json")
        assert r_js.status_code == 200
        assert len(r_js.get_json()["history"]) == 2

        r_html = c.get("/status")
        assert r_html.status_code == 200
        assert b'id="check-history"' in r_html.data
        assert b"Recent Check History" in r_html.data
        assert b"Auth / API notice" in r_html.data
        assert b"Auth required" in r_html.data
        assert b"Timeout" in r_html.data
        assert b"100%" in r_html.data
        assert b"50%" in r_html.data
        assert b"spark-bar ok" in r_html.data
        assert b"spark-bar notice" in r_html.data
        assert b"spark-bar err" in r_html.data

        r_brapi = c.get("/sources/brapi")
        assert r_brapi.status_code == 200
        assert b"Auth required" in r_brapi.data


def test_license_and_redistribution_metadata(client):
    r = client.get("/catalog.json")
    assert r.status_code == 200
    data = r.get_json()
    sources = [s for t in data["topics"] for s in t["sources"]]
    assert len(sources) >= 49
    for s in sources:
        assert s["license"] in {
            "public-domain",
            "open-data",
            "academic-research",
            "personal-non-commercial",
            "commercial-restricted",
        }, f"Missing/invalid license for {s['id']}"
        assert s["redistribution"] in {
            "allowed",
            "with-attribution",
            "no-redistribution",
        }, f"Missing/invalid redistribution for {s['id']}"
        assert s["license_note"], f"Missing license_note for {s['id']}"

    # Filter API by license and redistribution
    r_pd = client.get("/api/sources?license=public-domain")
    assert r_pd.status_code == 200
    pd_ids = {s["id"] for s in r_pd.get_json()["sources"]}
    assert "sec-edgar" in pd_ids
    assert "economatica" not in pd_ids

    r_red = client.get("/api/sources?redistribution=allowed")
    assert r_red.status_code == 200
    red_ids = {s["id"] for s in r_red.get_json()["sources"]}
    assert "sec-edgar" in red_ids
    assert "yahoo-finance" not in red_ids

    # Source page and markdown include license info
    r_src = client.get("/sources/sec-edgar")
    assert r_src.status_code == 200
    assert b"License &amp; redistribution" in r_src.data
    assert b"public domain" in r_src.data.lower()

    r_md = client.get("/sources/cvm-open-data.md")
    assert r_md.status_code == 200
    assert b"**License:**" in r_md.data
    assert b"`open-data`" in r_md.data


def test_coverage_matrix_and_timeline(client):
    r_html = client.get("/coverage")
    assert r_html.status_code == 200
    assert "text/html" in r_html.content_type
    assert b"Coverage &amp; Overlap Matrix" in r_html.data
    assert b"Historical Coverage Timeline" in r_html.data
    assert b'id="coverage-bootstrap"' in r_html.data

    r_neg = client.get("/coverage", headers={"Accept": "application/json"})
    assert r_neg.status_code == 200
    assert "application/json" in r_neg.content_type

    r_json = client.get("/coverage.json")
    assert r_json.status_code == 200
    payload = r_json.get_json()
    assert {"BR", "US", "GLOBAL", "EU", "UK", "JP", "KR", "CA"}.issubset(set(payload["regions"]))
    assert payload["current_year"] >= 2026
    assert len(payload["topics"]) >= 9
    assert payload["summary"]["total_sources"] >= 100
    assert payload["summary"]["free_sources"] > 0
    assert payload["summary"]["redistributable_sources"] > 0
    assert payload["summary"]["earliest_year"] <= 1871
    assert "sec-edgar" in payload["matrix"]["corporate-filings"]["US"]
    assert "cvm-open-data" in payload["matrix"]["corporate-filings"]["BR"]
    assert "aikstockdata" in payload["matrix"]["equities"]["KR"]
    assert "j-quants" in payload["matrix"]["equities"]["JP"]

    # Discovery endpoints include /coverage
    assert b"/coverage" in client.get("/llms.txt").data
    assert b"/coverage" in client.get("/sitemap.xml").data
    assert "/coverage.json" in client.get("/openapi.json").get_json()["paths"]


def test_index_slim_payload_and_gzip(client):
    import gzip

    r = client.get("/")
    assert r.status_code == 200
    assert len(r.data) < 350_000, f"Expected slimmed / < 350 KB, got {len(r.data):,} bytes"

    r_gz = client.get("/", headers={"Accept-Encoding": "gzip"})
    assert r_gz.status_code == 200
    assert r_gz.headers.get("Content-Encoding") == "gzip"
    assert len(r_gz.data) < 65_000, f"Expected gzipped / < 65 KB, got {len(r_gz.data):,} bytes"
    assert len(r_gz.data) < len(r.data)
    decompressed = gzip.decompress(r_gz.data)
    assert b"Data Catalog for Finance" in decompressed


def test_shared_navbar_and_theme_toggle_across_pages(client):
    for path in ("/", "/routing", "/coverage", "/recipes", "/concepts", "/tutorials", "/crosswalks", "/status", "/suggest", "/mcp", "/topics/equities", "/sources/sec-edgar"):
        r = client.get(path)
        assert r.status_code == 200, f"Non-200 on {path}: {r.status_code}"
        assert b'href="/routing"' in r.data
        assert b'href="/coverage"' in r.data
        assert b'href="/suggest"' in r.data
        assert b'id="theme-toggle-btn"' in r.data
        assert b'id="open-cmdk-btn"' in r.data
        assert b'/static/app.js' in r.data


def test_routing_matrix_endpoints(client):
    r_html = client.get("/routing")
    assert r_html.status_code == 200
    assert b"Quick-Routing Decision Matrix" in r_html.data
    assert b'id="rt-tbody"' in r_html.data

    r_json = client.get("/routing.json")
    assert r_json.status_code == 200
    assert len(r_json.get_json()["routing"]) >= 40

    r_md = client.get("/routing.md")
    assert r_md.status_code == 200
    assert "text/markdown" in r_md.content_type
    assert b"Agent Quick-Routing Decision Matrix" in r_md.data

    r_neg = client.get("/routing", headers={"Accept": "application/json"})
    assert r_neg.status_code == 200
    assert "routing" in r_neg.get_json()


def test_topic_html_pages_and_jsonld(client):
    r = client.get("/topics/corporate-filings")
    assert r.status_code == 200
    assert "text/html" in r.content_type
    assert b"application/ld+json" in r.data
    assert b"SEC EDGAR" in r.data
    assert client.get("/topics/does-not-exist").status_code == 404


def test_source_enhancements_alternatives_curl_bibtex(client):
    r_yf = client.get("/sources/yahoo-finance")
    assert r_yf.status_code == 200
    assert b"application/ld+json" in r_yf.data
    assert b'property="og:image"' in r_yf.data
    assert b"Alternatives &amp; similar sources" in r_yf.data
    assert b"Auto-generated citation" in r_yf.data
    assert b"Academic citation (BibTeX)" in r_yf.data
    assert b"Connected MCP servers" in r_yf.data

    r_sec = client.get("/sources/sec-edgar")
    assert r_sec.status_code == 200
    assert b"data-lang=\"curl\"" in r_sec.data
    assert b"Preview sample" in r_sec.data
    assert b"Related identifier crosswalks" in r_sec.data


def test_api_search_index_and_stack(client):
    r_idx = client.get("/api/search-index.json")
    assert r_idx.status_code == 200
    idx = r_idx.get_json()
    assert len(idx["sources"]) >= 100
    assert len(idx["topics"]) >= 9
    assert len(idx["recipes"]) >= 9
    assert len(idx["routing"]) >= 40

    r_stack = client.get("/api/stack?ids=sec-edgar,fred,eodhd")
    assert r_stack.status_code == 200
    st = r_stack.get_json()
    assert st["count"] == 3
    assert "@misc{" in st["combined_bibtex"] or "@article{" in st["combined_bibtex"]
    cfgs = st["mcp_configs"]
    assert "claude_desktop" in cfgs and "cursor" in cfgs and "vscode" in cfgs and "claude_code" in cfgs
    # Verify remote HTTP MCP servers produce structured url entries, never {"note": ...}
    for srv_key, srv_cfg in cfgs["claude_desktop"]["mcpServers"].items():
        assert "note" not in srv_cfg, f"Unexpected fallback note for MCP server {srv_key}: {srv_cfg}"


def test_api_preview_safety_and_mock(client, monkeypatch):
    import io
    import urllib.request

    assert client.get("/api/preview?source_id=nonexistent&endpoint_idx=0").status_code == 404
    # Paid/freemium sources must be rejected
    assert client.get("/api/preview?source_id=alpha-vantage&endpoint_idx=0").status_code == 400
    # Binary/archive endpoints must be rejected
    sec = client.get("/sources/sec-edgar.json").get_json()
    zip_idx = next(i for i, ep in enumerate(sec["endpoints"]) if ep["url"].endswith(".zip"))
    assert client.get(f"/api/preview?source_id=sec-edgar&endpoint_idx={zip_idx}").status_code == 400

    class DummyResp:
        status = 200
        headers = {"Content-Type": "application/json"}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, n=-1):
            return b'{"hello": "world"}'[:n]

    monkeypatch.setattr(urllib.request, "urlopen", lambda req, timeout=8: DummyResp())
    r_ok = client.get("/api/preview?source_id=ny-fed-markets&endpoint_idx=0")
    assert r_ok.status_code == 200
    data = r_ok.get_json()
    assert data["ok"] is True
    assert data["status_code"] == 200
    assert data["format"] == "json"
    assert '"hello": "world"' in data["preview"]


def test_mcp_server_endpoint(client):
    r_html = client.get("/mcp")
    assert r_html.status_code == 200
    assert b"Catalog MCP Server" in r_html.data

    r_info = client.get("/mcp", headers={"Accept": "application/json"})
    assert r_info.status_code == 200
    assert "search_sources" in r_info.get_json()["tools"]

    r_init = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert r_init.status_code == 200
    assert r_init.get_json()["result"]["serverInfo"]["name"] == "catalog-finance"

    r_notif = client.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert r_notif.status_code == 202

    r_ping = client.post("/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "ping"})
    assert r_ping.status_code == 200
    assert r_ping.get_json()["result"] == {}

    r_tools = client.post("/mcp", json={"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
    tool_names = {t["name"] for t in r_tools.get_json()["result"]["tools"]}
    assert tool_names == {
        "search_sources",
        "get_source",
        "recommend_data_stack",
        "find_crosswalk",
        "get_recipe",
        "generate_mcp_config",
    }

    for tid, tool, args in [
        (4, "search_sources", {"region": "BR", "limit": 3}),
        (5, "get_source", {"source_id": "sec-edgar"}),
        (6, "recommend_data_stack", {"goal": "Brazilian event study"}),
        (7, "find_crosswalk", {"region": "US", "from_id": "ticker"}),
        (8, "get_recipe", {"slug": "us-corporate-bond-spreads"}),
        (9, "generate_mcp_config", {"region": "BR", "client": "cursor"}),
    ]:
        r_call = client.post("/mcp", json={"jsonrpc": "2.0", "id": tid, "method": "tools/call", "params": {"name": tool, "arguments": args}})
        assert r_call.status_code == 200
        assert r_call.get_json()["result"]["isError"] is False

    r_res = client.post("/mcp", json={"jsonrpc": "2.0", "id": 10, "method": "resources/list"})
    assert r_res.status_code == 200
    assert any(res["uri"] == "catalog://llms.txt" for res in r_res.get_json()["result"]["resources"])

    r_read = client.post("/mcp", json={"jsonrpc": "2.0", "id": 11, "method": "resources/read", "params": {"uri": "catalog://routing"}})
    assert r_read.status_code == 200
    assert "Quick-Routing" in r_read.get_json()["result"]["contents"][0]["text"]

    r_bad = client.post("/mcp", json={"jsonrpc": "2.0", "id": 12, "method": "unknown/method"})
    assert r_bad.get_json()["error"]["code"] == -32601


def test_suggest_feed_sitemap_and_og_image(client):
    r_sug = client.get("/suggest")
    assert r_sug.status_code == 200
    assert b"Generated YAML Entry" in r_sug.data

    r_feed = client.get("/feed.xml")
    assert r_feed.status_code == 200
    assert "atom+xml" in r_feed.content_type
    assert b"<feed" in r_feed.data and b"<entry>" in r_feed.data

    r_sm = client.get("/sitemap.xml")
    assert b"/topics/equities" in r_sm.data
    assert b"/routing" in r_sm.data
    assert b"/suggest" in r_sm.data
    assert b"/mcp" in r_sm.data

    r_og = client.get("/static/og-image.png")
    assert r_og.status_code == 200
    assert "image/png" in r_og.content_type
    assert len(r_og.data) > 5000

    # Verify all 9 recipes including the 4 new ones render on /recipes
    r_rec = client.get("/recipes")
    for slug in (
        "us-corporate-bond-spreads",
        "us-brazil-bank-balance-sheets",
        "macro-policy-uncertainty-volatility",
        "eu-esef-xbrl-filings",
    ):
        assert slug.encode() in r_rec.data
