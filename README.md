# catalog-finance

An online, agent-readable catalog and Flask web service of **public financial and economic data repositories** — covering Global/US and Brazilian datasets across REST/bulk endpoints, R packages, Python libraries, and MCP servers.

👉 **Static Markdown:** [`CATALOG.md`](CATALOG.md)  
👉 **Single Source of Truth:** [`data/meta.yaml`](data/meta.yaml) + [`data/topics/*.yaml`](data/topics/)

---

## Endpoints for AI Agents & Humans

| Path | Content-Type | Purpose |
| --- | --- | --- |
| `/` | `text/html` *(or negotiated)* | Searchable web UI for humans; send `Accept: application/json` or `Accept: text/markdown` for agent output |
| `/llms.txt` | `text/markdown` | Concise `llmstxt.org` index linking to all agent endpoints and per-topic files |
| `/llms-full.txt` or `/CATALOG.md` | `text/markdown` | Complete catalog in a single request |
| `/catalog.json` | `application/json` | Full typed JSON catalog (CORS `*` enabled) |
| `/catalog.schema.json` | `application/json` | JSON Schema generated from Pydantic models |
| `/api/sources` | `application/json` | Filterable query API (`?region=BR&auth=no-auth&ecosystem=mcp&topic=corporate-filings&msperlin=true&q=sec`) |
| `/topics/<slug>.md` & `.json` | `text/markdown` / `application/json` | Single-topic slice for context-constrained agents |
| `/robots.txt` & `/sitemap.xml` | `text/plain` / `application/xml` | Search engine crawl rules and dynamic XML sitemap |
| `/healthz` | `application/json` | Health check with topic/source counts |

### Raw GitHub URL (No Server Needed)

```text
https://raw.githubusercontent.com/msperlin/catalog-finance/main/CATALOG.md
```

---

## Local Development

```bash
# Install dependencies (Python 3.11+)
uv sync

# Run Flask dev server
uv run flask --app app run --debug

# Regenerate CATALOG.md after editing data/*.yaml
uv run python scripts/export_markdown.py

# Run test suite
uv run pytest

# Verify live endpoints and links in CATALOG.md
python3 scripts/check_links.py
```

---

## Deploy to Google Cloud Run

The included [`Dockerfile`](Dockerfile) runs Flask under `gunicorn` with zero database dependencies (YAML is validated and cached in memory at startup):

```bash
gcloud run deploy catalog-finance \
  --source . \
  --region us-central1 \
  --allow-unauthenticated
```

Tip: Place **Cloudflare** in front of your custom Cloud Run domain to cache `/catalog.json`, `/llms.txt`, and `/` at the edge.

---

## Google Analytics / Tag Manager

All HTML pages include an optional Google tag controlled by the `GA_MEASUREMENT_ID` environment variable — supporting both Google Tag Manager (`GTM-...` via `gtm.js`) and Google Analytics 4 (`G-...` via `gtag.js`). When unset (e.g. during local development), no tracking script is rendered.

### Setup

1. Copy your Google Tag / Measurement ID (`GTM-XXXXXXXX` or `G-XXXXXXXXXX`).
2. Set `GA_MEASUREMENT_ID` on your Cloud Run service:

   ```bash
   gcloud run services update catalog-finance \
     --region us-east1 \
     --update-env-vars GA_MEASUREMENT_ID=GTM-NM7GT3J6
   ```

   *(Or add it in **Google Cloud Console → Cloud Run → `catalog-finance` → Edit & Deploy New Revision → Variables & Secrets**.)*

3. To test locally:

   ```bash
   GA_MEASUREMENT_ID=GTM-NM7GT3J6 uv run flask --app app run --debug
   ```

---

## Contributing

1. Edit or add a YAML entry under [`data/topics/`](data/topics/) (or [`data/meta.yaml`](data/meta.yaml)).
2. Run `uv run python scripts/export_markdown.py` to sync [`CATALOG.md`](CATALOG.md).
3. Run `uv run pytest` and `python3 scripts/check_links.py`.
4. Open a PR!
