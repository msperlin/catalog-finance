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

## Contributing

1. Edit or add a YAML entry under [`data/topics/`](data/topics/) (or [`data/meta.yaml`](data/meta.yaml)).
2. Run `uv run python scripts/export_markdown.py` to sync [`CATALOG.md`](CATALOG.md).
3. Run `uv run pytest` and `python3 scripts/check_links.py`.
4. Open a PR!
