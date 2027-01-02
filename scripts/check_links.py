#!/usr/bin/env python3
"""Verify concrete HTTP/HTTPS URLs and key sample API endpoints in CATALOG.md.

Uses only the Python standard library so it can run anywhere (locally or in CI).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT_DIR / "CATALOG.md"
STATUS_PATH = ROOT_DIR / "data" / "status.json"
USER_AGENT = "CatalogFinanceChecker/1.0 contact@msperlin.com"
MAX_HISTORY = 52

# Concrete sample endpoints to verify templated APIs in CATALOG.md
SAMPLE_ENDPOINTS = [
    ("SEC company_tickers.json", "https://www.sec.gov/files/company_tickers.json"),
    ("SEC company_tickers_exchange.json", "https://www.sec.gov/files/company_tickers_exchange.json"),
    ("SEC company_tickers_mf.json", "https://www.sec.gov/files/company_tickers_mf.json"),
    ("SEC submissions (AAPL)", "https://data.sec.gov/submissions/CIK0000320193.json"),
    ("SEC companyfacts (AAPL)", "https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json"),
    ("SEC frames (Revenues CY2024)", "https://data.sec.gov/api/xbrl/frames/us-gaap/Revenues/USD/CY2024.json"),
    ("SEC bulk companyfacts.zip", "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip"),
    ("SEC bulk submissions.zip", "https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip"),
    ("SEC EFTS search-index", "https://efts.sec.gov/LATEST/search-index?q=%22artificial+intelligence%22&forms=10-K"),
    ("CVM dados CIA_ABERTA", "https://dados.cvm.gov.br/dados/CIA_ABERTA/"),
    ("BCB SGS (Selic 11)", "https://api.bcb.gov.br/dados/serie/bcdata.sgs.11/dados/ultimos/5?formato=json"),
    ("BCB Olinda PTAX", "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/Moedas?$format=json"),
    ("BCB Olinda IF.data", "https://olinda.bcb.gov.br/olinda/servico/IFDATA/versao/v1/odata/ListaDeRelatorio()?$format=json"),
    ("FRED zero-auth CSV (CPIAUCSL)", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL"),
    ("US Treasury Fiscal Data", "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/avg_interest_rates?page[size]=1"),
    ("NY Fed SOFR API", "https://markets.newyorkfed.org/api/rates/secured/sofr/last/5.json"),
    ("World Bank API", "https://api.worldbank.org/v2/country/BRA/indicator/NY.GDP.MKTP.CD?format=json&per_page=1"),
    ("IPEA OData API", "https://www.ipeadata.gov.br/api/odata4/Metadados('PRECOS12_IPCA12')"),
    ("IBGE SIDRA API", "https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/last%201"),
    ("GLEIF LEI API", "https://api.gleif.org/api/v1/lei-records?page[size]=1"),
    ("DeFiLlama API", "https://api.llama.fi/protocols"),
    ("CBOE VIX History CSV", "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"),
    ("FDIC BankFind Institutions API", "https://banks.data.fdic.gov/api/institutions?limit=1"),
    ("Fed GSW Nominal Yield Curve CSV", "https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv"),
    ("Bank of Canada Valet API", "https://www.bankofcanada.ca/valet/observations/FXUSDCAD/json?recent=5"),
    ("DBnomics Providers API", "https://api.db.nomics.world/v22/providers"),
    ("Eurostat HICP API", "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_manr?geo=EA&coicop=CP00&lastTimePeriod=1"),
    ("Tesouro SICONFI API", "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/entes"),
    ("OFR Hedge Fund Monitor API", "https://data.financialresearch.gov/hf/v1/metadata/mnemonics"),
    ("CCEE Dados Abertos CKAN API", "https://dadosabertos.ccee.org.br/api/3/action/package_list"),
    ("Deribit BTC Index API", "https://www.deribit.com/api/v2/public/get_index_price?index_name=btc_usd"),
    ("Climate TRACE v7 Sectors API", "https://api.climatetrace.org/v7/definitions/sectors"),
    ("USAspending Agencies API", "https://api.usaspending.gov/api/v2/references/toptier_agencies/"),
    ("US Senate LDA API v1", "https://lda.gov/api/v1/"),
]

# Base API roots that intentionally return 400/404/405 without query params or POST body
SKIP_PREFIXES = (
    "https://www.alphavantage.co/query",
    "https://eodhd.com/api/",
    "https://api.polygon.io/",
    "https://api.openfigi.com/v3/mapping",
    "https://api.bls.gov/publicAPI/v2/timeseries/data/",
    "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/CotacaoDolarPeriodo",
    "https://api.eia.gov/v2/",
    "https://api.coingecko.com/api/v3/",
    "https://api.binance.com/api/v3/klines",
    "https://community-api.coinmetrics.io/v4/",
    "https://api.gdeltproject.org/api/v2/doc/doc",
    "https://publicreporting.cftc.gov/resource/",
    "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/",
    "https://markets.newyorkfed.org/api/",
    "https://stats.bis.org/api/v2/",
    "https://data-api.ecb.europa.eu/service/data/",
    "https://www.ipeadata.gov.br/api/odata4/",
    "https://apisidra.ibge.gov.br/values/",
    "https://api.worldbank.org/v2/",
    "http://dataservices.imf.org/REST/SDMX_JSON.svc/",
    "https://sdmx.oecd.org/public/rest/data/",
    "https://mcp.alphavantage.co/mcp",
    "https://mcp.eodhd.com/v2/mcp",
    "https://mcp.aikstockdata.com/mcp",
    "https://api.feel.cash/mcp",
    "https://mcp.stlouisfed.org",
    "https://mcp.twelvedata.com/mcp",
    "https://api.hyperliquid.xyz/info",
    "https://api.usaspending.gov/api/v2/search/spending_by_award/",
    "https://site.financialmodelingprep.com/developer/docs",
    "https://yields.llama.fi/",
    "https://coins.llama.fi/",
    "https://api.llama.fi/",
    "https://www.sec.gov/data-research/sec-markets-data/",
)

URL_RE = re.compile(r"https?://[^\s>\"`]+")


def extract_urls(text: str) -> list[str]:
    urls: set[str] = set()
    for match in URL_RE.findall(text):
        url = match.rstrip(".,;:)")
        if url.endswith("'") and url.count("'") % 2 == 1:
            url = url[:-1]
        # Re-balance unmatched closing paren only if URL contains an opening paren (e.g. OData)
        if "(" in url and url.count("(") > url.count(")"):
            url += ")"
        if "{" in url or "}" in url or "..." in url:
            continue
        if any(url == p or url.startswith(p) and ("..." in match or p.endswith("CotacaoDolarPeriodo")) for p in SKIP_PREFIXES):
            continue
        urls.add(url)
    return sorted(urls)


def check_url(label: str, url: str) -> tuple[bool, str]:
    headers = {"User-Agent": USER_AGENT}
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                if 200 <= resp.status < 400:
                    return True, f"OK   {resp.status} | {label} | {url}"
        except urllib.error.HTTPError as exc:
            if method == "HEAD" and exc.code in (400, 403, 404, 405, 406, 501):
                continue
            return False, f"FAIL {exc.code} | {label} | {url}"
        except Exception as exc:
            if method == "HEAD":
                continue
            return False, f"ERR  {type(exc).__name__}: {exc} | {label} | {url}"
    return False, f"FAIL     | {label} | {url}"


def _load_existing_history(status_path: Path) -> list[dict[str, object]]:
    """Read prior check history from data/status.json if it exists."""
    if not status_path.exists():
        return []
    try:
        prev = json.loads(status_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    if not isinstance(prev, dict):
        return []
    history = prev.get("history")
    if isinstance(history, list) and history:
        return [h for h in history if isinstance(h, dict) and "checked_at" in h]
    # Backfill a single entry from legacy status.json without a history list
    prev_checked = prev.get("checked_at")
    prev_sources = prev.get("sources")
    if prev_checked and isinstance(prev_sources, dict) and prev_sources:
        sys.path.insert(0, str(ROOT_DIR))
        from app.loader import classify_status

        compact: dict[str, str] = {}
        for k, v in prev_sources.items():
            if not isinstance(v, dict):
                continue
            cls = classify_status(bool(v.get("ok")), str(v.get("detail") or ""), str(v.get("url") or ""))
            compact[k] = cls["state"]
        healthy = sum(1 for st in compact.values() if st == "ok")
        notices = sum(1 for st in compact.values() if st == "notice")
        errors = sum(1 for st in compact.values() if st == "issue")
        return [
            {
                "checked_at": prev_checked,
                "total": len(compact),
                "healthy": healthy,
                "notices": notices,
                "issues": errors,
                "sources": compact,
            }
        ]
    return []


def _pick_source_check_url(src) -> str:
    """Select the best URL to check for a source: health_check_url > portal_url > concrete endpoint."""
    if getattr(src, "health_check_url", ""):
        return src.health_check_url
    if src.portal_url:
        return src.portal_url
    for ep in src.endpoints:
        if ep.url and "{" not in ep.url and "}" not in ep.url and "..." not in ep.url:
            return ep.url
    return src.endpoints[0].url if src.endpoints else ""


def write_source_status(url_results: dict[str, tuple[bool, str]]) -> None:
    """Write per-source health status and rolling check history to data/status.json."""
    sys.path.insert(0, str(ROOT_DIR))
    from app.loader import classify_status, load_catalog

    catalog = load_catalog()
    source_urls: list[tuple[object, str]] = []
    missing: dict[str, str] = {}
    for topic in catalog.topics:
        for src in topic.sources:
            url = _pick_source_check_url(src)
            if not url:
                continue
            source_urls.append((src, url))
            if url not in url_results and url not in missing:
                missing[url] = src.name

    if missing:
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(check_url, name, url): url for url, name in missing.items()}
            for fut in as_completed(futures):
                url = futures[fut]
                url_results[url] = fut.result()

    sources_status: dict[str, dict[str, object]] = {}
    for src, url in source_urls:
        ok, msg = url_results[url]
        detail = msg.split("|")[0].strip()
        classified = classify_status(ok, detail, url)
        sources_status[src.id] = {
            "ok": ok,
            "state": classified["state"],
            "category": classified["category"],
            "category_label": classified["category_label"],
            "category_hint": classified["category_hint"],
            "http_status": classified["http_status"],
            "url": url,
            "detail": detail,
        }

    checked_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    compact_sources = {k: str(v["state"]) for k, v in sources_status.items()}
    healthy = sum(1 for st in compact_sources.values() if st == "ok")
    notices = sum(1 for st in compact_sources.values() if st == "notice")
    errors = sum(1 for st in compact_sources.values() if st == "issue")
    entry: dict[str, object] = {
        "checked_at": checked_at,
        "total": len(compact_sources),
        "healthy": healthy,
        "notices": notices,
        "issues": errors,
        "sources": compact_sources,
    }

    history = _load_existing_history(STATUS_PATH)
    if not history or history[-1].get("checked_at") != checked_at:
        history.append(entry)
    else:
        history[-1] = entry
    history = history[-MAX_HISTORY:]

    payload = {
        "checked_at": checked_at,
        "sources": sources_status,
        "history": history,
    }
    STATUS_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote health status for {len(sources_status)} sources ({len(history)} historical runs) to {STATUS_PATH}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify links in CATALOG.md.")
    parser.add_argument(
        "--write-status",
        action="store_true",
        help="Also write per-source health badges to data/status.json",
    )
    args = parser.parse_args()

    text = CATALOG_PATH.read_text(encoding="utf-8")
    doc_urls = [(u, u) for u in extract_urls(text)]
    seen = {u for _, u in SAMPLE_ENDPOINTS}
    targets = list(SAMPLE_ENDPOINTS) + [
        ("CATALOG link", u) for _, u in doc_urls if u not in seen
    ]

    failures: list[str] = []
    url_results: dict[str, tuple[bool, str]] = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(check_url, label, url): (label, url) for label, url in targets}
        for fut in as_completed(futures):
            _, url = futures[fut]
            ok, msg = fut.result()
            url_results[url] = (ok, msg)
            print(msg)
            if not ok:
                failures.append(msg)

    if args.write_status:
        write_source_status(url_results)

    print(f"\nChecked {len(targets)} URLs: {len(targets) - len(failures)} passed, {len(failures)} failed.")
    if failures:
        print("\nFailures:")
        for f in failures:
            print("  -", f)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
