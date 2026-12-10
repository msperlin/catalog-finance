# Public Financial & Economic Data Catalog (`CATALOG.md`)

> **Machine-Readable Reference for AI Agents & Quant Researchers**  
> **Scope:** Global & Brazil public financial/economic data repositories, REST/bulk endpoints, R packages, Python libraries, and MCP servers.  
> **Maintainer:** Marcelo S. Perlin ([github.com/msperlin](https://github.com/msperlin))  
> **Last Verified:** 2026-12-10

---

## How AI Agents Should Use This File

1. Start with the Quick-Routing Matrix (or GET /api/sources) to pick the best source in one lookup.
2. Prefer zero-config sources first: prioritize no-auth and user-agent sources before asking for an API key (free-key / freemium).
3. Prefer structured/bulk APIs over HTML scraping: e.g. data.sec.gov XBRL JSON / bulk .zip, and dados.cvm.gov.br CSV zips or cvm-mcp.
4. Respect rate limits and cache locally: SEC EDGAR (max 10 req/s + mandatory User-Agent email), BCB SGS (10-year window limit on daily series), Yahoo Finance throttling.

---

## 0. Agent Quick-Routing Decision Matrix

| What You Need | Best Public Source | Region | Auth | R | Python | MCP |
| --- | --- | --- | --- | --- | --- | --- |
| Global/US/BR stock prices & dividends | Yahoo Finance | `GLOBAL` | `no-auth` | yfR (msperlin), quantmod | yfinance | mcp-server-yfinance |
| Daily historical OHLCV (no Yahoo throttling) | Stooq | `GLOBAL` | `no-auth` | read.csv() | pandas_datareader (stooq) | — |
| B3 official historical quotes & futures | B3 (COTAHIST / Derivatives) | `BR` | `no-auth` | rb3 | b3fileparser, pyield | — |
| US index composition & weights (S&P 500, Russell 2000) | SEC EDGAR (Form N-PORT via IVV / VOO / IWM) | `US` | `user-agent` | httr2, xml2 | edgartools, pandas | sec-edgar-mcp |
| US corporate filings & XBRL financials | SEC EDGAR API (data.sec.gov) | `US` | `user-agent` | edgarWebR, httr2 | edgartools, requests | sec-edgar-mcp |
| Brazil corporate financials (DFP / ITR) | CVM Open Data | `BR` | `no-auth` | GetDFPData2 (msperlin) | pandas / duckdb | cvm-mcp (msperlin) |
| Brazil corporate governance & reference (FRE) | CVM Open Data | `BR` | `no-auth` | GetFREData (msperlin) | pandas / duckdb | cvm-mcp (msperlin) |
| Brazil company registry (CNPJ / partners) | Receita Federal (RFB) | `BR` | `no-auth` | — | rfbpy (msperlin) | — |
| Brazil sovereign bonds & yield curve | Tesouro Direto & ANBIMA | `BR` | `no-auth` | GetTDData (msperlin), rb3 | pyield | tesourodireto-mcp (msperlin) |
| US Treasury yields, debt & SOFR | US Treasury / NY Fed / FRED | `US` | `no-auth` | fredr, httr2 | requests, fredapi | — |
| Brazil central bank time series (Selic, IPCA, FX) | BCB SGS & Olinda | `BR` | `no-auth` | GetBCBData (msperlin), rbcb | python-bcb | bcb-mcp (msperlin) |
| US & global macro series (CPI, GDP, rates) | FRED | `US, GLOBAL` | `no-auth (CSV) / free-key (API)` | fredr, quantmod | fredapi, pandas.read_csv() | FRED MCP / EODHD MCP |
| Brazil macro & socio-economic tables | IPEA & IBGE SIDRA | `BR` | `no-auth` | ipeadatar, sidrar | ipeadatapy, sidrapy | — |
| Global macro (GDP, inflation, demographics) | World Bank / IMF / OECD / BIS | `GLOBAL` | `no-auth` | WDI, imfr, rsdmx | wbgapi, sdmx1 | — |
| Brazil investment funds & FIIs | CVM Open Data (FI / FII) | `BR` | `no-auth` | GetCVMData (msperlin) | pandas / duckdb | cvm-mcp (msperlin) |
| US institutional holdings (13F) & funds (N-PORT) | SEC EDGAR | `US` | `user-agent` | httr2 | edgartools | sec-edgar-mcp |
| Asset pricing factors (US & Global) | Ken French / AQR / Open Asset Pricing | `GLOBAL` | `no-auth` | frenchdata | pandas_datareader (famafrench) | — |
| Asset pricing factors (Brazil) | NEFIN-USP | `BR` | `no-auth` | read.csv() | pandas.read_csv() | — |
| VIX, SKEW & US futures positioning | CBOE & CFTC COT | `US` | `no-auth` | read.csv() | cot_reports, pandas | — |
| Crypto OHLCV & DeFi TVL/yields | Binance Vision & DeFiLlama | `GLOBAL` | `no-auth` | httr2 | ccxt, requests | — |
| Identifier mapping (ISIN/FIGI/LEI/CIK) | OpenFIGI, GLEIF, SEC company_tickers.json | `GLOBAL` | `no-auth / user-agent` | httr2 | requests | — |
| All-in-one multi-asset API + MCP | EODHD / Alpha Vantage / Massive | `GLOBAL` | `freemium` | alphavantager | eodhd, polygon-api-client | EODHD / Alpha Vantage / Massive MCP |

---

## 1. Equities, Prices & Market Data

Global, US, and Brazilian equity prices, dividends, splits, indices, and exchange market data.

### Yahoo Finance `[GLOBAL]` `[US]` `[BR]` · `no-auth` · `msperlin`

Global equities, ETFs, indices, FX, crypto, dividends, splits, basic fundamentals, and US options chains.
- **Coverage:** B3 tickers use the .SA suffix (e.g. PETR4.SA, VALE3.SA, ^BVSP).
- **Portal / Repo:** https://github.com/ropensci/yfR
- **R:** yfR (msperlin — ropensci/yfR: caching, parallel downloads, returns) · quantmod · tidyquant
- **Python:** yfinance
- **MCP:** uvx mcp-server-yfinance@latest
- **Gotchas:**
  - Unofficial API subject to rate-limiting and occasional cookie/crumb changes.
  - Always use yfR or up-to-date yfinance (never pandas-datareader for Yahoo).
  - Adjusted close incorporates splits and dividends.

### Stooq `[GLOBAL]` `[US]` · `no-auth`

Daily/weekly/monthly OHLCV for US (.US), European, and global indices/equities/FX without Yahoo throttling.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Direct CSV download | `https://stooq.com/q/d/l/?s=aapl.us&i=d` | Returns clean CSV directly; replace aapl.us with target symbol |

- **R:** read.csv('https://stooq.com/q/d/l/?s=aapl.us&i=d')
- **Python:** pandas_datareader.data.DataReader('AAPL.US', 'stooq') · pandas.read_csv()
- **Gotchas:**
  - Daily request quota per IP; returns newest-first ordering in pandas-datareader.

### B3 Official Market Data (COTAHIST & Market Files) `[BR]` · `no-auth`

Official Brazilian exchange (B3) daily historical quotes (COTAHIST back to 1986), index compositions, futures, options, and yield curves.
- **Portal / Repo:** https://www.b3.com.br
- **R:** rb3 (https://github.com/wilsonfreitas/rb3)
- **Python:** b3fileparser · pyield
- **Gotchas:**
  - COTAHIST prices are unadjusted for splits/dividends (unlike Yahoo Finance adj_close).
  - For total-return series of B3 stocks, combine with corporate actions or use yfR/yfinance.

### SEC EDGAR Index Composition (via Index ETF Form N-PORT) `[US]` · `user-agent`

Reconstruct point-in-time US equity index constituents and weights (S&P 500, Russell 1000/2000, US Total Market, Nasdaq-100) from official SEC EDGAR Form NPORT-P filings of flagship index-tracking ETFs (e.g., IVV, VOO, VTI, IWM).
- **Coverage:** Quarterly/monthly machine-readable holdings (ticker, CUSIP, ISIN, LEI, shares, USD value, % weight) back to 2019 via Form N-PORT XML and bulk TSV archives.
- **Auth / Rate Limit:** No API key required; mandatory User-Agent header ('Name email@domain.com'), max 10 req/s.
- **Portal / Repo:** https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets

| Endpoint | URL | Notes |
| --- | --- | --- |
| Form N-PORT Bulk Data Sets (TSV zips) | `https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets` | Quarterly ZIP archives containing all registered fund/ETF holdings (INFOTABLE / FUND_REPORTED_HOLDING) |
| EDGAR Submissions API (Index ETF filings) | `https://data.sec.gov/submissions/CIK{cik10}.json` | List NPORT-P accession numbers for an index fund trust (e.g., iShares Trust 0001100663, Vanguard Index Funds 0000036405) |
| NPORT-P XML Filing (Direct holdings) | `https://www.sec.gov/Archives/edgar/data/{cik_int}/{accession_nodash}/primary_doc.xml` | Structured XML with invstOrSec entries (name, lei, cusip, isin, balance, valUSD, pctVal) |

- **Key Series IDs:** `CIK 0001100663 (iShares Trust: IVV = S&P 500, IWB = Russell 1000, IWM = Russell 2000)` · `CIK 0000036405 (Vanguard Index Funds: VOO = S&P 500, VTI = CRSP US Total Market)` · `CIK 0001067839 (Invesco QQQ Trust — UIT, files N-CSR/N-CSRS)`
- **R:** httr2 + xml2 (parse NPORT-P XML or bulk TSV zips)
- **Python:** edgartools (Company('0001100663').get_filings(form='NPORT-P')) · requests + pandas / duckdb
- **MCP:** sec-edgar-mcp
- **Gotchas:**
  - Use open-end index ETFs (IVV, VOO, IWM, VTI) for Form NPORT-P: Unit Investment Trusts like SPY (CIK 0000884394) and QQQ (CIK 0001067839) are exempt from N-PORT and report holdings in N-CSR/N-CSRS instead.
  - Umbrella trusts (iShares Trust, Vanguard Index Funds) contain many ETFs under one CIK — filter by Series ID (seriesId) or seriesName inside the NPORT-P XML/TSV to isolate a single index.
  - N-PORT filings are released with a ~60-day lag after quarter-end, making them ideal for survivorship-bias-free historical index membership rather than real-time rebalancing.

### Brapi `[BR]` · `freemium`

Brazilian B3 REST API for equities, FIIs, BDRs, ETFs, dividends, basic fundamentals, and inflation/Selic.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Quote endpoint | `https://brapi.dev/api/quote/{ticker}?token={KEY}` | — |

- **R:** httr2
- **Python:** requests
- **Gotchas:**
  - Free tier has rate limits and restricted tickers without a token (PETR4, MGLU3, VALE3, ITUB4 work on demo).

### Alpha Vantage `[GLOBAL]` `[US]` · `freemium`

Equities, ETFs, intraday, FX, crypto, commodities, fundamentals, earnings, news sentiment, and 50+ server-side technical indicators.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Query API | `https://www.alphavantage.co/query?function=TIME_SERIES_DAILY_ADJUSTED&symbol=IBM&apikey={KEY}` | — |
| Official Hosted MCP | `https://mcp.alphavantage.co/mcp` | — |

- **R:** alphavantager
- **Python:** alpha_vantage
- **MCP:** https://mcp.alphavantage.co/mcp
- **Gotchas:**
  - Free tier is strictly capped (~25 requests/day) and some adjusted/intraday endpoints are premium-only.

### EODHD `[GLOBAL]` `[US]` `[BR]` · `freemium`

60+ global exchanges (including B3 .SA), EOD/intraday/tick prices, fundamentals, dividends, splits, US options, ESG, macro, US Treasury rates, and insider/congressional trades.

| Endpoint | URL | Notes |
| --- | --- | --- |
| EOD REST API | `https://eodhd.com/api/eod/{TICKER}.{EXCHANGE}?api_token={KEY}&fmt=json` | — |

- **R:** httr2
- **Python:** eodhd
- **MCP:** Official EODHD MCP (72+ tools, OAuth 2.1 / API key)
- **Gotchas:**
  - Free tier limited to demo tickers (AAPL.US, TSLA.US, VTI.US, EURUSD.FOREX) and small daily allowance.

### Massive (formerly Polygon.io) `[US]` · `freemium`

US stocks, options, indices, forex, and crypto aggregates, snapshots, and tick/trade data.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Aggregates REST API | `https://api.polygon.io/v2/aggs/ticker/{ticker}/range/1/day/{from}/{to}?apiKey={KEY}` | — |

- **R:** httr2
- **Python:** polygon-api-client
- **MCP:** mcp.massive.com (Official)
- **Gotchas:**
  - Free tier provides 5 req/min and 2 years of delayed EOD history.

---

## 2. Corporate Filings, Fundamentals & Governance

US SEC EDGAR XBRL/submissions/bulk/EFTS APIs, Brazil CVM open data (DFP, ITR, FRE, FCA), Receita Federal CNPJ registry, and SimFin.

### SEC EDGAR API (data.sec.gov & efts.sec.gov) `[US]` · `user-agent`

Gold-standard free public source for US corporate filings (10-K, 10-Q, 8-K, 13F, Form 4) and structured XBRL financial statements.
- **Coverage:** All SEC-registered US and foreign-private issuers; full-text search since 2001; master index back to 1993.
- **Auth / Rate Limit:** No API key. Mandatory custom User-Agent header with app name + email (e.g. 'MyResearchApp researcher@university.edu'). Max 10 req/s.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Ticker -> CIK mapping | `https://www.sec.gov/files/company_tickers.json` | Active tickers, titles, and raw integer CIKs |
| Ticker + Exchange -> CIK | `https://www.sec.gov/files/company_tickers_exchange.json` | Adds primary exchange (NYSE, Nasdaq, OTC) |
| Mutual Fund / ETF Tickers | `https://www.sec.gov/files/company_tickers_mf.json` | Fund CIK, series ID, class ID, ticker |
| Entity Metadata & Filings | `https://data.sec.gov/submissions/CIK{cik10}.json` | 10-digit zero-padded CIK; SIC, EIN, fiscal year-end, last ~1,000 filings |
| All XBRL Facts (1 Company) | `https://data.sec.gov/api/xbrl/companyfacts/CIK{cik10}.json` | Every us-gaap, ifrs-full, and dei fact ever filed in XBRL |
| Single XBRL Concept | `https://data.sec.gov/api/xbrl/companyconcept/CIK{cik10}/{taxonomy}/{tag}.json` | e.g. .../CIK0000320193/us-gaap/Revenues.json |
| Cross-Sectional XBRL Frame | `https://data.sec.gov/api/xbrl/frames/{taxonomy}/{tag}/{unit}/{period}.json` | All companies for one period: CY2024, CY2024Q1, or instant CY2024Q4I |
| Bulk Nightly XBRL Facts | `https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip` | All companies' companyfacts JSONs (~1.5+ GB), updated ~3 AM ET |
| Bulk Nightly Submissions | `https://www.sec.gov/Archives/edgar/daily-index/bulkdata/submissions.zip` | All filers' submissions JSONs, updated ~3 AM ET |
| Full-Text Filing Search (EFTS) | `https://efts.sec.gov/LATEST/search-index?q={query}&forms=10-K&dateRange=custom&startdt=2024-01-01&enddt=2024-12-31` | Searches full text of electronic filings since 2001 |
| Raw Filing Document | `https://www.sec.gov/Archives/edgar/data/{cik_unpadded}/{accession_nodashes}/{primaryDocument}` | Uses unpadded integer CIK |
| Quarterly Master Index | `https://www.sec.gov/Archives/edgar/full-index/{YYYY}/QTR{1-4}/master.idx` | Pipe-delimited index of every filing in a quarter (back to 1993) |

- **R:** edgarWebR · httr2 + jsonlite (recommended)
- **Python:** edgartools (best high-level XBRL/filings library) · sec-edgar-downloader · requests
- **MCP:** sec-edgar-mcp (set SEC_EDGAR_USER_AGENT)
- **Gotchas:**
  - Requests without a descriptive User-Agent containing an email receive HTTP 403 Forbidden.
  - data.sec.gov requires 10-digit zero-padded CIK (CIK0000320193); Archives/edgar/data uses unpadded integer CIK (320193).
  - us-gaap tags vary across companies and years (e.g. Revenues vs RevenueFromContractWithCustomerExcludingAssessedTax).
  - companyfacts includes restated comparative periods; deduplicate by (end, form, fy, fp) keeping latest filed date (or earliest for point-in-time backtests).
  - Balance sheet items in frames require the I (instant) suffix (e.g. CY2024Q4I).

### CVM Open Data (dados.cvm.gov.br) `[BR]` · `no-auth` · `msperlin`

Brazilian securities regulator open-data repository: DFP (annual), ITR (quarterly), FRE (36 governance tables), FCA (registry), and VLMO (insider trading).
- **Portal / Repo:** https://dados.cvm.gov.br/dados/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Open Data Root | `https://dados.cvm.gov.br/dados/` | — |
| Public Companies Portal | `https://dados.cvm.gov.br/dados/CIA_ABERTA/` | Subdirs: CAD/DADOS/cad_cia_aberta.csv, DOC/DFP, DOC/ITR, DOC/FRE, DOC/FCA, DOC/VLMO |
| Pre-compiled Datasets (msperlin) | `https://www.msperlin.com/data` | Ready-to-use compiled DFP, FRE, and Tesouro Direto archives |

- **R:** GetDFPData2 (msperlin — https://github.com/msperlin/GetDFPData2) · GetFREData (msperlin — https://github.com/msperlin/GetFREData) · GetCVMData (msperlin — https://github.com/msperlin/GetCVMData)
- **Python:** pandas.read_csv(..., sep=';', encoding='latin1') · duckdb · brfinance
- **MCP:** cvm-mcp (msperlin — https://github.com/msperlin/cvm-mcp · uvx cvm-mcp · 15 datasets, 111 tables, 34 tools, DuckDB SQL)
- **Gotchas:**
  - Files use ISO-8859-1 / Latin-1 encoding and semicolon (;) delimiters.
  - DFP/ITR tables include prior-year comparative rows: always filter ORDEM_EXERC == 'ÚLTIMO' to avoid double-counting.
  - Check ESCALA_MOEDA (MIL vs UNIDADE) before comparing VL_CONTA across companies.
  - Prefer _con_ (consolidated) over _ind_ (individual/parent) statements when available.

### Receita Federal do Brasil (RFB) — Open CNPJ Registry `[BR]` · `no-auth` · `msperlin`

Complete Brazilian corporate registry (Empresas, Estabelecimentos, Sócios/QSA, Simples Nacional, CNAE, Municípios) — 60M+ entities, updated monthly.
- **Portal / Repo:** https://github.com/msperlin/rfbpy
- **Python:** rfbpy (msperlin — pip install rfbpy · downloads, extracts, and loads into SQLite/Parquet via DuckDB)
- **Gotchas:**
  - Raw RFB archives are ~6-8 GB compressed (~30+ GB uncompressed) on a flaky Nextcloud load balancer; rfbpy handles retries and .part resumption.

### SimFin `[US]` `[GLOBAL]` · `free-key`

Standardized income statements, balance sheets, cash flows, and daily share prices for US and selected international equities.
- **Portal / Repo:** https://github.com/matthiasgomolka/simfinapi
- **R:** simfinapi (https://github.com/matthiasgomolka/simfinapi)
- **Python:** simfin
- **Gotchas:**
  - Free tier has a 1-year lag on the most recent filings and daily download caps. Do not use archived simfinR.

---

## 3. Fixed Income, Yields & Sovereign Debt

Brazilian Tesouro Direto and ANBIMA yield curves, US Treasury Fiscal Data, NY Fed reference rates (SOFR/EFFR), BIS, and ECB.

### Tesouro Direto & ANBIMA Yield Curve `[BR]` · `no-auth` · `msperlin`

Historical daily buy/sell prices and yields for all Brazilian federal retail bonds (Selic/LFT, Prefixado/LTN & NTN-F, IPCA+/NTN-B, RendA+, Educa+) plus ANBIMA ETTJ yield curves.
- **Portal / Repo:** https://github.com/msperlin/GetTDData
- **R:** GetTDData (msperlin — https://github.com/msperlin/GetTDData · td_get2()) · rb3 (B3 DI1 futures & yield curves) · fixedincome
- **Python:** pyield
- **MCP:** tesourodireto-mcp (msperlin — https://github.com/msperlin/tesourodireto-mcp · uvx tesourodireto-mcp)
- **Gotchas:**
  - Brazilian fixed-income conventions use 252 business days/year (ANBIMA holiday calendar) and compound annual rates ((1 + r)^(du/252)).

### US Treasury Fiscal Data API & Yield Curves `[US]` · `no-auth`

Federal debt, average interest rates on Treasury securities, Treasury auctions, daily statements, and par/real yield curves.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Average Interest Rates API | `https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/avg_interest_rates` | Supports filter=record_date:gte:2020-01-01 and page[size]=10000 |
| 10Y Treasury Yield (FRED zero-auth CSV) | `https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10` | Also DGS1MO, DGS3MO, DGS2, DGS5, DGS30, DFII10 (TIPS), T10YIE (breakeven) |

- **R:** httr2 · fredr
- **Python:** requests · pandas.read_csv()
- **Gotchas:**
  - Fiscal Data API paginates by default (set page[size]=10000 to reduce requests).

### NY Fed Markets Data API `[US]` · `no-auth`

Official US reference rates (SOFR, EFFR, OBFR, BGCR, TGCR), Repo/Reverse Repo operations, SOMA holdings, and Agency MBS operations.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Latest 30 SOFR observations | `https://markets.newyorkfed.org/api/rates/secured/sofr/last/30.json` | — |

- **R:** httr2
- **Python:** requests
- **Gotchas:**
  - Clean JSON/CSV responses, no auth needed; dates in YYYY-MM-DD.

### BIS & ECB Statistical APIs `[GLOBAL]` `[EU]` · `no-auth`

BIS global central bank policy rates, credit-to-GDP gaps, debt securities, and effective FX; ECB Euro area AAA yield curves, €STR, and HICP.

| Endpoint | URL | Notes |
| --- | --- | --- |
| BIS SDMX v2 API | `https://stats.bis.org/api/v2/data/dataflow/BIS/{flow}/...` | — |
| ECB Data API | `https://data-api.ecb.europa.eu/service/data/{flow}/{key}?format=csvdata` | — |

- **R:** rsdmx · ecb
- **Python:** sdmx1

---

## 4. Macroeconomics, Inflation & Central Banks

BCB SGS/Olinda, FRED, IPEA, IBGE SIDRA, World Bank, IMF, OECD, and US BLS macroeconomic time series.

### BCB SGS & Olinda (Banco Central do Brasil) `[BR]` · `no-auth` · `msperlin`

18,000+ Brazilian monetary, inflation, credit, fiscal, FX (PTAX), and market-expectations (Focus survey) time series.
- **Portal / Repo:** https://github.com/msperlin/GetBCBData

| Endpoint | URL | Notes |
| --- | --- | --- |
| SGS Time Series JSON | `https://api.bcb.gov.br/dados/serie/bcdata.sgs.{id}/dados?formato=json&dataInicial=01/01/2020&dataFinal=31/12/2025` | — |
| Olinda PTAX FX | `https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/Moedas?$format=json` | — |
| Olinda Focus Expectations | `https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?$top=5&$format=json` | — |

- **Key Series IDs:** `11: Selic daily (%)` · `432: Selic target (% p.a.)` · `12: CDI daily (%)` · `4391: CDI monthly (%)` · `433: IPCA monthly (%)` · `189: IGP-M monthly (%)` · `1: USD/BRL PTAX sell` · `24363: IBC-Br (economic activity)` · `24369: Unemployment rate (PNAD)` · `4513: Net public debt (% GDP)`
- **R:** GetBCBData (msperlin — https://github.com/msperlin/GetBCBData · auto-chunks 10-year limit, caches) · rbcb
- **Python:** python-bcb (from bcb import sgs, Expectativas, currency)
- **MCP:** bcb-mcp (msperlin — https://github.com/msperlin/bcb-mcp · uvx bcb-mcp --stdio · ~150 curated EN/PT series, parquet cache, DuckDB SQL)
- **Gotchas:**
  - Raw BCB SGS API rejects queries spanning >10 years for daily series and requires dd/mm/yyyy dates. Use GetBCBData, bcb-mcp, or chunk requests into <=10-year windows.

### FRED (Federal Reserve Bank of St. Louis) `[US]` `[GLOBAL]` · `no-auth`

800,000+ US and international macroeconomic, banking, rates, credit-spread, and market series.
- **Auth / Rate Limit:** Zero-auth direct CSV download via fredgraph.csv; free API key needed only for official JSON search/metadata/ALFRED API.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Zero-Auth Direct CSV | `https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL` | Replace CPIAUCSL with any FRED series ID — no API key required |
| Official JSON API (free-key) | `https://api.stlouisfed.org/fred/series/observations?series_id={ID}&api_key={KEY}&file_type=json` | — |

- **Key Series IDs:** `GDP / GDPC1: Nominal & Real US GDP` · `CPIAUCSL / PCEPI: US CPI & PCE inflation` · `UNRATE / PAYEMS: Unemployment & Nonfarm Payrolls` · `FEDFUNDS / EFFR / SOFR: Policy & overnight rates` · `DGS2 / DGS10 / T10Y2Y: Treasury yields & 10Y-2Y spread` · `BAMLH0A0HYM2 / BAMLC0A0CM: US High-Yield & IG credit spreads (OAS)` · `VIXCLS / DTWEXBGS: VIX & Broad US Dollar Index`
- **R:** fredr · quantmod::getSymbols('CPIAUCSL', src = 'FRED') · tidyquant
- **Python:** fredapi · pandas_datareader.data.DataReader('CPIAUCSL', 'fred') · pandas.read_csv('https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL')
- **MCP:** Community FRED MCP · EODHD / Alpha Vantage MCP

### IPEA Data & IBGE SIDRA `[BR]` · `no-auth`

IPEA macro/regional/EMBI+ series and IBGE official Brazilian census, GDP (Contas Nacionais), IPCA (t/1737), PNAD Contínua, and industrial output.

| Endpoint | URL | Notes |
| --- | --- | --- |
| IPEA OData v4 | `https://www.ipeadata.gov.br/api/odata4/ValoresSerie(SERCODIGO='PRECOS12_IPCA12')` | — |
| IBGE SIDRA API | `https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/last%2012` | — |

- **R:** ipeadatar · sidrar
- **Python:** ipeadatapy · sidrapy

### World Bank, IMF & OECD `[GLOBAL]` · `no-auth`

Cross-country GDP, inflation, trade, governance, poverty (World Bank WDI), balance of payments (IMF), and leading indicators (OECD).

| Endpoint | URL | Notes |
| --- | --- | --- |
| World Bank REST v2 | `https://api.worldbank.org/v2/country/BRA;USA/indicator/NY.GDP.MKTP.CD?format=json&per_page=1000` | — |
| IMF SDMX JSON | `http://dataservices.imf.org/REST/SDMX_JSON.svc/` | — |
| OECD SDMX REST | `https://sdmx.oecd.org/public/rest/data/` | — |

- **R:** WDI · wbstats · imfr · OECD · rsdmx
- **Python:** wbgapi · sdmx1

### US Bureau of Labor Statistics (BLS) `[US]` · `free-key`

Official US CPI, PPI, employment, wages, and productivity series.
- **Auth / Rate Limit:** v1 works no-auth with low limits; v2 free key raises daily cap and allows 20-year windows.

| Endpoint | URL | Notes |
| --- | --- | --- |
| BLS Public API v2 (POST) | `https://api.bls.gov/publicAPI/v2/timeseries/data/` | — |

- **R:** blsR
- **Python:** requests (POST JSON)

---

## 5. Funds, ETFs & FIIs (Real Estate Investment Trusts)

Brazilian investment funds (FI), real estate funds (FIIs), credit funds (FIDC), and US SEC 13F / N-PORT institutional holdings.

### CVM Investment Funds & FIIs `[BR]` · `no-auth` · `msperlin`

Daily NAV (VL_QUOTA), AUM, flows, and shareholder counts for Brazilian investment funds, monthly CDA portfolios, plus FII monthly/quarterly reports (book value VP, vacancy, receivables).

| Endpoint | URL | Notes |
| --- | --- | --- |
| CVM Funds Root (FI) | `https://dados.cvm.gov.br/dados/FI/` | DOC/INF_DIARIO (daily NAVs), DOC/CDA (portfolios) |
| CVM FIIs Root | `https://dados.cvm.gov.br/dados/FII/` | DOC/INF_MENSAL & DOC/INF_TRIMESTRAL |

- **R:** GetCVMData (msperlin — https://github.com/msperlin/GetCVMData)
- **Python:** pandas · duckdb
- **MCP:** cvm-mcp (msperlin — https://github.com/msperlin/cvm-mcp · covers FI daily info, CDA, FII, FIDC via DuckDB SQL)
- **Gotchas:**
  - Daily fund files are partitioned by YYYYMM (inf_diario_fi_YYYYMM.zip); join via CNPJ_FUNDO (or CNPJ_FUNDO_CLASSE under CVM 175).
  - For FII market prices & dividends, pair CVM book value (VP) with Yahoo Finance (e.g. HGLG11.SA, MXRF11.SA) via yfR/yfinance to compute P/VP and Dividend Yield.

### SEC 13F (Institutional Holdings) & N-PORT (Mutual Funds / ETFs) `[US]` · `user-agent`

Quarterly equity holdings of institutional managers with >$100M AUM (Form 13F) and monthly portfolio holdings of US registered funds/ETFs (Form N-PORT).

| Endpoint | URL | Notes |
| --- | --- | --- |
| SEC Markets Data Sets | `https://www.sec.gov/data-research/sec-markets-data/` | Quarterly bulk TSV zips for Form 13F and Form N-PORT |

- **R:** httr2
- **Python:** edgartools (Company('BRK-A').get_filings(form='13F-HR'))
- **MCP:** sec-edgar-mcp
- **Gotchas:**
  - 13F filings have up to a 45-day reporting lag and only cover long US exchange-traded equities/options (no shorts or non-US stocks).

---

## 6. Derivatives, Options & Commodities

CBOE volatility indices, CFTC Commitments of Traders, B3 futures, US options chains, World Bank Pink Sheet, and EIA energy data.

### CBOE Volatility & Indices (VIX, SKEW, VVIX) `[US]` · `no-auth`

Direct historical CSV downloads for VIX, VVIX, SKEW, and put/call ratios.

| Endpoint | URL | Notes |
| --- | --- | --- |
| VIX History CSV | `https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv` | — |

- **R:** read.csv()
- **Python:** pandas.read_csv()
- **MCP:** EODHD MCP
- **Gotchas:**
  - FRED (VIXCLS) is an easy zero-auth mirror for daily VIX close.

### CFTC Commitments of Traders (COT) `[US]` `[GLOBAL]` · `no-auth`

Weekly futures & options positioning (Commercial, Non-Commercial / Managed Money) across financial and commodity contracts.

| Endpoint | URL | Notes |
| --- | --- | --- |
| CFTC Socrata API | `https://publicreporting.cftc.gov/resource/` | — |

- **R:** httr2
- **Python:** cot_reports · requests
- **Gotchas:**
  - Released Fridays at 3:30 PM ET reflecting Tuesday's open interest.

### B3 Futures & Derivatives `[BR]` · `no-auth`

Daily settlement prices for DI1 (interest rates), DOL/WDO (USD/BRL), IND/WIN (Ibovespa), and agricultural commodities (BGI, CCM, ICF).
- **R:** rb3::futures_get() (https://github.com/wilsonfreitas/rb3)
- **Python:** pyield

### Commodities: World Bank Pink Sheet & US EIA `[GLOBAL]` `[US]` · `no-auth`

Monthly global commodity prices (energy, metals, agriculture) from World Bank plus granular US energy data from EIA.
- **Auth / Rate Limit:** World Bank Pink Sheet is no-auth; EIA API v2 requires a free API key.

| Endpoint | URL | Notes |
| --- | --- | --- |
| World Bank Commodity Markets | `https://www.worldbank.org/en/research/commodity-markets` | — |
| EIA Open Data API v2 (free-key) | `https://api.eia.gov/v2/` | — |

- **R:** readxl · eia
- **Python:** pandas.read_excel() · requests
- **Gotchas:**
  - For quick oil/natgas series without an EIA key, use FRED (DCOILWTICO, DCOILBRENTEU, DHHNGSP).

---

## 7. Academic & Empirical Finance Datasets

Asset pricing factor libraries, equity anomalies, long-run CAPE/valuation datasets, and Brazilian academic data.

### Kenneth R. French Data Library `[US]` `[GLOBAL]` · `no-auth`

Fama-French 3/5 factors, Momentum, and Industry Portfolios for US, Developed, and Emerging markets.
- **Portal / Repo:** https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
- **R:** frenchdata
- **Python:** pandas_datareader.data.DataReader('F-F_Research_Data_5_Factors_2x3', 'famafrench') · getfactormodels
- **Gotchas:**
  - Returns are in percentage points (1.25 means 1.25%, not 0.0125) and missing values are coded as -99.99 or -999. Divide by 100 and replace -99.99 with NA/NaN.

### NEFIN — USP (Brazilian Factor Library) `[BR]` · `no-auth`

Standard academic source for Brazilian asset pricing factors: Market (Rm-Rf), SMB, HML, WML, IML (illiquidity), and Risk-Free.
- **Portal / Repo:** https://nefin.com.br/data/risk_factors.html
- **R:** read.csv()
- **Python:** pandas.read_csv()

### AQR Data Sets `[GLOBAL]` · `no-auth`

Betting Against Beta (BAB), Quality Minus Junk (QMJ), Time-Series Momentum (TSMOM), and Value & Momentum Everywhere (VME).
- **Portal / Repo:** https://www.aqr.com/Insights/Datasets
- **R:** readxl
- **Python:** pandas.read_excel()

### Open Source Asset Pricing (Chen & Zimmermann) `[US]` · `no-auth`

Free, reproducible library of 200+ published cross-sectional US equity anomalies.
- **Portal / Repo:** https://www.openassetpricing.com/
- **R:** openassetpricing
- **Python:** openassetpricing

### Robert Shiller, Aswath Damodaran & Welch-Goyal `[GLOBAL]` `[US]` · `no-auth`

Shiller CAPE/S&P 500 back to 1871; Damodaran ERP, Country Risk Premiums, and sector betas; Welch & Goyal equity premium predictors.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Robert Shiller Data | `https://shillerdata.com/` | — |
| Aswath Damodaran Datasets | `https://pages.stern.nyu.edu/~adamodar/` | — |
| Welch & Goyal Predictors | `https://sites.google.com/view/agoyal145` | — |

- **R:** readxl
- **Python:** pandas.read_excel()

### CNPq Lattes & Pre-compiled Brazilian Datasets `[BR]` · `no-auth` · `msperlin`

CNPq Lattes researcher XML parser (GetLattesData) and ready-to-use compiled DFP/FRE/Tesouro Direto archives.
- **Portal / Repo:** https://www.msperlin.com/data
- **R:** GetLattesData (msperlin)

---

## 8. Crypto & Digital Assets

Spot/futures crypto OHLCV archives, DeFi TVL & yields, on-chain metrics, and unified exchange wrappers.

### Binance Public REST & Vision Bulk Archives `[GLOBAL]` · `no-auth`

Deep historical spot & futures klines and trades via bulk daily/monthly zip archives (data.binance.vision) and live REST API.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Bulk Historical Archives | `https://data.binance.vision/` | Avoids live API rate limits and geo-blocks on api.binance.com |
| Live Klines REST | `https://api.binance.com/api/v3/klines` | — |

- **R:** httr2
- **Python:** ccxt · requests

### DeFiLlama API `[GLOBAL]` · `no-auth`

Protocol TVL, chain TVL, stablecoin supply, DEX volumes, protocol fees/revenue, and DeFi yields.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Protocols / TVL API | `https://api.llama.fi/protocols` | — |
| Yields API | `https://yields.llama.fi/` | — |
| Coins Prices API | `https://coins.llama.fi/` | — |

- **R:** httr2
- **Python:** requests

### CoinMetrics Community & CoinGecko `[GLOBAL]` · `no-auth`

Daily on-chain metrics (active addresses, hash rate, MVRV, realized cap) from CoinMetrics and broad token prices/market cap from CoinGecko.
- **Auth / Rate Limit:** CoinMetrics Community is no-auth; CoinGecko Demo API requires a free API key.

| Endpoint | URL | Notes |
| --- | --- | --- |
| CoinMetrics Community v4 | `https://community-api.coinmetrics.io/v4/` | — |
| CoinGecko API v3 (free-key) | `https://api.coingecko.com/api/v3/` | — |

- **R:** httr2 · geckor
- **Python:** coinmetrics-api-client · pycoingecko

---

## 9. Reference Identifiers & Alternative Data

Entity identifier crosswalks (OpenFIGI, GLEIF LEI), SEC insider trades (Form 4), and GDELT global news/sentiment.

### OpenFIGI API `[GLOBAL]` · `no-auth`

Map ISIN, CUSIP, SEDOL, and tickers to OpenFIGI permanent instrument identifiers.
- **Auth / Rate Limit:** No-auth allows 10 jobs/request (25 req/min); free X-OPENFIGI-APIKEY raises to 100 jobs/request (250 req/min).

| Endpoint | URL | Notes |
| --- | --- | --- |
| Mapping Endpoint (POST) | `https://api.openfigi.com/v3/mapping` | — |

- **R:** httr2
- **Python:** requests

### GLEIF LEI API `[GLOBAL]` · `no-auth`

Global Legal Entity Identifier (LEI) records with parent/child corporate hierarchy, BIC, and ISIN links.

| Endpoint | URL | Notes |
| --- | --- | --- |
| LEI Records Search | `https://api.gleif.org/api/v1/lei-records?filter[fulltext]=Apple` | — |

- **R:** httr2
- **Python:** requests

### GDELT Project (Global News & Tone) `[GLOBAL]` · `no-auth`

Global news events, article search, and tone/sentiment metrics updated every 15 minutes.

| Endpoint | URL | Notes |
| --- | --- | --- |
| DOC 2.0 API | `https://api.gdeltproject.org/api/v2/doc/doc` | — |

- **R:** gdeltr2
- **Python:** gdeltdoc · Google BigQuery (gdelt-bq.gdeltv2)
- **Gotchas:**
  - DOC 2.0 API queries are limited to rolling 3-month windows; use BigQuery for multi-year historical news.

---

## Concepts: Financial Data Types & Research Guide

*A clear, practical guide for Master's and PhD students on what each type of financial data contains, what research questions it answers, and common pitfalls to avoid.*

Empirical finance and economics projects almost always combine more than one type of data — for example, pairing stock prices with accounting filings and macroeconomic controls. Use this guide to understand what each dataset category represents, how it maps to common thesis and paper methodologies, and what methodological traps referees check first.

### Types of Financial & Economic Data

#### 1. Market & Price Data (Equities) (`Intraday, Daily, Monthly`)

*How markets value publicly traded companies every day.* Historical trading records for listed stocks and market indices: open, high, low, close, trading volume (OHLCV), corporate actions (splits and dividends), and market capitalization.

- **Typical Variables:** Adjusted close (total-return price incorporating dividends & splits); Raw close, volume, turnover, bid-ask spread; Market capitalization and index membership (S&P 500, Ibovespa)
- **Research Uses:**
  - Event studies: measuring abnormal stock reactions to M&A, earnings surprises, or regulatory announcements
  - Volatility modeling & forecasting (GARCH, realized volatility, jump detection)
  - Return predictability, momentum/reversal strategies, and portfolio optimization
  - Market microstructure & liquidity studies (illiquidity ratios, trading volume dynamics)
- **Common Pitfalls:**
  - Always compute returns from adjusted/total-return prices, not raw close prices, or splits and dividends will create fake crashes.
  - Watch for survivorship bias: free portals like Yahoo Finance often drop delisted or bankrupt firms, inflating historical average returns.

#### 2. Corporate Filings, Fundamentals & Governance (`Quarterly, Annual, Event-driven`)

*What happens inside the firm — accounting, ownership, and leadership.* Audited financial statements (balance sheet, income statement, cash flows), management discussions, ownership tables, executive compensation, and board structure filed with regulators (SEC in the US; CVM and Receita Federal in Brazil).

- **Typical Variables:** Total assets, book equity, debt, revenue, net income, operating cash flow, CAPEX; Financial ratios: Book-to-Market, ROA/ROE, Leverage, Tobin's Q, Accruals; Governance & ownership: board independence, CEO pay, controlling shareholders, corporate text (10-K/FRE)
- **Research Uses:**
  - Corporate finance panels: capital structure, dividend policy, cash holdings, and investment sensitivity
  - Corporate governance & agency theory: how board structure or ownership concentration affects firm value
  - Accounting & earnings quality: earnings management, accruals anomalies, and audit quality
  - Financial NLP: extracting tone, uncertainty, or risk topics from 10-K MD&A sections and Brazilian FRE filings
- **Common Pitfalls:**
  - Avoid look-ahead bias: fiscal year-end numbers are only published 2–4 months later. Lag accounting variables (e.g., Fama-French June convention) or align by actual filing date.
  - Keep consolidated vs. parent-only statements consistent, and decide whether to use as-first-reported or restated figures.

#### 3. Fixed Income, Yields & Sovereign Debt (`Daily, Monthly`)

*The price of money over time, inflation expectations, and credit risk.* Government and corporate bond prices, yields to maturity, term structures of interest rates (yield curves), inflation-linked bonds (TIPS, NTN-B), and overnight benchmark rates (SOFR, EFFR, Selic, CDI).

- **Typical Variables:** Zero-coupon and par yield curves across maturities (e.g., 3M, 1Y, 2Y, 5Y, 10Y); Term spread (10Y minus 2Y) and breakeven inflation (nominal minus inflation-linked yield); Credit spreads, duration, convexity, and sovereign debt issuance
- **Research Uses:**
  - Term structure modeling (Nelson-Siegel-Svensson, affine yield curve models, expectations hypothesis)
  - Monetary policy transmission: how central bank rate changes move short vs. long yields
  - Inflation expectations and real interest rate dynamics using NTN-B / TIPS
  - Sovereign default risk, fiscal sustainability, and bond portfolio hedging
- **Common Pitfalls:**
  - Mind day-count conventions: Brazilian fixed income uses 252 business days/year, while US Treasuries use ACT/ACT or 30/360.
  - Distinguish clean prices (excluding accrued interest) from dirty prices (actual settlement value) when calculating bond returns.

#### 4. Macroeconomics, Inflation & Central Banks (`Daily, Monthly, Quarterly`)

*The economic environment shaping every asset class.* Aggregate economic indicators published by central banks and statistical agencies (BCB, FRED, IBGE, IPEA, World Bank, IMF, OECD): GDP, inflation (CPI/IPCA), policy rates, exchange rates, labor markets, and expectations surveys.

- **Typical Variables:** Output & activity: real GDP growth, industrial production, unemployment; Prices & rates: CPI/IPCA inflation, Selic/Fed Funds, FX rates (USD/BRL, DXY); Expectations: BCB Focus survey, fiscal balances, money supply, and global trade
- **Research Uses:**
  - Macro-finance: how inflation surprises, GDP shocks, or monetary policy affect stock and bond markets
  - Time-series econometrics: VAR, Structural VAR (SVAR), and Local Projections (Jordà)
  - Inflation and GDP forecasting, Taylor rules, and exchange-rate pass-through
  - Cross-country panel studies on financial development, crises, and economic growth
- **Common Pitfalls:**
  - Many macro series are non-stationary: test for unit roots and work with growth rates, log differences, or cointegration models.
  - Macro figures (especially GDP) get revised months later; for real-time forecasting papers, check whether you need vintage (as-released) data.

#### 5. Funds, ETFs, FIIs & Institutional Holdings (`Daily (NAV/flows), Monthly/Quarterly (holdings)`)

*How professional investors allocate capital and how households delegate it.* Data on mutual funds, hedge funds, ETFs, Brazilian Real Estate Funds (FIIs), credit funds (FIDCs), and institutional portfolio disclosures (SEC 13F / N-PORT, CVM FI/FII/CDA).

- **Typical Variables:** Daily Net Asset Value (NAV / quota), net inflows and outflows, assets under management (AUM); Portfolio holdings (stock/bond weights), management and performance fees; FII/REIT metrics: dividend yield, Price-to-Book (P/VP), vacancy rates, cap rates
- **Research Uses:**
  - Fund performance evaluation: testing whether active managers generate positive risk-adjusted alpha
  - Flow-performance relationship: how retail and institutional investors chase past returns
  - Institutional ownership effects: herding, fire sales, passive ETF indexing, and price pressure
  - Real estate finance: valuation, dividend stability, and interest-rate sensitivity of FIIs and REITs
- **Common Pitfalls:**
  - Survivorship and incubation bias are severe in fund studies — always include liquidated/closed funds in your sample.
  - Quarterly holdings (like SEC 13F) are snapshots: they miss intra-quarter round-trip trades and short positions.

#### 6. Derivatives, Volatility & Commodities (`Intraday, Daily, Weekly`)

*Forward-looking market expectations, risk pricing, and physical markets.* Options chains, implied volatility indices (VIX, SKEW), futures curves (equity index, FX, rates, agriculture, energy), trader positioning (CFTC COT), and commodity spot/futures prices.

- **Typical Variables:** Implied volatility, volatility skew/smile, VIX, and variance risk premium (IV minus RV); Futures prices across maturities (term structure: contango vs. backwardation); Speculator vs. hedger net positions (CFTC Commitments of Traders) and energy/commodity benchmarks
- **Research Uses:**
  - Option pricing, risk-neutral return distributions, and crash-risk / tail-risk pricing
  - Hedging effectiveness and cross-market spillovers (e.g., oil shocks to inflation and equities)
  - Commodity financialization, convenience yields, and futures roll-return strategies
  - Investor fear and sentiment proxies using VIX, SKEW, and options put-call ratios
- **Common Pitfalls:**
  - Futures contracts expire: to build a long time series, construct continuous series carefully (choosing roll dates and adjustment methods) to avoid artificial price jumps.
  - Deep out-of-the-money options can be illiquid with wide bid-ask spreads; filter by open interest and positive volume.

#### 7. Academic Factor & Anomaly Libraries (`Daily, Monthly`)

*Standardized risk benchmarks used to test asset pricing theories.* Pre-constructed, peer-reviewed long-short factor portfolios maintained by leading researchers (Kenneth French, AQR, Open Asset Pricing, and NEFIN-USP for Brazil), capturing systematic drivers of expected returns.

- **Typical Variables:** Market excess return (Mkt-RF), Size (SMB), Value (HML), Profitability (RMW), Investment (CMA); Momentum (WML / UMD), Low-Beta (BAB), Quality (QMJ), Illiquidity, and Risk-Free Rate (RF); Sorted test portfolios (e.g., 25 Size × Book-to-Market portfolios)
- **Research Uses:**
  - Estimating risk-adjusted performance (alphas) of trading strategies, mutual funds, or ESG portfolios
  - Cross-sectional asset pricing tests (Fama-MacBeth two-pass regressions, GRS tests)
  - Testing whether a newly discovered anomaly survives after controlling for standard factors
  - Cost-of-equity estimation in corporate finance and valuation studies
- **Common Pitfalls:**
  - Match the market and currency of your factors to your assets: use NEFIN-USP factors (in BRL) for Brazilian stocks, not US Ken French factors (in USD).
  - Check whether returns are reported in percentage points (e.g., 1.5 for 1.5%) or decimals (0.015) before subtracting the risk-free rate.

#### 8. Crypto & Digital Assets (`Tick, Minute, Hourly, Daily`)

*24/7 digital markets, decentralized finance (DeFi), and transparent ledgers.* Spot and perpetual futures market data from crypto exchanges, decentralized finance protocol metrics (Total Value Locked, lending/staking yields), and public blockchain (on-chain) activity.

- **Typical Variables:** 24/7 OHLCV, perpetual futures funding rates, and open interest; DeFi Total Value Locked (TVL), protocol fees, and liquidity pool yields; On-chain metrics: active addresses, transaction counts, stablecoin supply, exchange flows
- **Research Uses:**
  - Crypto asset pricing: testing size, momentum, network-effect, and carry factors in digital assets
  - Market efficiency, cross-exchange arbitrage, and stablecoin de-pegging dynamics
  - Decentralized Finance (DeFi) mechanics: automated market makers (AMMs), impermanent loss, and systemic risk
  - Spillovers and portfolio diversification between crypto and traditional equities/macro
- **Common Pitfalls:**
  - Crypto trades 24/7 with no closing bell — define a consistent UTC daily cutoff (e.g., 00:00 UTC) when merging with traditional markets.
  - Wash trading can inflate volume on unregulated venues, and token survivorship/delistings are far more extreme than in equities.

#### 9. Reference Identifiers & Alternative Data (`Static/Event-driven (IDs), Daily/Real-time (Alt Data)`)

*The glue that joins datasets cleanly — plus non-traditional signals.* Permanent security and entity identifiers (CIK, ISIN, FIGI, LEI, CNPJ, CD_CVM) that link databases together, alongside non-traditional signals such as corporate insider trades and global news sentiment (GDELT).

- **Typical Variables:** Entity crosswalks: Ticker ↔ CIK ↔ ISIN ↔ FIGI ↔ LEI; Brazil Ticker ↔ CNPJ ↔ CD_CVM; Corporate insider buys/sells (SEC Form 4, CVM insider filings); Global news volume, event categories, and tone/sentiment scores (GDELT)
- **Research Uses:**
  - Building clean multi-source panels (e.g., merging market prices with regulatory filings and governance tables)
  - Insider trading studies: testing whether executive purchases/sales predict future abnormal returns
  - Behavioral finance & media economics: measuring investor attention, geopolitical risk, and news sentiment
  - Ownership networks and corporate group mapping via LEI and Receita Federal partner tables
- **Common Pitfalls:**
  - Never merge datasets on ticker symbols or company names alone — tickers change, get reused after mergers, and differ across exchanges. Always use permanent IDs.
  - Alternative data is noisy and often has short histories; validate signals out-of-sample and control for standard market/macro factors.

### Common Empirical Research Designs

| Research Design | Core Question | Typical Methods | Data Needed | Example |
| --- | --- | --- | --- | --- |
| **Event Studies** | How does the market react to a specific announcement (M&A, earnings, policy shock, scandal)? | Market model / factor-model Abnormal Returns (AR & CAR), t-tests, cross-sectional CAR regressions | Equities (daily returns), Academic Factors (benchmark), Corporate Filings or News (event dates) | Measuring 3-day cumulative abnormal returns (CAR) around Brazilian M&A announcements or US 8-K filings. |
| **Cross-Sectional Asset Pricing** | Which firm characteristics or risk factors explain why some assets earn higher returns than others? | Portfolio sorts (quintiles/deciles), Fama-MacBeth regressions, GRS tests, machine learning return prediction | Equities (monthly returns), Corporate Filings (accounting ratios), Academic Factors (control factors) | Testing whether profitability or ESG characteristics earn a risk-adjusted alpha on B3 or NYSE stocks. |
| **Corporate Finance Panel Studies** | How do firm traits, governance, or policy reforms affect leverage, investment, profitability, or valuation? | Panel Fixed Effects (firm & year FE), Difference-in-Differences (DiD), Instrumental Variables (IV), RDD | Corporate Filings (DFP/ITR/FRE or SEC 10-K), Equities (market cap / Tobin's Q), Macro Series (controls) & Identifier Crosswalks | Using a Difference-in-Differences design to test how a governance reform or tax change affected firm leverage. |
| **Macro-Finance & Time Series** | How do monetary policy, inflation, or global uncertainty shocks transmit to asset prices and the real economy? | VAR / Structural VAR, Local Projections, GARCH / realized volatility, cointegration, out-of-sample forecasting | Macro & Central Bank Series (BCB/FRED), Fixed Income (yield curves), Equities & Derivatives (VIX, returns) | Estimating how unexpected Selic or Fed Funds rate hikes shift the sovereign yield curve and equity volatility. |
| **Fund Performance & Investor Behavior** | Do professional fund managers beat passive benchmarks, and how do investor flows affect asset prices? | Time-series factor regressions (Carhart 4-factor / FF5 alpha), flow-performance regressions, holdings-based measures | Funds, ETFs & FIIs (NAV, flows, holdings), Academic Factors (benchmarks), Equities / Fixed Income (underlying assets) | Evaluating whether Brazilian equity funds or FIIs deliver persistent alpha after fees and how inflows respond to past returns. |
| **Financial NLP & Alternative Data** | Does unstructured text (filings, central bank minutes, global news) contain information beyond numerical data? | Dictionary sentiment (Loughran-McDonald), topic models (LDA), LLM/transformer embeddings + panel/predictive regressions | Corporate Filings (10-K/FRE text), Alternative Data (GDELT news, insider trades), Equities / Macro (target outcomes) | Extracting textual risk sentiment from annual filings or central bank minutes to forecast firm volatility or bond spreads. |

### Data Hygiene Checklist for Graduate Research

- **Know your data structure (Time Series vs. Cross-Section vs. Panel):** Time series tracks one entity over time (e.g., monthly IPCA); cross-section compares many entities at one point in time; panel data tracks many entities over time (e.g., 400 firms × 15 years). Your structure determines your estimator, standard errors (e.g., clustered vs. Newey-West), and stationarity checks.
- **Guard against survivorship bias:** If your sample only includes companies or funds that exist today, historical performance is biased upward because failed entities are missing. Document your sample selection and use regulatory/exchange archives (CVM, SEC, B3) whenever possible.
- **Eliminate look-ahead bias:** Never use information in period t that was not publicly available in period t. Accounting statements for December are typically filed in March–April, and macro series like GDP are revised later.
- **Merge on permanent IDs, not tickers or names:** Tickers change and get recycled, and company names vary in spelling. Use permanent keys — CIK (US), CD_CVM / CNPJ (Brazil), ISIN, FIGI, or LEI — via the Identifier Crosswalk section.
- **Make every data pull reproducible:** Fetch data via scripts (R, Python, or APIs) rather than manual spreadsheet downloads, cache raw files locally, record the exact retrieval date, and document any winsorization or outlier filters.

---

## Entity Identifier Crosswalk Guide

| From <-> To | Free Public Method / Endpoint |
| --- | --- |
| **US Ticker <-> CIK** | https://www.sec.gov/files/company_tickers.json (or company_tickers_exchange.json) |
| **ISIN / CUSIP / SEDOL / Ticker <-> FIGI** | POST https://api.openfigi.com/v3/mapping with JSON body [{"idType":"ID_ISIN","idValue":"US0378331005"}] |
| **Company Name / BIC / ISIN <-> LEI (+ Corporate Tree)** | https://api.gleif.org/api/v1/lei-records?filter[fulltext]=Apple |
| **Brazil Ticker (B3) <-> CNPJ <-> CVM Code (CD_CVM)** | CVM FCA (fca_cia_aberta_valor_mobiliario_{YYYY}.csv) + cad_cia_aberta.csv (or cvm-mcp / GetDFPData2) |
| **Brazil CNPJ <-> Partners / CNAE / Address** | Receita Federal Open Data via rfbpy (msperlin) |

---

## 10. Financial MCP Servers Directory

| MCP Server | Region | Auth | Install / Connection | Data Covered |
| --- | --- | --- | --- | --- |
| [**cvm-mcp** *(msperlin)*](https://github.com/msperlin/cvm-mcp) | `[BR]` | `no-auth` | `uvx cvm-mcp` | Whole CVM open-data repo: DFP, ITR, FRE (36 tables), FI/FII/FIDC, insider trading, governance + DuckDB SQL (15 datasets, 111 tables, 34 tools). |
| [**bcb-mcp** *(msperlin)*](https://github.com/msperlin/bcb-mcp) | `[BR]` | `no-auth` | `uvx bcb-mcp --stdio` | BCB SGS time series: ~150 curated EN/PT macro series, parquet cache, auto-chunking + DuckDB SQL. |
| [**tesourodireto-mcp** *(msperlin)*](https://github.com/msperlin/tesourodireto-mcp) | `[BR]` | `no-auth` | `uvx tesourodireto-mcp` | Tesouro Direto historical prices/yields, current rates, bond stats, and ANBIMA ETTJ yield curves. |
| **sec-edgar-mcp** | `[US]` | `user-agent` | `Docker / uvx (set SEC_EDGAR_USER_AGENT)` | SEC EDGAR filings (10-K, 10-Q, 8-K), XBRL facts, insider trades, 13F. |
| **mcp-server-yfinance** | `[GLOBAL]` | `no-auth` | `uvx mcp-server-yfinance@latest` | Yahoo Finance quotes, OHLCV, statements, options, news. |
| [**Alpha Vantage MCP (Official)**](https://mcp.alphavantage.co/mcp) | `[GLOBAL]` | `freemium` | `Remote https://mcp.alphavantage.co/mcp` | Equities, FX, crypto, fundamentals, technical & economic indicators. |
| [**EODHD MCP (Official)**](https://eodhd.com/api/) | `[GLOBAL]` | `freemium` | `Official MCP (API key or OAuth 2.1)` | 72+ tools: global EOD/intraday/tick, fundamentals, options, macro, US Treasury, news/sentiment, ESG. |
| **Massive / Polygon MCP (Official)** | `[US]` | `freemium` | `Hosted mcp.massive.com or local` | US equities, options, FX, crypto market data. |
