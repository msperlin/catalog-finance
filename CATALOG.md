# Data Catalog for Finance (`CATALOG.md`)

> **Machine-Readable Reference for AI Agents & Quant Researchers**  
> **Scope:** Global & Brazil public financial/economic data repositories, REST/bulk endpoints, R packages, Python libraries, and MCP servers.  
> **Maintainer:** Marcelo S. Perlin ([www.msperlin.com](https://www.msperlin.com))  
> **Last Verified:** 2027-01-02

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
| B3 official historical quotes & futures | B3 (COTAHIST / Derivatives) | `BR` | `no-auth` | rb3 | b3fileparser, pyield | — |
| Korean equities (KOSPI/KOSDAQ/KONEX) & DART disclosures | AI K-Stock Data | `KR` | `no-auth` | httr2, readr | requests, pandas | AI K-Stock Data MCP |
| Brazil survivorship-bias-free equities, fundamentals & funds (academic/paid) | Economatica | `BR` | `paid` | readxl, httr2 | pandas, requests | Economatica MCP |
| US index composition & weights (S&P 500, Russell 2000) | SEC EDGAR (Form N-PORT via IVV / VOO / IWM) | `US` | `user-agent` | httr2, xml2 | edgartools, pandas | sec-edgar-mcp |
| US corporate filings & XBRL financials | SEC EDGAR API (data.sec.gov) | `US` | `user-agent` | edgarWebR, httr2 | edgartools, requests | sec-edgar-mcp |
| US corporate events, governance & ownership (8-K, DEF 14A, 13D/G, Form 4) | SEC EDGAR & DERA Data Sets | `US` | `user-agent` | edgarWebR, httr2 | edgartools, pandas | sec-edgar-mcp |
| US IPOs, M&A & private placements (S-1, Form D, S-4, Form C) | SEC EDGAR & DERA Data Sets | `US` | `user-agent` | edgarWebR, httr2 | edgartools, pandas | sec-edgar-mcp |
| Brazil corporate financials (DFP / ITR) | CVM Open Data | `BR` | `no-auth` | GetDFPData2 (msperlin) | pandas / duckdb | cvm-mcp (msperlin) |
| Brazil corporate governance & reference (FRE) | CVM Open Data | `BR` | `no-auth` | GetFREData (msperlin) | pandas / duckdb | cvm-mcp (msperlin) |
| Brazil bank financials, Basel ratios & credit portfolios | BCB IF.data (Olinda OData) | `BR` | `no-auth` | httr2 + jsonlite | requests, pandas | — |
| Brazil company registry (CNPJ / partners) | Receita Federal (RFB) | `BR` | `no-auth` | — | rfbpy (msperlin) | — |
| Brazil sovereign bonds & yield curve | Tesouro Direto & ANBIMA | `BR` | `no-auth` | GetTDData (msperlin), rb3 | pyield | tesourodireto-mcp (msperlin) |
| US Treasury yields, debt & SOFR | US Treasury / NY Fed / FRED | `US` | `no-auth` | fredr, httr2 | requests, fredapi | — |
| Brazil central bank time series (Selic, IPCA, FX) | BCB SGS & Olinda | `BR` | `no-auth` | GetBCBData (msperlin), rbcb | python-bcb | bcb-mcp (msperlin) |
| US & global macro series (CPI, GDP, rates) | FRED | `US, GLOBAL` | `no-auth (CSV) / free-key (API)` | fredr, quantmod | fredapi, pandas.read_csv() | Official FRED MCP / EODHD MCP |
| Brazil macro & socio-economic tables | IPEA & IBGE SIDRA | `BR` | `no-auth` | ipeadatar, sidrar | ipeadatapy, sidrapy | — |
| Global macro (GDP, inflation, demographics) | World Bank / IMF / OECD / BIS | `GLOBAL` | `no-auth` | WDI, imfr, rsdmx | wbgapi, sdmx1 | — |
| Brazil investment funds & FIIs | CVM Open Data (FI / FII) | `BR` | `no-auth` | GetCVMData (msperlin) | pandas / duckdb | cvm-mcp (msperlin) |
| US institutional holdings (13F) & funds (N-PORT) | SEC EDGAR | `US` | `user-agent` | httr2 | edgartools | sec-edgar-mcp |
| Asset pricing factors (US & Global) | Ken French / JKP Factors / AQR / Open Asset Pricing | `GLOBAL` | `no-auth` | frenchdata, arrow | pandas_datareader (famafrench), pandas | — |
| Asset pricing factors (Brazil) | NEFIN-USP | `BR` | `no-auth` | read.csv() | pandas.read_csv() | — |
| VIX, SKEW & US futures positioning | CBOE & CFTC COT | `US` | `no-auth` | read.csv() | cot_reports, pandas | — |
| Crypto OHLCV & DeFi TVL/yields | Binance Vision & DeFiLlama | `GLOBAL` | `no-auth` | httr2 | ccxt, requests | — |
| Tokenized stock onchain quotes by issuer & order size | Feel.cash Tokenized Stock Quotes | `GLOBAL` | `no-auth` | read.csv(), httr2 | pandas, requests | Feel.cash MCP |
| Identifier mapping (ISIN/FIGI/LEI/CIK) | OpenFIGI, GLEIF, SEC company_tickers.json | `GLOBAL` | `no-auth / user-agent` | httr2 | requests | — |
| Retail CFD loss rates, prop firms, crypto venue access & market hours | TradingLookup Open Data | `GLOBAL` | `no-auth` | httr2, readr | tradinglookup, requests | TradingLookup MCP |
| Weather forecasts & revisions (energy, gas & renewables) | GribStream | `GLOBAL, US` | `freemium` | httr2 | gribstream, requests | GribStream MCP |
| Earnings call transcripts & audio (paid/freemium) | Quartr / EarningsCall / FMP / S&P Capital IQ | `GLOBAL` | `paid / freemium` | httr2, RPostgres | earningscall, wrds, requests | — |
| News NLP sentiment & L2/L3 order-book tick data (paid) | RavenPack / Databento | `GLOBAL` | `paid` | httr2, arrow | ravenpackapi, databento, wrds | — |
| All-in-one multi-asset API + MCP | EODHD / Alpha Vantage / Massive / Twelve Data / Alpaca | `GLOBAL` | `freemium` | alphavantager, httr2 | eodhd, polygon-api-client, twelvedata, alpaca-py | EODHD / Alpha Vantage / Massive / Twelve Data / Alpaca MCP |
| US short interest & Reg SHO daily short volume | FINRA Public Data API | `US` | `free-key` | httr2 | requests, pandas | — |
| Japanese equities & corporate disclosures (TSE / FSA) | J-Quants (JPX) & Japan EDINET v2 | `JP` | `freemium / free-key` | httr2 | jquants-api-client, edinet-tools | — |
| US bank Call Reports, balance sheets & failures | FDIC BankFind Suite API | `US` | `no-auth` | httr2, jsonlite | requests, pandas | — |
| EU & UK structured corporate filings (ESEF / Companies House) | filings.xbrl.org & UK Companies House | `EU, UK` | `no-auth / free-key` | httr2, jsonlite | xbrl-filings-api, requests | — |
| Brazil insurance & pension fund data | SUSEP & PREVIC Open Data | `BR` | `no-auth` | readr, httr2 | pandas, duckdb | — |
| US corporate bond returns, credit spreads & factors | Open Bond Asset Pricing (OSBAP) | `US` | `no-auth` | arrow::read_parquet() | pandas, polars, duckdb | — |
| Daily fitted US Treasury nominal & TIPS yield curves (since 1961) | Fed Gürkaynak-Sack-Wright (GSW) | `US` | `no-auth` | readr::read_csv() | pandas.read_csv() | — |
| Brazil corporate debentures, secondary spreads & IMA indices | ANBIMA Data & Developers API | `BR` | `freemium` | httr2 | requests, pandas | — |
| Global macro aggregator, EU HICP, US NIPA & vintage macro | DBnomics / Eurostat / US BEA / Philadelphia Fed RTDSM | `GLOBAL, US, EU` | `no-auth / free-key` | rdbnomics, eurostat, bea.R | dbnomics, eurostat, pybea | — |
| Brazil subnational fiscal reports & cleaned public data lake | Tesouro SICONFI & Base dos Dados | `BR` | `no-auth` | httr2, basedosdados | requests, basedosdados | — |
| US hedge fund monitor (Form PF), repo/MMFs, RIAs & REITs | OFR API / SEC Form ADV / Fed Z.1 / FTSE Nareit | `US` | `no-auth` | httr2, readr, readxl | requests, pandas | — |
| Agriculture, food prices & power/energy open data | USDA NASS / FAO / Brazil CCEE-ONS-ANP / ENTSO-E | `GLOBAL, US, EU, BR` | `no-auth / free-key` | rnassqs, readr, httr2 | requests, pandas, entsoe-py | — |
| q-factors, policy/geopolitical risk, sentiment, IPOs & macrohistory | global-q / EPU & GPR / Loughran-McDonald / JST / TNIC / Jay Ritter / SRISK-HKM | `GLOBAL, US` | `no-auth` | readr, readxl, tidytext | pandas | — |
| Crypto options/DVOL, on-chain perps & SQL blockchain analytics | Deribit / Hyperliquid / Dune Analytics | `GLOBAL` | `no-auth / freemium` | httr2 | requests, hyperliquid-python-sdk, dune-client | Dune Analytics MCP |
| Prediction markets, emissions, sanctions, lobbying, jobs & patents | Polymarket & Kalshi / Climate TRACE / OpenSanctions / LDA & USAspending / CGU / Indeed / PatentsView | `GLOBAL, US, BR` | `no-auth / free-key / freemium` | httr2, readr, patentsview | py-clob-client, kalshi-python, requests, pandas | — |

---

## 1. Equities, Prices & Market Data

Global, US, and Brazilian equity prices, dividends, splits, indices, and exchange market data.

### Yahoo Finance `[GLOBAL]` `[US]` `[BR]` · `no-auth` · `msperlin`

Global equities, ETFs, indices, FX, crypto, dividends, splits, basic fundamentals, and US options chains.
- **Coverage:** B3 tickers use the .SA suffix (e.g. PETR4.SA, VALE3.SA, ^BVSP).
- **Research Metadata:** Frequency: intraday, daily, weekly, monthly · History from: 1962 · Survivorship-bias-free: No
- **License:** `personal-non-commercial` · redistribution: `no-redistribution` — Personal/research use only; Yahoo ToS prohibits commercial use or redistribution.
- **Portal / Repo:** https://github.com/ropensci/yfR
- **R:** yfR (msperlin — ropensci/yfR: caching, parallel downloads, returns) · quantmod · tidyquant
- **Python:** yfinance
- **MCP:** uvx mcp-server-yfinance@latest
- **Gotchas:**
  - Unofficial API subject to rate-limiting and occasional cookie/crumb changes.
  - Always use yfR or up-to-date yfinance (never pandas-datareader for Yahoo).
  - Adjusted close incorporates splits and dividends.

### B3 Official Market Data (COTAHIST & Market Files) `[BR]` · `no-auth`

Official Brazilian exchange (B3) daily historical quotes (COTAHIST back to 1986), index compositions, futures, options, and yield curves.
- **Research Metadata:** Frequency: daily · History from: 1986 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `personal-non-commercial` · redistribution: `no-redistribution` — Public historical files from B3 for personal/academic analysis; redistribution requires B3 vendor agreement.
- **Portal / Repo:** https://www.b3.com.br
- **R:** rb3 (https://github.com/wilsonfreitas/rb3)
- **Python:** b3fileparser · pyield
- **Gotchas:**
  - COTAHIST prices are unadjusted for splits/dividends (unlike Yahoo Finance adj_close).
  - For total-return series of B3 stocks, combine with corporate actions or use yfR/yfinance.

### SEC EDGAR Index Composition (via Index ETF Form N-PORT) `[US]` · `user-agent`

Reconstruct point-in-time US equity index constituents and weights (S&P 500, Russell 1000/2000, US Total Market, Nasdaq-100) from official SEC EDGAR Form NPORT-P filings of flagship index-tracking ETFs (e.g., IVV, VOO, VTI, IWM).
- **Coverage:** Quarterly/monthly machine-readable holdings (ticker, CUSIP, ISIN, LEI, shares, USD value, % weight) back to 2019 via Form N-PORT XML and bulk TSV archives.
- **Research Metadata:** Frequency: quarterly · History from: 2019 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — US federal government filings (SEC EDGAR Form N-PORT); public domain.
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
- **Research Metadata:** Frequency: intraday, daily · History from: 2000 · Survivorship-bias-free: No
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Commercial API terms (free tier for testing/personal use); no raw data redistribution.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Quote endpoint | `https://brapi.dev/api/quote/{ticker}?token={KEY}` | — |

- **R:** httr2
- **Python:** requests
- **Gotchas:**
  - Free tier has rate limits and restricted tickers without a token (PETR4, MGLU3, VALE3, ITUB4 work on demo).

### Economatica (Brazil & LatAm Institutional Database) `[BR]` `[GLOBAL]` · `paid`

Flagship institutional and academic platform for Brazil and Latin America (~40 years of history): survivorship-bias-free B3 equities (including delisted firms), dividend/split-adjusted prices, standardized CVM financial statements, investment funds (FI/FII), fixed income, and macro indicators.
- **Coverage:** Brazil (B3 equities, delisted companies, CVM fundamentals, ANBIMA/CVM funds, FIIs, fixed income), Latin America, and US equities/funds.
- **Research Metadata:** Frequency: daily, monthly, quarterly, annual · History from: 1986 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Paid institutional/academic subscription; strictly no redistribution of raw data.
- **Auth / Rate Limit:** Commercial or university/academic license required (widely licensed by Brazilian business schools & finance departments).
- **Portal / Repo:** https://www.economatica.com
- **R:** readxl (Excel Add-in exports) · httr2 (Economatica REST API)
- **Python:** pandas.read_excel() (Excel Add-in exports) · requests (Economatica REST API / Data Feed)
- **MCP:** Economatica MCP (enterprise/licensed AI integration)
- **Gotchas:**
  - Check whether your Brazilian university or business school already provides campus/VPN access before purchasing a license.
  - Always enable 'include cancelled/delisted companies' (empresas canceladas) in stock screeners to avoid survivorship bias in academic studies.
  - Verify price adjustment settings (dividend-adjusted vs. inflation-adjusted in BRL/USD) before exporting return panels.

### Alpha Vantage `[GLOBAL]` `[US]` · `freemium`

Equities, ETFs, intraday, FX, crypto, commodities, fundamentals, earnings, news sentiment, and 50+ server-side technical indicators.
- **Research Metadata:** Frequency: intraday, daily, quarterly, annual · History from: 1999 · Survivorship-bias-free: No
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Proprietary API ToS; free tier for personal use, commercial plans available, no raw redistribution.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Query API | `https://www.alphavantage.co/query?function=TIME_SERIES_DAILY_ADJUSTED&symbol=IBM&apikey={KEY}` | — |
| Official Hosted MCP | `https://mcp.alphavantage.co/mcp` | — |

- **R:** alphavantager
- **Python:** alpha_vantage
- **MCP:** https://mcp.alphavantage.co/mcp
- **Gotchas:**
  - Free tier is strictly capped (~25 requests/day) and some adjusted/intraday endpoints are premium-only.

### EODHD (All-in-One Global Market, Fundamentals & Alt-Data API) `[GLOBAL]` `[US]` `[BR]` `[EU]` · `freemium`

Comprehensive multi-asset API across 60+ global exchanges (150,000+ tickers, including B3 .SA): EOD, bulk EOD, intraday, tick, real-time WebSockets, fundamentals, dividends/splits, US options with Greeks, news & tweet sentiment, macro & economic events, calendars, US Treasuries & corporate bonds, insider trades, technicals, and stock screener.
- **Coverage:** Equities, ETFs, mutual funds, indices, FX, crypto, US options, US corporate/government bonds, and macro series across 60+ global exchanges (30+ years EOD history).
- **Research Metadata:** Frequency: intraday, daily, quarterly, annual · History from: 1970 · Survivorship-bias-free: Yes
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Proprietary API license; personal/commercial tiers available, redistribution requires dedicated license.
- **Auth / Rate Limit:** Free tier & public 'demo' token work on AAPL.US, TSLA.US, VTI.US, AMZN.US, BTC-USD.CC, EURUSD.FOREX; paid plans unlock 60+ exchanges and all endpoints.
- **Portal / Repo:** https://eodhd.com/financial-apis/

| Endpoint | URL | Notes |
| --- | --- | --- |
| EOD Historical OHLCV | `https://eodhd.com/api/eod/{TICKER}.{EXCHANGE}?api_token={KEY}&fmt=json` | Daily, weekly, or monthly OHLCV + adjusted close (also supports fmt=csv) |
| Bulk EOD (Whole Exchange) | `https://eodhd.com/api/eod-bulk-last-day/{EXCHANGE}?api_token={KEY}&fmt=json` | Single request for all tickers on an exchange (e.g. US, SA) for a date, plus splits/dividends |
| Intraday & Tick Data | `https://eodhd.com/api/intraday/{TICKER}.{EXCHANGE}?interval=5m&api_token={KEY}&fmt=json` | 1m, 5m, 1h bars; US tick-by-tick trades via /api/ticks/?s={TICKER}.US |
| Real-Time Quotes & WebSockets | `https://eodhd.com/api/real-time/{TICKER}.{EXCHANGE}?api_token={KEY}&fmt=json` | Live/delayed snapshot; streaming WebSocket at wss://ws.eodhistoricaldata.com/ws/{us|eu|forex|crypto} |
| Fundamentals & Bulk Fundamentals | `https://eodhd.com/api/fundamentals/{TICKER}.{EXCHANGE}?api_token={KEY}&fmt=json` | Balance sheet, income, cash flow, ratios, officers, ETF holdings, ESG; bulk via /api/bulk-fundamentals/{EXCHANGE} |
| Dividends & Splits | `https://eodhd.com/api/div/{TICKER}.{EXCHANGE}?api_token={KEY}&fmt=json` | Historical dividends (/api/div/...) and stock splits (/api/splits/...) |
| US Options Chains & Greeks | `https://eodhd.com/api/options/{TICKER}.US?api_token={KEY}` | US equity/ETF options contracts with IV, open interest, Delta, Gamma, Theta, Vega, Rho |
| Financial News & Sentiment | `https://eodhd.com/api/news?s={TICKER}.{EXCHANGE}&api_token={KEY}&fmt=json` | Ticker-tagged news + NLP sentiment (/api/sentiments and /api/sent-tweets for social sentiment) |
| Macro Indicators & Economic Events | `https://eodhd.com/api/macro-indicator/{COUNTRY_ISO3}?indicator=gdp_current_usd&api_token={KEY}&fmt=json` | 30+ country macro series + economic release calendar at /api/economic-events |
| Calendars (Earnings, IPOs, Splits, Dividends) | `https://eodhd.com/api/calendar/earnings?api_token={KEY}&fmt=json` | Also /api/calendar/ipos, /api/calendar/splits, and /api/calendar/trends |
| Bonds & US Treasury Rates | `https://eodhd.com/api/bond-fundamentals/{ISIN}?api_token={KEY}&fmt=json` | US corporate bonds (by ISIN/CUSIP) and US Treasury yields via /api/us-treasury-yield-rates |
| Insider Transactions (SEC Form 4) | `https://eodhd.com/api/insider-transactions?code={TICKER}.US&api_token={KEY}&fmt=json` | Structured SEC Form 4 executive/director buys and sells |
| Technical Indicators & Screener | `https://eodhd.com/api/technical/{TICKER}.{EXCHANGE}?function=rsi&api_token={KEY}&fmt=json` | Server-side SMA, EMA, RSI, MACD, ATR; global stock screener at /api/screener |
| Exchanges, Holidays & Symbol Search | `https://eodhd.com/api/exchanges-list/?api_token={KEY}&fmt=json` | Exchange directory, trading hours/holidays (/api/exchange-details/{EX}), and lookup (/api/search/{QUERY}) |
| Official MCP Server (v1 API Key & v2 OAuth) | `https://mcp.eodhd.com/v2/mcp` | 72+ AI agent tools; v1 key-based at https://mcp.eodhd.com/v1/mcp?apikey={KEY} |

- **R:** httr2 · read.csv() (supports fmt=csv)
- **Python:** eodhd (pip install eodhd) · requests · pandas.read_csv()
- **MCP:** Official EODHD MCP — v2 OAuth: https://mcp.eodhd.com/v2/mcp · v1 Key: https://mcp.eodhd.com/v1/mcp?apikey={KEY}
- **Gotchas:**
  - Free tier & 'demo' token are limited to demo tickers (AAPL.US, TSLA.US, VTI.US, EURUSD.FOREX, BTC-USD.CC) and a small daily API call budget.
  - Different endpoints consume different API call weights (e.g., Fundamentals = 10 calls, Bulk EOD = 100 calls).
  - Brazilian B3 tickers use the .SA exchange suffix (e.g., PETR4.SA, VALE3.SA).

### Massive (formerly Polygon.io) `[US]` · `freemium`

US stocks, options, indices, forex, and crypto aggregates, snapshots, and tick/trade data.
- **Research Metadata:** Frequency: tick, intraday, daily · History from: 2003 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Proprietary market-data API; exchange redistribution requires separate vendor agreements.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Aggregates REST API | `https://api.polygon.io/v2/aggs/ticker/{ticker}/range/1/day/{from}/{to}?apiKey={KEY}` | — |

- **R:** httr2
- **Python:** polygon-api-client
- **MCP:** mcp.massive.com (Official)
- **Gotchas:**
  - Free tier provides 5 req/min and 2 years of delayed EOD history.

### AI K-Stock Data (Korean Equities & DART Disclosures) `[KR]` · `no-auth`

South Korean listed-company market data and official DART corporate disclosures covering 2,780+ tickers across KOSPI, KOSDAQ, and KONEX, with T+1 confirmed closing prices, disclosure receipt timestamps (HH:MM with session flags), and filing-derived earnings/valuation metrics.
- **Coverage:** 2,780+ Korean equities on KOSPI, KOSDAQ, and KONEX (no ETFs): daily T+1 confirmed closing prices and indices from 2020-01-02 (FSC public data portal), DART disclosure timestamps (pre-open / intraday / after-close), and revenue, operating income, net income, and PER/PBR computed from filings.
- **Research Metadata:** Frequency: daily, quarterly, event-driven · History from: 2020 · Point-in-time: Yes
- **License:** `personal-non-commercial` · redistribution: `no-redistribution` — Non-commercial use with attribution only (aiksd-public-1.2); commercial redistribution is not permitted. Prices via FSC public data portal (KOGL Type 1); disclosures follow FSS DART terms.
- **Auth / Rate Limit:** Zero-auth public JSON/CSV endpoints (CORS *) and Streamable HTTP MCP server; no sign-up or API key required.
- **Portal / Repo:** https://aikstockdata.com

| Endpoint | URL | Notes |
| --- | --- | --- |
| Public Data Catalog (JSON) | `https://aikstockdata.com/data/public/index.json` | Master index of available public JSON/CSV files and schema metadata |
| Latest Trading Session (JSON) | `https://aikstockdata.com/data/public/today.json` | Summary snapshot for the most recent T+1 confirmed trading session |
| Single Stock Snapshot (JSON — e.g. Samsung 005930) | `https://aikstockdata.com/data/public/s/005930.json` | Per-stock quote, financials, valuation, and recent DART disclosures (replace 005930 with any 6-digit KRX code) |
| Bulk Daily Quotes (CSV) | `https://aikstockdata.com/data/public/quotes.csv` | Full-market daily closing quotes across KOSPI, KOSDAQ, and KONEX |
| Top 100 Recent Disclosures (JSON) | `https://aikstockdata.com/data/public/disclosures_top100.json` | Recent DART filings with HH:MM receipt timestamps and session flags |
| OpenAPI Spec | `https://aikstockdata.com/openapi.json` | Machine-readable schema (also llms.txt at https://aikstockdata.com/llms.txt) |
| MCP Server (Streamable HTTP) | `https://mcp.aikstockdata.com/mcp` | 12 read-only tools, zero auth |

- **Key Series IDs:** `Daily T+1 confirmed closing prices & market cap for 2,780+ KOSPI/KOSDAQ/KONEX stocks (since 2020-01-02)` · `DART disclosure receipt timestamps (HH:MM) with pre-open / intraday / after-close session classification` · `Filing-derived earnings (revenue, operating income, net income) and PER/PBR valuation ratios`
- **R:** httr2 · readr (direct CSV/JSON downloads)
- **Python:** requests · pandas.read_csv()
- **MCP:** AI K-Stock Data MCP — https://mcp.aikstockdata.com/mcp (Streamable HTTP, 12 tools)
- **Gotchas:**
  - Data license (aiksd-public-1.2) permits non-commercial use with attribution only; commercial redistribution is not permitted (prices from FSC KOGL Type 1; disclosures under FSS DART terms).
  - Prices are T+1 confirmed closes (not real-time) and cover KOSPI, KOSDAQ, and KONEX equities only (no ETFs).
  - quotes.csv uses UTF-8 with BOM and Korean headers for ticker/name columns (종목코드, 종목명).

### FINRA Public Data API (Short Interest & Reg SHO) `[US]` · `free-key`

Bi-monthly equity short interest and Reg SHO daily short sale volume published by FINRA via REST JSON/CSV endpoints.
- **Research Metadata:** Frequency: daily, weekly, monthly · History from: 2018 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Public FINRA transparency data (free API credentials); cite FINRA and review FINRA Terms of Use for redistribution.
- **Auth / Rate Limit:** Free Public API credential registration via FINRA Developer Center.
- **Portal / Repo:** https://developer.finra.org/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Consolidated Short Interest (JSON/CSV) | `https://api.finra.org/data/group/otcMarket/name/consolidatedShortInterest` | — |
| FINRA Developer Docs | `https://developer.finra.org/docs` | — |

- **R:** httr2
- **Python:** requests · pandas

### Tiingo (EOD Prices, IEX Intraday, Crypto & News) `[US]` `[GLOBAL]` · `freemium`

Developer-friendly split/dividend-adjusted EOD equities (including delisted coverage), IEX real-time/intraday feeds, FX, crypto, and curated financial news.
- **Research Metadata:** Frequency: intraday, daily · History from: 1962 · Survivorship-bias-free: Yes
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Personal/academic free tier; commercial use and raw data redistribution require a commercial Tiingo license.
- **Portal / Repo:** https://www.tiingo.com/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Tiingo API Overview | `https://www.tiingo.com/documentation/general/overview` | — |
| Daily EOD Prices | `https://api.tiingo.com/tiingo/daily/{ticker}/prices?startDate={YYYY-MM-DD}&token={KEY}` | — |

- **R:** riingo · httr2
- **Python:** tiingo (pip install tiingo) · requests

### Twelve Data (Global Multi-Asset API & MCP) `[GLOBAL]` `[US]` `[EU]` `[BR]` · `freemium`

Global equities, ETFs, forex, crypto, and 100+ technical indicators via REST/WebSocket and an official hosted Model Context Protocol server.
- **Research Metadata:** Frequency: intraday, daily, weekly, monthly · History from: 1980 · Survivorship-bias-free: No
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Proprietary API license (free starter tier); redistribution requires commercial agreement.
- **Portal / Repo:** https://twelvedata.com/

| Endpoint | URL | Notes |
| --- | --- | --- |
| API Documentation | `https://twelvedata.com/docs` | — |
| Time Series Endpoint | `https://api.twelvedata.com/time_series?symbol={SYMBOL}&interval=1day&apikey={KEY}` | — |
| Official MCP Repository | `https://github.com/twelvedata/mcp` | — |

- **R:** httr2
- **Python:** twelvedata (pip install twelvedata) · requests
- **MCP:** Twelve Data MCP (Official) — https://mcp.twelvedata.com/mcp

### J-Quants API (JPX / Tokyo Stock Exchange) `[JP]` · `freemium`

Official Japan Exchange Group (JPX) market data API providing cleansed Tokyo Stock Exchange daily OHLCV, listed-company financials, earnings calendars, and index/options data.
- **Research Metadata:** Frequency: daily, quarterly, annual · History from: 2008 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Official JPX data under J-Quants terms; strictly no unauthorized redistribution.
- **Auth / Rate Limit:** Free tier offers delayed/limited window; paid plans unlock full Tokyo Stock Exchange history.
- **Portal / Repo:** https://jpx.gitbook.io/j-quants-en

| Endpoint | URL | Notes |
| --- | --- | --- |
| J-Quants English Documentation | `https://jpx.gitbook.io/j-quants-en` | — |
| Daily Stock Quotes | `https://api.jquants.com/v1/prices/daily_quotes?code={CODE}&date={YYYYMMDD}` | — |
| Official Python Client (PyPI) | `https://pypi.org/project/jquants-api-client/` | — |

- **R:** httr2
- **Python:** jquants-api-client (pip install jquants-api-client) · requests

### Alpaca Market Data API & MCP `[US]` · `freemium`

Historical and live US equity, options, and crypto bars, trades, quotes, and news via REST/WebSocket plus an official MCP server.
- **Research Metadata:** Frequency: tick, intraday, daily · History from: 2016 · Survivorship-bias-free: No · Point-in-time: Yes
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Free paper/IEX tier for personal use; commercial redistribution requires separate exchange licenses.
- **Portal / Repo:** https://docs.alpaca.markets/docs/about-market-data-api

| Endpoint | URL | Notes |
| --- | --- | --- |
| Stock Bars REST v2 | `https://data.alpaca.markets/v2/stocks/{symbol}/bars?timeframe=1Day` | — |
| Official MCP Server (GitHub) | `https://github.com/alpacahq/alpaca-mcp-server` | — |
| Official Python SDK (PyPI) | `https://pypi.org/project/alpaca-py/` | — |

- **R:** httr2
- **Python:** alpaca-py (pip install alpaca-py) · requests
- **MCP:** Alpaca MCP Server (Official) — https://github.com/alpacahq/alpaca-mcp-server

---

## 2. Corporate Filings, Fundamentals & Governance

US SEC EDGAR XBRL/submissions/bulk/EFTS APIs, Brazil CVM open data (DFP, ITR, FRE, FCA), BCB IF.data (banks & financial institutions), Receita Federal CNPJ registry, and SimFin.

### SEC EDGAR API (data.sec.gov & efts.sec.gov) `[US]` · `user-agent`

Gold-standard free public source for US corporate filings (10-K, 10-Q, 8-K, 13F, Form 4) and structured XBRL financial statements.
- **Coverage:** All SEC-registered US and foreign-private issuers; full-text search since 2001; master index back to 1993.
- **Research Metadata:** Frequency: quarterly, annual, event-driven · History from: 1994 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — US federal government public filings (17 U.S.C. § 105); freely redistributable.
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

### SEC EDGAR Corporate Events, Governance & Ownership (8-K, DEF 14A, 13D/G, Form 4) `[US]` · `user-agent`

Real-time material corporate events (8-K), executive pay and board governance proxies (DEF 14A), activist/blockholder >5% stakes (SC 13D/13G), and insider trades (Forms 3/4/5).
- **Coverage:** All US public issuers; 8-K item-tagged events, DEF 14A Pay-vs-Performance XBRL, 13D/13G ownership filings, and quarterly bulk DERA Insider Transactions TSV zips.
- **Research Metadata:** Frequency: event-driven, annual · History from: 1994 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — US federal government public filings (SEC EDGAR & DERA); freely redistributable.
- **Auth / Rate Limit:** No API key. Mandatory custom User-Agent header with app name + email; max 10 req/s.
- **Portal / Repo:** https://www.sec.gov/data-research/sec-markets-data

| Endpoint | URL | Notes |
| --- | --- | --- |
| EFTS Event & Governance Search | `https://efts.sec.gov/LATEST/search-index?q={query}&forms=8-K,DEF%2014A,SC%2013D,SC%2013G` | Full-text search across 8-K events, proxy statements, and activist 13D letters |
| Entity Submissions (Filter by Form & 8-K Items) | `https://data.sec.gov/submissions/CIK{cik10}.json` | Includes filings.recent.items array for standardized 8-K Item numbers (e.g. 2.02, 5.02, 1.05) |
| SEC DERA Insider Transactions Data Sets | `https://www.sec.gov/data-research/sec-markets-data` | Quarterly bulk TSV zips extracted from Section 16 Forms 3, 4, and 5 XML |

- **Key Series IDs:** `8-K Items: 1.01/2.01 (M&A), 1.03 (Bankruptcy), 1.05 (Cybersecurity), 2.02 (Earnings), 5.02 (CEO/CFO Turnover)` · `DEF 14A (Executive compensation, Pay-vs-Performance XBRL, board independence)` · `SC 13D (Activist >5% stakes) & SC 13G (Passive >5% stakes)` · `Form 3 / 4 / 5 (Officer & director buys, sells, option grants, Rule 10b5-1 flags)`
- **R:** edgarWebR · httr2 + xml2 (parse Form 4 / 13D XML and DERA TSV zips)
- **Python:** edgartools (Company('AAPL').get_filings(form='8-K' | 'DEF 14A' | '4' | 'SC 13D')) · requests + pandas
- **MCP:** sec-edgar-mcp
- **Gotchas:**
  - 8-K Item codes changed in August 2004; map pre-2004 item numbers separately for long event studies.
  - Form 4 XML separates non-derivative (common stock) and derivative (options/RSUs) tables; filter transactionCode ('P' = open-market purchase, 'S' = sale) to isolate discretionary trades.
  - 13D/13G filings are indexed under both the target company CIK and the reporting investor CIK.

### SEC EDGAR Capital Raising, IPOs, M&A & Private Markets (S-1, Form D, S-4, Form C) `[US]` · `user-agent`

US IPO and follow-on prospectuses (S-1, F-1, 424B4), private placements & VC/PE/hedge fund raises (Form D), M&A/tender offers (S-4, DEFM14A, SC TO), and crowdfunding/Reg A+ (Form C, 1-A).
- **Coverage:** Public equity offerings, Regulation D exempt private offerings (quarterly bulk TSV zips since 2008), M&A deal documents, and Reg CF crowdfunding offerings.
- **Research Metadata:** Frequency: event-driven · History from: 2008 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — US federal government public filings (SEC EDGAR); freely redistributable.
- **Auth / Rate Limit:** No API key. Mandatory custom User-Agent header with app name + email; max 10 req/s.
- **Portal / Repo:** https://www.sec.gov/data-research/sec-markets-data

| Endpoint | URL | Notes |
| --- | --- | --- |
| SEC DERA Form D & Crowdfunding Data Sets | `https://www.sec.gov/data-research/sec-markets-data` | Quarterly bulk TSV zips for Form D (Reg D private placements) and Form C (Reg CF crowdfunding) |
| EFTS IPO & M&A Filing Search | `https://efts.sec.gov/LATEST/search-index?q={query}&forms=S-1,424B4,S-4,DEFM14A,SC%20TO-T,D` | Search prospectuses, merger proxies, tender offers, and Form D notices |
| Entity Submissions API | `https://data.sec.gov/submissions/CIK{cik10}.json` | Retrieve S-1/424B4 IPO registration history, S-4 merger filings, or Form D XML documents |

- **Key Series IDs:** `S-1 / F-1 / 424B4 (IPO & follow-on prospectuses, pricing, underwriter syndicates)` · `Form D (Reg D Rule 506(b)/506(c) startup, VC, PE & hedge fund private placements)` · `S-4 / DEFM14A / SC TO (M&A deal terms, fairness opinions, tender offers)` · `Form C (Regulation Crowdfunding) & Form 1-A (Regulation A+ mini-IPOs)`
- **R:** edgarWebR · httr2 + xml2 (parse Form D XML / DERA TSV zips)
- **Python:** edgartools (get_filings(form='S-1' | 'D' | 'S-4' | 'C')) · requests + pandas / duckdb
- **MCP:** sec-edgar-mcp
- **Gotchas:**
  - Final IPO offer price and share count appear in the final prospectus (424B4), not the initial S-1 filing.
  - Form D filings include amendments (D/A) — deduplicate by CIK and offering date to avoid double-counting total capital raised.
  - Private issuers filing Form D often do not have tickers or stock prices; link them via CIK, entity name, or executive names.

### CVM Open Data (dados.cvm.gov.br) `[BR]` · `no-auth` · `msperlin`

Brazilian securities regulator open-data repository: DFP (annual), ITR (quarterly), FRE (36 governance tables), FCA (registry), and VLMO (insider trading).
- **Research Metadata:** Frequency: quarterly, annual, event-driven · History from: 2010 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Brazilian Open Government Data (Lei de Acesso à Informação); cite CVM.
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

### BCB IF.data — Financial Institutions Data (Banco Central do Brasil) `[BR]` · `no-auth`

Quarterly balance sheets, income statements, Basel/prudential capital ratios, and granular credit portfolios (by risk level, indexer, region, CNAE, and borrower size) for all BCB-regulated Brazilian financial institutions.
- **Coverage:** All BCB-authorized banks, credit unions, fintechs, payment institutions, and prudential/financial conglomerates in normal operation; quarterly reports (YYYY03, YYYY06, YYYY09, YYYY12).
- **Research Metadata:** Frequency: quarterly · History from: 2000 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Banco Central do Brasil Open Data; free to use and redistribute with attribution.
- **Portal / Repo:** https://www3.bcb.gov.br/ifdata/

| Endpoint | URL | Notes |
| --- | --- | --- |
| IF.data Interactive Web Portal & CSV Export | `https://www3.bcb.gov.br/ifdata/` | Interactive tables and direct CSV downloads by report, consolidation scope, and quarter |
| Olinda OData — List of Reports | `https://olinda.bcb.gov.br/olinda/servico/IFDATA/versao/v1/odata/ListaDeRelatorio()?$format=json` | Returns the 16 report codes (NumeroRelatorio 1–16) and titles |
| Olinda OData — Institution Registry (IfDataCadastro) | `https://olinda.bcb.gov.br/olinda/servico/IFDATA/versao/v1/odata/IfDataCadastro(AnoMes=@AnoMes)?@AnoMes={YYYYMM}&$format=json` | Institution metadata: CodInst, CNPJ, conglomerate codes, segment (S1–S5), UF, and activity status |
| Olinda OData — Report Values (IfDataValores) | `https://olinda.bcb.gov.br/olinda/servico/IFDATA/versao/v1/odata/IfDataValores(AnoMes=@AnoMes,TipoInstituicao=@TipoInstituicao,Relatorio=@Relatorio)?@AnoMes={YYYYMM}&@TipoInstituicao={1-4}&@Relatorio='{1-16}'&$format=json` | All line-item values (Saldo) for a quarter, consolidation type (1–4), and report (1–16); supports $format=text/csv |
| Olinda IFDATA API Documentation | `https://olinda.bcb.gov.br/olinda/servico/IFDATA/versao/v1/documentacao` | Official OData schema, parameters, and field definitions |

- **Key Series IDs:** `Report 1 (Resumo) & 2–4 (Ativo, Passivo, Demonstração de Resultado — balance sheet & income statement)` · `Report 5 (Informações de Capital — Basel III index, Tier 1, CET1, RWA, leverage ratio)` · `Reports 7–14 & 16 (Carteira de Crédito Ativa — by indexer, risk level, region, PF/PJ maturity, CNAE, borrower size)` · `Report 15 (Movimentação de Câmbio no Trimestre — quarterly FX volume)`
- **R:** httr2 + jsonlite (query Olinda OData directly)
- **Python:** requests / httpx + pandas · python-bcb (OData client)
- **Gotchas:**
  - Quarterly publication lag: March, June, and September quarters are released ~60 days after quarter-end; December is released ~90 days after year-end.
  - TipoInstituicao controls consolidation scope: 1 = Prudential Conglomerates & Independent Institutions, 2 = Financial Conglomerates & Independent Institutions, 3 = Individual Institutions, 4 = FX-Authorized Institutions.
  - In OData URLs, Relatorio is a string parameter and must be single-quoted (e.g. @Relatorio='1'), while AnoMes (YYYYMM) and TipoInstituicao (1–4) are unquoted integers.
  - Join IfDataValores with IfDataCadastro on (CodInst, AnoMes/Data) to get institution names, CNPJs, and prudential segments.

### Receita Federal do Brasil (RFB) — Open CNPJ Registry `[BR]` · `no-auth` · `msperlin`

Complete Brazilian corporate registry (Empresas, Estabelecimentos, Sócios/QSA, Simples Nacional, CNAE, Municípios) — 60M+ entities, updated monthly.
- **Research Metadata:** Frequency: monthly, snapshot · History from: 2021 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Receita Federal Open Data (dados.gov.br); free to use and redistribute with attribution.
- **Portal / Repo:** https://github.com/msperlin/rfbpy
- **Python:** rfbpy (msperlin — pip install rfbpy · downloads, extracts, and loads into SQLite/Parquet via DuckDB)
- **Gotchas:**
  - Raw RFB archives are ~6-8 GB compressed (~30+ GB uncompressed) on a flaky Nextcloud load balancer; rfbpy handles retries and .part resumption.

### SimFin `[US]` `[GLOBAL]` · `free-key`

Standardized income statements, balance sheets, cash flows, and daily share prices for US and selected international equities.
- **Research Metadata:** Frequency: daily, quarterly, annual · History from: 2007 · Survivorship-bias-free: No
- **License:** `personal-non-commercial` · redistribution: `no-redistribution` — Free bulk downloads for personal/academic research; commercial use or redistribution requires SimFin+.
- **Portal / Repo:** https://github.com/matthiasgomolka/simfinapi
- **R:** simfinapi (https://github.com/matthiasgomolka/simfinapi)
- **Python:** simfin
- **Gotchas:**
  - Free tier has a 1-year lag on the most recent filings and daily download caps. Do not use archived simfinR.

### FDIC BankFind Suite API (US Bank Financials & Institutions) `[US]` · `no-auth`

Official US Federal Deposit Insurance Corporation (FDIC) API covering bank Call Reports, balance sheets, income statements, capital ratios, branch deposits (SOD), and bank failures (US counterpart to BCB IF.data).
- **Research Metadata:** Frequency: quarterly, event-driven, snapshot · History from: 1992 · Survivorship-bias-free: Yes
- **License:** `public-domain` · redistribution: `allowed` — US federal government agency (FDIC) open data; public domain.
- **Auth / Rate Limit:** Public REST API works without an API key (optional free key available for high-volume tracking).
- **Portal / Repo:** https://banks.data.fdic.gov/docs/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Institutions Directory API | `https://banks.data.fdic.gov/api/institutions?limit=1` | — |
| Quarterly Call Report Financials API | `https://banks.data.fdic.gov/api/financials?limit=1` | — |

- **R:** httr2 · jsonlite
- **Python:** requests · pandas

### XBRL International ESEF / UKSEF Filings (filings.xbrl.org) `[EU]` `[UK]` · `no-auth`

Machine-readable European Single Electronic Format (ESEF) and UKSEF annual corporate reports in xBRL-JSON indexed by LEI and country via an unauthenticated JSON:API.
- **Research Metadata:** Frequency: annual · History from: 2020 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Public European/UK regulated filings aggregated by XBRL International; cite source.
- **Portal / Repo:** https://www.esma.europa.eu/issuer-disclosure/electronic-reporting

| Endpoint | URL | Notes |
| --- | --- | --- |
| XBRL Filings JSON:API | `https://filings.xbrl.org/api/filings?filter[country]={ISO2}&page[size]=20` | — |
| Python Wrapper (xbrl-filings-api) | `https://pypi.org/project/xbrl-filings-api/` | — |

- **R:** httr2 · jsonlite
- **Python:** xbrl-filings-api (pip install xbrl-filings-api) · requests

### UK Companies House API `[UK]` `[EU]` · `free-key`

Official UK public corporate registry exposing company profiles, officers, persons with significant control (PSCs), charges/mortgages, insolvency notices, and digital accounts filings.
- **Research Metadata:** Frequency: event-driven, annual, snapshot · History from: 1995 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — UK Open Government Licence (OGL v3.0); attribution required.
- **Auth / Rate Limit:** Free API key via Companies House Developer Hub (HTTP Basic Auth; 600 req / 5 min).
- **Portal / Repo:** https://developer.company-information.service.gov.uk/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Company Profile REST | `https://api.company-information.service.gov.uk/company/{company_number}` | — |
| Filing History REST | `https://api.company-information.service.gov.uk/company/{company_number}/filing-history` | — |

- **R:** httr2
- **Python:** requests · pandas

### Japan EDINET API v2 (Financial Services Agency) `[JP]` · `free-key`

Official Japanese Financial Services Agency (FSA) securities disclosure repository providing XBRL, CSV, JSON, and PDF corporate filings (Japanese counterpart to SEC EDGAR and CVM).
- **Research Metadata:** Frequency: quarterly, annual, event-driven · History from: 2014 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Official Japanese FSA public disclosures; cite EDINET / FSA.
- **Auth / Rate Limit:** Free Subscription-Key registration on the FSA EDINET portal.
- **Portal / Repo:** https://disclosure2.edinet-fsa.go.jp/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Document List API v2 | `https://api.edinet-fsa.go.jp/api/v2/documents.json?date={YYYY-MM-DD}&type=2&Subscription-Key={KEY}` | — |
| Python Wrapper (edinet-tools) | `https://pypi.org/project/edinet-tools/` | — |

- **R:** httr2
- **Python:** edinet-tools (pip install edinet-tools) · requests

### SUSEP Dados Estatísticos & Open Data (Brazil Insurance & Pensions) `[BR]` · `no-auth`

Official Brazilian insurance, open private pension (previdência aberta), capitalization, and reinsurance regulator datasets covering premiums, claims, technical provisions, and insurer financial statements.
- **Research Metadata:** Frequency: monthly, quarterly, annual · History from: 1999 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Brazilian Open Government Data (Lei de Acesso à Informação); cite SUSEP.
- **Portal / Repo:** https://www.gov.br/susep/pt-br/central-de-conteudos/dados-estatisticos

| Endpoint | URL | Notes |
| --- | --- | --- |
| SUSEP Statistical Portal | `https://www.gov.br/susep/pt-br/central-de-conteudos/dados-estatisticos` | — |
| SUSEP Datasets on dados.gov.br | `https://dados.gov.br/dados/organizacoes/visualizar/superintendencia-de-seguros-privados-susep` | — |

- **R:** readr · httr2
- **Python:** pandas · duckdb

---

## 3. Fixed Income, Yields & Sovereign Debt

Brazilian Tesouro Direto and ANBIMA yield curves, US Treasury Fiscal Data, NY Fed reference rates (SOFR/EFFR), BIS, and ECB.

### Tesouro Direto & ANBIMA Yield Curve `[BR]` · `no-auth` · `msperlin`

Historical daily buy/sell prices and yields for all Brazilian federal retail bonds (Selic/LFT, Prefixado/LTN & NTN-F, IPCA+/NTN-B, RendA+, Educa+) plus ANBIMA ETTJ yield curves.
- **Research Metadata:** Frequency: daily · History from: 2002 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Tesouro Nacional Open Data (free with attribution); ANBIMA public curves for reference/research.
- **Portal / Repo:** https://github.com/msperlin/GetTDData
- **R:** GetTDData (msperlin — https://github.com/msperlin/GetTDData · td_get2()) · rb3 (B3 DI1 futures & yield curves) · fixedincome
- **Python:** pyield
- **MCP:** tesourodireto-mcp (msperlin — https://github.com/msperlin/tesourodireto-mcp · uvx tesourodireto-mcp)
- **Gotchas:**
  - Brazilian fixed-income conventions use 252 business days/year (ANBIMA holiday calendar) and compound annual rates ((1 + r)^(du/252)).

### US Treasury Fiscal Data API & Yield Curves `[US]` · `no-auth`

Federal debt, average interest rates on Treasury securities, Treasury auctions, daily statements, and par/real yield curves.
- **Research Metadata:** Frequency: daily, monthly · History from: 1993 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — US federal government open data (Fiscal Data); public domain.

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
- **Research Metadata:** Frequency: daily · History from: 2018 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — Federal Reserve Bank of New York public reference rates; attribution recommended.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Latest 30 SOFR observations | `https://markets.newyorkfed.org/api/rates/secured/sofr/last/30.json` | — |

- **R:** httr2
- **Python:** requests
- **Gotchas:**
  - Clean JSON/CSV responses, no auth needed; dates in YYYY-MM-DD.

### BIS & ECB Statistical APIs `[GLOBAL]` `[EU]` · `no-auth`

BIS global central bank policy rates, credit-to-GDP gaps, debt securities, and effective FX; ECB Euro area AAA yield curves, €STR, and HICP.
- **Research Metadata:** Frequency: daily, monthly, quarterly · History from: 1960 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — BIS & ECB open statistics; free for research and redistribution with source attribution.

| Endpoint | URL | Notes |
| --- | --- | --- |
| BIS SDMX v2 API | `https://stats.bis.org/api/v2/data/dataflow/BIS/{flow}/...` | — |
| ECB Data API | `https://data-api.ecb.europa.eu/service/data/{flow}/{key}?format=csvdata` | — |

- **R:** rsdmx · ecb
- **Python:** sdmx1

### Open Bond Asset Pricing (OSBAP — Corporate Bonds & Factors) `[US]` · `no-auth`

Open academic repository of cleaned US corporate bond monthly panels, credit spreads, and long-short bond risk factors built from TRACE and Lehman-ICE data (Dickerson, Mueller & Robotti).
- **Research Metadata:** Frequency: monthly · History from: 1973 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Open academic corporate bond dataset (Dickerson, Mueller & Robotti); free for research with citation.
- **Portal / Repo:** https://openbondassetpricing.com/

| Endpoint | URL | Notes |
| --- | --- | --- |
| OSBAP Portal | `https://openbondassetpricing.com/` | — |
| Hugging Face Parquet Dataset | `https://huggingface.co/datasets/OpenBondAssetPricing/CorporateBonds` | — |

- **R:** arrow::read_parquet() · readr
- **Python:** pandas.read_parquet('hf://datasets/OpenBondAssetPricing/CorporateBonds/...') · polars · duckdb

### Federal Reserve Gürkaynak-Sack-Wright (GSW) Yield Curves `[US]` · `no-auth`

Daily Federal Reserve Board staff estimates of US Treasury Svensson-fitted zero-coupon yields, par yields, instantaneous forward rates, and TIPS real yields/breakevens back to June 1961.
- **Research Metadata:** Frequency: daily · History from: 1961 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — Federal Reserve Board staff dataset (FEDS 2006-28 & 2008-05); US federal public domain.
- **Portal / Repo:** https://www.federalreserve.gov/data/nominal-yield-curve.htm

| Endpoint | URL | Notes |
| --- | --- | --- |
| Nominal Zero-Coupon Yield Curve CSV (since 1961) | `https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv` | — |
| TIPS Real Yield Curve & Inflation Compensation CSV (since 1999) | `https://www.federalreserve.gov/data/yield-curve-tables/feds200805.csv` | — |
| TIPS Yield Curve Docs | `https://www.federalreserve.gov/data/tips-yield-curve-and-inflation-compensation.htm` | — |

- **R:** readr::read_csv()
- **Python:** pandas.read_csv()

### ANBIMA Data & Developers API (Brazil Corporate Bonds & IMA) `[BR]` · `freemium`

Official Brazilian capital-markets feed for corporate debentures (Debêntures+), CRI/CRA secondary market rates, Z-spreads, duration, VNA, IMA fixed-income indices, and RCVM 175 fund metadata (replacing legacy debentures.com.br).
- **Research Metadata:** Frequency: daily, snapshot · History from: 2005 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — ANBIMA proprietary feed terms; free for associates, licensed for third parties, no raw redistribution.
- **Auth / Rate Limit:** Public reference pages on data.anbima.com.br; REST feeds on developers.anbima.com.br are free for ANBIMA associates and paid/sandboxed for others.
- **Portal / Repo:** https://developers.anbima.com.br/

| Endpoint | URL | Notes |
| --- | --- | --- |
| ANBIMA Developers Portal | `https://developers.anbima.com.br/` | — |
| ANBIMA Data Portal | `https://data.anbima.com.br/` | — |
| Debêntures+ Secondary Market API | `https://api.anbima.com.br/feed/precos-indices/v1/debentures-mais/mercado-secundario?data={YYYY-MM-DD}` | — |

- **R:** httr2
- **Python:** requests · pandas

### Bank of Canada Valet API `[CA]` `[GLOBAL]` · `no-auth`

Clean, unauthenticated JSON/CSV REST API for Canadian sovereign bond yields, CORRA/policy rates, daily foreign exchange rates, and commodity price indices.
- **Research Metadata:** Frequency: daily, weekly, monthly, quarterly · History from: 1973 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Bank of Canada open data terms; free for commercial and research use with attribution.
- **Portal / Repo:** https://www.bankofcanada.ca/valet/docs

| Endpoint | URL | Notes |
| --- | --- | --- |
| USD/CAD FX Sample (JSON) | `https://www.bankofcanada.ca/valet/observations/FXUSDCAD/json?recent=5` | — |
| Series Observations Template | `https://www.bankofcanada.ca/valet/observations/{series_name}/json` | — |

- **R:** httr2 · jsonlite
- **Python:** requests · pandas

---

## 4. Macroeconomics, Inflation & Central Banks

BCB SGS/Olinda, FRED, IPEA, IBGE SIDRA, World Bank, IMF, OECD, and US BLS macroeconomic time series.

### BCB SGS & Olinda (Banco Central do Brasil) `[BR]` · `no-auth` · `msperlin`

18,000+ Brazilian monetary, inflation, credit, fiscal, FX (PTAX), and market-expectations (Focus survey) time series.
- **Research Metadata:** Frequency: daily, monthly, quarterly · History from: 1980 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Banco Central do Brasil Open Data; cite BCB (some third-party series carry source terms).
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
- **Research Metadata:** Frequency: daily, weekly, monthly, quarterly · History from: 1919 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `with-attribution` — Most US government series are public domain; third-party/copyrighted series on FRED restrict redistribution.
- **Auth / Rate Limit:** Zero-auth direct CSV download via fredgraph.csv; free API key needed only for official JSON search/metadata/ALFRED API.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Zero-Auth Direct CSV | `https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL` | Replace CPIAUCSL with any FRED series ID — no API key required |
| Official JSON API (free-key) | `https://api.stlouisfed.org/fred/series/observations?series_id={ID}&api_key={KEY}&file_type=json` | — |

- **Key Series IDs:** `GDP / GDPC1: Nominal & Real US GDP` · `CPIAUCSL / PCEPI: US CPI & PCE inflation` · `UNRATE / PAYEMS: Unemployment & Nonfarm Payrolls` · `FEDFUNDS / EFFR / SOFR: Policy & overnight rates` · `DGS2 / DGS10 / T10Y2Y: Treasury yields & 10Y-2Y spread` · `BAMLH0A0HYM2 / BAMLC0A0CM: US High-Yield & IG credit spreads (OAS)` · `VIXCLS / DTWEXBGS: VIX & Broad US Dollar Index`
- **R:** fredr · quantmod::getSymbols('CPIAUCSL', src = 'FRED') · tidyquant
- **Python:** fredapi · pandas_datareader.data.DataReader('CPIAUCSL', 'fred') · pandas.read_csv('https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL')
- **MCP:** Official FRED MCP Connector — https://mcp.stlouisfed.org (free FRED MCP account; docs: https://fredhelp.stlouisfed.org/fred/data/downloading-data/using-the-fred-mcp-connector/) · Community FRED MCP · EODHD / Alpha Vantage MCP

### IPEA Data & IBGE SIDRA `[BR]` · `no-auth`

IPEA macro/regional/EMBI+ series and IBGE official Brazilian census, GDP (Contas Nacionais), IPCA (t/1737), PNAD Contínua, and industrial output.
- **Research Metadata:** Frequency: monthly, quarterly, annual · History from: 1947 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Brazilian public statistics (IPEA / IBGE); free to use and redistribute with citation.

| Endpoint | URL | Notes |
| --- | --- | --- |
| IPEA OData v4 | `https://www.ipeadata.gov.br/api/odata4/ValoresSerie(SERCODIGO='PRECOS12_IPCA12')` | — |
| IBGE SIDRA API | `https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/last%2012` | — |

- **R:** ipeadatar · sidrar
- **Python:** ipeadatapy · sidrapy

### World Bank, IMF & OECD `[GLOBAL]` · `no-auth`

Cross-country GDP, inflation, trade, governance, poverty (World Bank WDI), balance of payments (IMF), and leading indicators (OECD).
- **Research Metadata:** Frequency: monthly, quarterly, annual · History from: 1960 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — World Bank CC BY 4.0; IMF & OECD open data terms require source attribution.

| Endpoint | URL | Notes |
| --- | --- | --- |
| World Bank REST v2 | `https://api.worldbank.org/v2/country/BRA;USA/indicator/NY.GDP.MKTP.CD?format=json&per_page=1000` | — |
| IMF SDMX JSON | `http://dataservices.imf.org/REST/SDMX_JSON.svc/` | — |
| OECD SDMX REST | `https://sdmx.oecd.org/public/rest/data/` | — |

- **R:** WDI · wbstats · imfr · OECD · rsdmx
- **Python:** wbgapi · sdmx1

### US Bureau of Labor Statistics (BLS) `[US]` · `free-key`

Official US CPI, PPI, employment, wages, and productivity series.
- **Research Metadata:** Frequency: monthly, quarterly, annual · History from: 1913 · Survivorship-bias-free: Yes
- **License:** `public-domain` · redistribution: `allowed` — US Bureau of Labor Statistics federal data; public domain.
- **Auth / Rate Limit:** v1 works no-auth with low limits; v2 free key raises daily cap and allows 20-year windows.

| Endpoint | URL | Notes |
| --- | --- | --- |
| BLS Public API v2 (POST) | `https://api.bls.gov/publicAPI/v2/timeseries/data/` | — |

- **R:** blsR
- **Python:** requests (POST JSON)

### DBnomics (Unified Global Economic Data Aggregator) `[GLOBAL]` `[US]` `[EU]` `[BR]` · `no-auth`

Free, open-source economic data aggregator exposing billions of official time series from 90+ national and international agencies (Eurostat, IMF, OECD, BIS, World Bank, ECB, national statistics offices) behind one uniform REST API.
- **Research Metadata:** Frequency: daily, weekly, monthly, quarterly, annual · History from: 1950 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Open-source aggregator (AGPLv3); underlying series retain their originating statistical agency's license.
- **Portal / Repo:** https://db.nomics.world/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Providers Directory JSON | `https://api.db.nomics.world/v22/providers` | — |
| Series Observations Template | `https://api.db.nomics.world/v22/series/{provider}/{dataset}/{series}?observations=1` | — |

- **R:** rdbnomics
- **Python:** dbnomics (pip install dbnomics) · requests

### Eurostat Statistical API (European Union) `[EU]` · `no-auth`

Official European Union statistical agency REST/SDMX API covering HICP inflation, national accounts/GDP, labor markets, government deficits/debt, and trade across EU and Euro Area member states.
- **Research Metadata:** Frequency: monthly, quarterly, annual · History from: 1960 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — European Commission CC BY 4.0 reuse policy; attribute Eurostat.
- **Portal / Repo:** https://ec.europa.eu/eurostat/web/main/data/database

| Endpoint | URL | Notes |
| --- | --- | --- |
| Dissemination API (Euro Area HICP Sample) | `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_manr?geo=EA&coicop=CP00&lastTimePeriod=1` | — |
| Dataset Template | `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset_code}` | — |

- **R:** eurostat · rsdmx
- **Python:** eurostat (pip install eurostat) · sdmx1 · requests

### US Bureau of Economic Analysis (BEA) API `[US]` · `free-key`

Official US national economic accounts REST API covering NIPA (GDP, PCE inflation, corporate profits), GDP-by-Industry, Regional income, Input-Output tables, and International Transactions (Balance of Payments).
- **Research Metadata:** Frequency: monthly, quarterly, annual · History from: 1929 · Survivorship-bias-free: Yes
- **License:** `public-domain` · redistribution: `allowed` — US Department of Commerce (BEA) federal data; public domain.
- **Portal / Repo:** https://apps.bea.gov/api/signup/

| Endpoint | URL | Notes |
| --- | --- | --- |
| BEA Web Service API | `https://apps.bea.gov/api/data/?UserID={KEY}&method=GetData&datasetname=NIPA&TableName=T10101&Frequency=Q&Year=2024&ResultFormat=JSON` | — |
| BEA API User Guide (PDF) | `https://apps.bea.gov/api/_pdf/bea_web_service_api_user_guide.pdf` | — |

- **R:** bea.R · httr2
- **Python:** pybea · requests

### Philadelphia Fed Real-Time Data Set (RTDSM) & SPF `[US]` · `no-auth`

True point-in-time vintage macroeconomic snapshots (GDP, CPI, unemployment as originally published on each historical date) plus quarterly Survey of Professional Forecasters expectations.
- **Research Metadata:** Frequency: monthly, quarterly · History from: 1965 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — Federal Reserve Bank of Philadelphia public research datasets; cite RTDSM/SPF.
- **Portal / Repo:** https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/real-time-data-set-for-macroeconomists

| Endpoint | URL | Notes |
| --- | --- | --- |
| Real-Time Data Set for Macroeconomists (RTDSM) | `https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/real-time-data-set-for-macroeconomists` | — |
| Survey of Professional Forecasters (SPF) | `https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/survey-of-professional-forecasters` | — |

- **R:** readxl · readr
- **Python:** pandas.read_excel() · pandas.read_csv()

### Tesouro Transparente — SICONFI API (Brazil Public Finance) `[BR]` · `no-auth`

Official Brazilian National Treasury REST API for federal, state, and municipal fiscal reports (RREO, RGF, DCA) and Matriz de Saldos Contábeis (MSC) accounting matrices.
- **Research Metadata:** Frequency: monthly, quarterly, annual · History from: 2015 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Brazilian National Treasury Open Data (Lei de Acesso à Informação); cite SICONFI.
- **Portal / Repo:** https://apidatalake.tesouro.gov.br/docs/siconfi/

| Endpoint | URL | Notes |
| --- | --- | --- |
| SICONFI Public Entities Directory (JSON) | `https://apidatalake.tesouro.gov.br/ords/siconfi/tt/entes` | — |
| Tesouro Transparente Portal | `https://www.tesourotransparente.gov.br/` | — |

- **R:** httr2 · jsonlite
- **Python:** requests · pandas

### Base dos Dados (Brazil Open Public Data Lake) `[BR]` · `no-auth`

Cleaned, standardized Brazilian open public data lake on BigQuery integrating IBGE, RAIS, CAGED, BCB, SICONFI, TSE electoral data, Receita Federal CNPJ, and socioeconomic panels with shared join keys.
- **Research Metadata:** Frequency: daily, monthly, quarterly, annual · History from: 1980 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Open public data lake (MIT/CC BY); cite Base dos Dados and the originating Brazilian agency.
- **Auth / Rate Limit:** Public Google BigQuery data lake; free Google Cloud project provides 1 TB/month of SQL queries via the R/Python SDK.
- **Portal / Repo:** https://basedosdados.org/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Base dos Dados Portal | `https://basedosdados.org/` | — |
| Python / R SDK (GitHub) | `https://github.com/basedosdados/sdk` | — |

- **R:** basedosdados
- **Python:** basedosdados (pip install basedosdados) · Google BigQuery

---

## 5. Funds, ETFs & FIIs (Real Estate Investment Trusts)

Brazilian investment funds (FI), real estate funds (FIIs), credit funds (FIDC), and US SEC 13F / N-PORT institutional holdings.

### CVM Investment Funds & FIIs `[BR]` · `no-auth` · `msperlin`

Daily NAV (VL_QUOTA), AUM, flows, and shareholder counts for Brazilian investment funds, monthly CDA portfolios, plus FII monthly/quarterly reports (book value VP, vacancy, receivables).
- **Research Metadata:** Frequency: daily, monthly · History from: 2005 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — CVM Open Data (Lei de Acesso à Informação); cite CVM.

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
- **Research Metadata:** Frequency: quarterly · History from: 2013 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — US federal government public filings (SEC EDGAR); freely redistributable.

| Endpoint | URL | Notes |
| --- | --- | --- |
| SEC Markets Data Sets | `https://www.sec.gov/data-research/sec-markets-data/` | Quarterly bulk TSV zips for Form 13F and Form N-PORT |

- **R:** httr2
- **Python:** edgartools (Company('BRK-A').get_filings(form='13F-HR'))
- **MCP:** sec-edgar-mcp
- **Gotchas:**
  - 13F filings have up to a 45-day reporting lag and only cover long US exchange-traded equities/options (no shorts or non-US stocks).

### US Treasury OFR API (Hedge Fund Monitor, Repo/MMFs & FSI) `[US]` `[GLOBAL]` · `no-auth`

Unauthenticated US Treasury Office of Financial Research REST API providing aggregate hedge fund leverage/exposures (SEC Form PF), tri-party/sponsored repo and money market fund monitors, and the daily Financial Stress Index.
- **Research Metadata:** Frequency: daily, monthly, quarterly · History from: 2000 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — US Treasury Office of Financial Research public data; public domain.
- **Portal / Repo:** https://www.financialresearch.gov/data/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Hedge Fund Monitor Mnemonics (SEC Form PF) | `https://data.financialresearch.gov/hf/v1/metadata/mnemonics` | — |
| Short-Term Funding Monitor Mnemonics (Repo & MMFs) | `https://data.financialresearch.gov/v1/metadata/mnemonics` | — |
| OFR Financial Stress Index (FSI) | `https://www.financialresearch.gov/financial-stress-index/` | — |

- **R:** httr2 · jsonlite
- **Python:** requests · pandas

### SEC Form ADV & IAPD Bulk Data (Investment Advisers & Private Funds) `[US]` · `no-auth`

Official SEC bulk data covering Registered Investment Advisers (RIAs) and Exempt Reporting Advisers (ERAs), including regulatory AUM, client types, private funds managed, custody, and disciplinary disclosures.
- **Research Metadata:** Frequency: annual, event-driven, snapshot · History from: 2001 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — US federal government SEC filings (Form ADV / IAPD); public domain.
- **Portal / Repo:** https://adviserinfo.sec.gov/

| Endpoint | URL | Notes |
| --- | --- | --- |
| SEC IAPD Portal | `https://adviserinfo.sec.gov/` | — |
| SEC Investment Advisers & ERAs Bulk Data | `https://www.sec.gov/data-research/sec-markets-data/information-about-registered-investment-advisers-exempt-reporting-advisers` | — |

- **R:** readr · xml2 · httr2
- **Python:** pandas · requests

### Federal Reserve Financial Accounts (Z.1 Flow of Funds) `[US]` · `no-auth`

Quarterly Flow of Funds balance sheets and net flows for US mutual funds, ETFs, pension funds, insurers, banks, households, and nonfinancial corporations back to 1945.
- **Research Metadata:** Frequency: quarterly · History from: 1945 · Survivorship-bias-free: Yes
- **License:** `public-domain` · redistribution: `allowed` — Federal Reserve Board statistical release (Z.1); public domain.
- **Portal / Repo:** https://www.federalreserve.gov/releases/z1/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Z.1 Quarterly Release & Bulk CSVs | `https://www.federalreserve.gov/releases/z1/` | — |
| Federal Reserve Data Download Program (Z.1) | `https://www.federalreserve.gov/datadownload/Choose.aspx?rel=Z1` | — |

- **R:** readr · fredr
- **Python:** pandas.read_csv() · fredapi

### FTSE Nareit U.S. REIT Historical Returns & Yields `[US]` · `no-auth`

Historical US REIT index total returns, price returns, and dividend yields by property sector (equity, mortgage, residential, industrial, data centers, retail) back to 1972 (US counterpart to Brazilian FIIs).
- **Research Metadata:** Frequency: daily, monthly, annual · History from: 1972 · Survivorship-bias-free: Yes
- **License:** `personal-non-commercial` · redistribution: `no-redistribution` — Public reference downloads for research; commercial redistribution requires FTSE Russell / Nareit license.
- **Portal / Repo:** https://www.reit.com/data-research/reit-indexes/ftse-nareit-us-real-estate-index-historical-values-returns

| Endpoint | URL | Notes |
| --- | --- | --- |
| FTSE Nareit Historical Values & Returns | `https://www.reit.com/data-research/reit-indexes/ftse-nareit-us-real-estate-index-historical-values-returns` | — |

- **R:** readxl
- **Python:** pandas.read_excel()

### ICI Mutual Fund & ETF Flows (Open Archives & FRED Mirrors) `[US]` · `no-auth`

Industry-wide US mutual fund and ETF net new cash flows and asset class breakdowns (equity, bond, hybrid, money market) via open CSV archives and FRED mirrors (supplemented by official ICI weekly/monthly releases on ici.org/research/stats).
- **Research Metadata:** Frequency: weekly, monthly · History from: 2007 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Open historical archives (ODC-PDDL/CC BY) and FRED mirrors; attribute Investment Company Institute (ICI).
- **Auth / Rate Limit:** Open historical CSV archive on GitHub and FRED mirrors require no auth; official ici.org web tables may block non-browser HTTP clients.
- **Portal / Repo:** https://github.com/datasets/investor-flow-of-funds-us

| Endpoint | URL | Notes |
| --- | --- | --- |
| Frictionless Open CSV Archive (GitHub) | `https://github.com/datasets/investor-flow-of-funds-us` | — |
| FRED Mutual Fund / ETF Balance Series | `https://fred.stlouisfed.org/categories/32255` | — |

- **R:** readr::read_csv() · fredr
- **Python:** pandas.read_csv() · fredapi

### PREVIC Open Data (Brazil Closed Pension Funds / EFPCs) `[BR]` · `no-auth`

Official Brazilian closed complementary pension fund (EFPC) open datasets covering plan assets, investment allocations, actuarial solvency, participants, and sponsor statistics.
- **Research Metadata:** Frequency: monthly, quarterly, annual · History from: 2010 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Brazilian Open Government Data (dados.gov.br); cite PREVIC.
- **Portal / Repo:** https://dados.gov.br/dados/organizacoes/visualizar/superintendencia-nacional-de-previdencia-complementar-previc

| Endpoint | URL | Notes |
| --- | --- | --- |
| PREVIC Open Datasets (dados.gov.br) | `https://dados.gov.br/dados/organizacoes/visualizar/superintendencia-nacional-de-previdencia-complementar-previc` | — |
| PREVIC Institutional Portal | `https://www.gov.br/previc/pt-br` | — |

- **R:** readr · httr2
- **Python:** pandas · duckdb

---

## 6. Derivatives, Options & Commodities

CBOE volatility indices, CFTC Commitments of Traders, B3 futures, US options chains, World Bank Pink Sheet, and EIA energy data.

### CBOE Volatility & Indices (VIX, SKEW, VVIX) `[US]` · `no-auth`

Direct historical CSV downloads for VIX, VVIX, SKEW, and put/call ratios.
- **Research Metadata:** Frequency: daily · History from: 1990 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `personal-non-commercial` · redistribution: `no-redistribution` — Public historical CSVs for personal/academic research; commercial redistribution requires Cboe license.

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
- **Research Metadata:** Frequency: weekly · History from: 1986 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — US federal agency (CFTC) public reports; public domain.

| Endpoint | URL | Notes |
| --- | --- | --- |
| CFTC Socrata API | `https://publicreporting.cftc.gov/resource/` | — |

- **R:** httr2
- **Python:** cot_reports · requests
- **Gotchas:**
  - Released Fridays at 3:30 PM ET reflecting Tuesday's open interest.

### B3 Futures & Derivatives `[BR]` · `no-auth`

Daily settlement prices for DI1 (interest rates), DOL/WDO (USD/BRL), IND/WIN (Ibovespa), and agricultural commodities (BGI, CCM, ICF).
- **Research Metadata:** Frequency: daily · History from: 1994 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `personal-non-commercial` · redistribution: `no-redistribution` — B3 public derivatives files for personal/academic analysis; redistribution requires B3 license.
- **R:** rb3::futures_get() (https://github.com/wilsonfreitas/rb3)
- **Python:** pyield

### Commodities: World Bank Pink Sheet & US EIA `[GLOBAL]` `[US]` · `no-auth`

Monthly global commodity prices (energy, metals, agriculture) from World Bank plus granular US energy data from EIA.
- **Research Metadata:** Frequency: daily, weekly, monthly · History from: 1960 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — World Bank CC BY 4.0 & US EIA public domain; attribute source.
- **Auth / Rate Limit:** World Bank Pink Sheet is no-auth; EIA API v2 requires a free API key.

| Endpoint | URL | Notes |
| --- | --- | --- |
| World Bank Commodity Markets | `https://www.worldbank.org/en/research/commodity-markets` | — |
| EIA Open Data API v2 (free-key) | `https://api.eia.gov/v2/` | — |

- **R:** readxl · eia
- **Python:** pandas.read_excel() · requests
- **Gotchas:**
  - For quick oil/natgas series without an EIA key, use FRED (DCOILWTICO, DCOILBRENTEU, DHHNGSP).

### USDA NASS Quick Stats API (Agricultural Commodities) `[US]` `[GLOBAL]` · `free-key`

Official US Department of Agriculture database of crop production, planted/harvested acreage, crop progress, livestock inventories, and farm prices received (corn, soybeans, wheat, cattle) back to 1866.
- **Research Metadata:** Frequency: weekly, monthly, annual · History from: 1866 · Survivorship-bias-free: Yes
- **License:** `public-domain` · redistribution: `allowed` — US Department of Agriculture (USDA) federal data; public domain.
- **Auth / Rate Limit:** Free instant API key from USDA NASS; note nass.usda.gov HTML pages may block bare bot User-Agents.
- **Portal / Repo:** https://catalog.data.gov/dataset/quick-stats-agricultural-database-api

| Endpoint | URL | Notes |
| --- | --- | --- |
| Quick Stats REST API | `https://quickstats.nass.usda.gov/api/api_GET/?key={KEY}&commodity_desc=CORN&year=2024&format=JSON` | — |
| rOpenSci rnassqs Documentation | `https://docs.ropensci.org/rnassqs/` | — |

- **R:** rnassqs (rOpenSci)
- **Python:** requests · pandas

### FAO Food Price Index `[GLOBAL]` · `no-auth`

Monthly UN Food and Agriculture Organization global price indices for a basket of internationally traded food commodities (cereals, vegetable oils, dairy, meat, and sugar) since 1990.
- **Research Metadata:** Frequency: monthly, annual · History from: 1990 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — FAO open statistics (CC BY 4.0); cite UN Food and Agriculture Organization.
- **Portal / Repo:** https://www.fao.org/worldfoodsituation/foodpricesindex/en/

| Endpoint | URL | Notes |
| --- | --- | --- |
| FAO Food Price Index Portal (Monthly CSV/XLS) | `https://www.fao.org/worldfoodsituation/foodpricesindex/en/` | — |

- **R:** readr::read_csv() · readxl
- **Python:** pandas.read_csv() · pandas.read_excel()

### Brazil Energy Open Data (CCEE PLD, ONS & ANP) `[BR]` · `no-auth`

Official Brazilian electricity and hydrocarbons open data: hourly/daily PLD spot electricity prices (CCEE), hydroelectric reservoir levels, load and generation (ONS), and oil/gas production and retail fuel prices (ANP).
- **Research Metadata:** Frequency: intraday, daily, weekly, monthly · History from: 2000 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Brazilian public open data (CCEE, ONS, ANP); cite originating agency.
- **Portal / Repo:** https://dadosabertos.ccee.org.br/

| Endpoint | URL | Notes |
| --- | --- | --- |
| CCEE Open Data CKAN API (Hourly/Daily PLD) | `https://dadosabertos.ccee.org.br/api/3/action/package_list` | — |
| ONS Open Data CKAN API (Hydro Reservoirs & Generation) | `https://dados.ons.org.br/api/3/action/package_list` | — |
| ANP Open Data (Oil, Gas & Fuel Prices) | `https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos` | — |

- **R:** httr2 · readr
- **Python:** requests · pandas · duckdb

### ENTSO-E Transparency Platform API (European Power Markets) `[EU]` · `free-key`

Official pan-European electricity market transparency API covering day-ahead power prices, actual/forecast load, wind/solar/thermal generation, outages, and cross-border flows across European TSOs.
- **Research Metadata:** Frequency: intraday, daily · History from: 2015 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — EU Regulation 543/2013 open transparency data; cite ENTSO-E.
- **Auth / Rate Limit:** Free security token via ENTSO-E Transparency Platform account settings.
- **Portal / Repo:** https://transparency.entsoe.eu/

| Endpoint | URL | Notes |
| --- | --- | --- |
| ENTSO-E RESTful Web API | `https://web-api.tp.entsoe.eu/api?securityToken={TOKEN}&documentType=A44&in_Domain={EIC}&out_Domain={EIC}&periodStart={YYYYMMDDHHMM}&periodEnd={YYYYMMDDHHMM}` | — |
| API Documentation (Postman) | `https://documenter.getpostman.com/view/7009892/2s93JtP3F6` | — |
| Python Client (entsoe-py) | `https://pypi.org/project/entsoe-py/` | — |

- **R:** httr2 · xml2
- **Python:** entsoe-py (pip install entsoe-py) · requests

---

## 7. Academic & Empirical Finance Datasets

Asset pricing factor libraries, equity anomalies, long-run CAPE/valuation datasets, and Brazilian academic data.

### Kenneth R. French Data Library `[US]` `[GLOBAL]` · `no-auth`

Fama-French 3/5 factors, Momentum, and Industry Portfolios for US, Developed, and Emerging markets.
- **Research Metadata:** Frequency: daily, monthly, annual · History from: 1926 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Freely available for academic and research use; cite Fama & French.
- **Portal / Repo:** https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
- **R:** frenchdata
- **Python:** pandas_datareader.data.DataReader('F-F_Research_Data_5_Factors_2x3', 'famafrench') · getfactormodels
- **Gotchas:**
  - Returns are in percentage points (1.25 means 1.25%, not 0.0125) and missing values are coded as -99.99 or -999. Divide by 100 and replace -99.99 with NA/NaN.

### NEFIN — USP (Brazilian Factor Library) `[BR]` · `no-auth`

Standard academic source for Brazilian asset pricing factors: Market (Rm-Rf), SMB, HML, WML, IML (illiquidity), and Risk-Free.
- **Research Metadata:** Frequency: daily, weekly, monthly · History from: 2001 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Freely available for academic and research use; cite NEFIN-USP.
- **Portal / Repo:** https://nefin.com.br/data/risk_factors.html
- **R:** read.csv()
- **Python:** pandas.read_csv()

### AQR Data Sets `[GLOBAL]` · `no-auth`

Betting Against Beta (BAB), Quality Minus Junk (QMJ), Time-Series Momentum (TSMOM), and Value & Momentum Everywhere (VME).
- **Research Metadata:** Frequency: monthly · History from: 1926 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Free for research/educational use per AQR terms; cite original papers.
- **Portal / Repo:** https://www.aqr.com/Insights/Datasets
- **R:** readxl
- **Python:** pandas.read_excel()

### Open Source Asset Pricing (Chen & Zimmermann) `[US]` · `no-auth`

Free, reproducible library of 200+ published cross-sectional US equity anomalies.
- **Research Metadata:** Frequency: monthly · History from: 1926 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Open-source academic dataset (CC-BY / MIT code); cite Chen & Zimmermann (2022).
- **Portal / Repo:** https://www.openassetpricing.com/
- **R:** openassetpricing
- **Python:** openassetpricing

### Global Factor Data (JKP Factors — Jensen, Kelly & Pedersen) `[GLOBAL]` `[US]` `[BR]` · `no-auth`

153 global asset pricing factors clustered into 13 themes across 93 countries (including US and Brazil), with daily and monthly returns in CSV and Parquet.
- **Coverage:** 93 countries, 153 firm-level characteristics/factors, 13 economic themes, characteristic-managed portfolios, and industry returns (Jensen, Kelly & Pedersen, JF 2023).
- **Research Metadata:** Frequency: daily, monthly · History from: 1926 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Open academic dataset (jkpfactors.com); cite Jensen, Kelly & Pedersen (2023).
- **Portal / Repo:** https://jkpfactors.com/

| Endpoint | URL | Notes |
| --- | --- | --- |
| JKP Factors Data Portal | `https://jkpfactors.com/` | Download daily/monthly factor, theme, and portfolio returns as CSV (ZIP) or Parquet. |
| Open-Source Pipeline (GitHub) | `https://github.com/bkelly-lab/jkp-data` | Python/Polars/DuckDB codebase to replicate stock-level characteristics from WRDS (CRSP/Compustat). |

- **R:** arrow::read_parquet() · read.csv()
- **Python:** pandas.read_parquet() · polars.read_parquet() · duckdb
- **Gotchas:**
  - Pre-computed factor, theme, and portfolio returns are free to download from jkpfactors.com without authentication, but regenerating raw stock-level characteristics locally via bkelly-lab/jkp-data requires a WRDS (CRSP/Compustat) subscription.
  - Factor returns are available under multiple weighting schemes (capped value-weighted, value-weighted, equal-weighted); check the weighting column before comparing with Fama-French.

### Robert Shiller, Aswath Damodaran & Welch-Goyal `[GLOBAL]` `[US]` · `no-auth`

Shiller CAPE/S&P 500 back to 1871; Damodaran ERP, Country Risk Premiums, and sector betas; Welch & Goyal equity premium predictors.
- **Research Metadata:** Frequency: monthly, annual · History from: 1871 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Author-published academic datasets; free for research with proper citation.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Robert Shiller Data | `https://shillerdata.com/` | — |
| Aswath Damodaran Datasets | `https://pages.stern.nyu.edu/~adamodar/` | — |
| Welch & Goyal Predictors | `https://sites.google.com/view/agoyal145` | — |

- **R:** readxl
- **Python:** pandas.read_excel()

### Hou-Xue-Zhang global-q Data Library (q-Factor & q5 Models) `[US]` · `no-auth`

Official factor returns (MKT, ME, I/A, ROE, EG) and anomaly testing portfolios for the Hou-Xue-Zhang q-factor (2015) and q5 (2021) investment CAPM models at daily, weekly, monthly, quarterly, and annual frequencies.
- **Research Metadata:** Frequency: daily, weekly, monthly, quarterly, annual · History from: 1967 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Freely available for academic and research use; cite Hou, Xue & Zhang (2015, 2021).
- **Portal / Repo:** https://global-q.org/factors.html

| Endpoint | URL | Notes |
| --- | --- | --- |
| q-Factors & Testing Portfolios (CSV) | `https://global-q.org/factors.html` | — |

- **R:** readr::read_csv()
- **Python:** pandas.read_csv()

### Economic Policy Uncertainty (EPU) & Geopolitical Risk (GPR) `[GLOBAL]` `[US]` `[EU]` `[BR]` · `no-auth`

News-based Global and country-level Economic Policy Uncertainty (EPU, including US, Brazil, EU, China), Trade/Monetary Policy Uncertainty, and Caldara-Iacoviello Geopolitical Risk (GPR threats & acts) indices back to 1900.
- **Research Metadata:** Frequency: daily, monthly · History from: 1900 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Free for research with citation to Baker, Bloom & Davis (2016) and Caldara & Iacoviello (2022).
- **Portal / Repo:** https://www.policyuncertainty.com/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Economic Policy Uncertainty (Baker, Bloom & Davis) | `https://www.policyuncertainty.com/all_country_data.html` | — |
| Geopolitical Risk Index (Caldara & Iacoviello) | `https://www.matteoiacoviello.com/gpr.htm` | — |

- **R:** readxl · readr
- **Python:** pandas.read_excel() · pandas.read_csv()

### Loughran-McDonald SRAF (Financial Sentiment & 10-X Summaries) `[US]` · `no-auth`

University of Notre Dame Software Repository for Accounting and Finance (SRAF): the benchmark financial sentiment word lists (negative, positive, uncertainty, litigious, constraining), 10-X filing summaries, and readability/complexity datasets.
- **Research Metadata:** Frequency: annual, snapshot · History from: 1994 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Free for academic/research use; cite Loughran & McDonald (2011).
- **Portal / Repo:** https://sraf.nd.edu/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Loughran-McDonald Master Dictionary | `https://sraf.nd.edu/loughranmcdonald-master-dictionary/` | — |

- **R:** readr::read_csv() · tidytext
- **Python:** pandas.read_csv()

### Jordà-Schularick-Taylor (JST) Macrohistory Database `[GLOBAL]` `[US]` `[EU]` · `no-auth`

Long-run annual macro-financial panel across 18 advanced economies since 1870, combining total returns on equities, housing, government bonds, and bills ("The Rate of Return on Everything") with bank credit, money, and GDP.
- **Research Metadata:** Frequency: annual · History from: 1870 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Open academic macrohistory dataset (CC BY-NC-SA / research citation); cite Jordà, Schularick & Taylor.
- **Portal / Repo:** https://www.macrohistory.net/database/

| Endpoint | URL | Notes |
| --- | --- | --- |
| JST Macrohistory Data Downloads (CSV/XLS/Stata) | `https://www.macrohistory.net/data/` | — |

- **R:** readxl · readr
- **Python:** pandas.read_excel() · pandas.read_csv()

### Hoberg-Phillips Data Library (TNIC Industry Classifications) `[US]` · `no-auth`

Dynamic Text-Based Network Industry Classifications (TNIC), product-market similarity scores, fluidity, and vertical relatedness metrics constructed from SEC 10-K business descriptions (keyed by GVKEY/year).
- **Research Metadata:** Frequency: annual · History from: 1988 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Free for academic research; cite Hoberg & Phillips (2010, 2016).
- **Portal / Repo:** https://hobergphillips.tuck.dartmouth.edu/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Hoberg-Phillips Data Portal (TNIC & Product Fluidity) | `https://hobergphillips.tuck.dartmouth.edu/` | — |

- **R:** readr::read_tsv()
- **Python:** pandas.read_csv(..., sep='\t')

### Jay Ritter IPO Data (University of Florida) `[US]` · `no-auth`

Definitive academic US IPO database covering IPO volume, first-day underpricing, founding dates/firm age, VC and buyout backing, dual-class shares, SPACs, and 3-to-5-year post-IPO returns since 1975.
- **Research Metadata:** Frequency: annual, event-driven · History from: 1975 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Freely available academic datasets hosted at University of Florida; cite Jay R. Ritter.
- **Portal / Repo:** https://site.warrington.ufl.edu/ritter/ipo-data/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Jay Ritter IPO Datasets (Excel) | `https://site.warrington.ufl.edu/ritter/ipo-data/` | — |

- **R:** readxl
- **Python:** pandas.read_excel()

### NYU V-Lab (SRISK) & He-Kelly-Manela Intermediary Capital `[GLOBAL]` `[US]` `[EU]` `[BR]` · `no-auth`

Global bank and financial-institution systemic risk capital shortfalls (NYU Stern V-Lab SRISK) paired with the He-Kelly-Manela primary-dealer Intermediary Capital Ratio and risk factor across asset classes.
- **Research Metadata:** Frequency: daily, monthly, quarterly · History from: 1970 · Survivorship-bias-free: Yes
- **License:** `academic-research` · redistribution: `with-attribution` — Academic research datasets; cite NYU Stern V-Lab (Brownlees & Engle) and He, Kelly & Manela (2017).
- **Portal / Repo:** https://vlab.stern.nyu.edu/srisk

| Endpoint | URL | Notes |
| --- | --- | --- |
| NYU V-Lab Systemic Risk (SRISK) | `https://vlab.stern.nyu.edu/srisk` | — |
| He-Kelly-Manela Intermediary Capital Risk Factor | `https://asaf.manela.org/papers/hkm/intermediarycapitalrisk/` | — |

- **R:** readr::read_csv()
- **Python:** pandas.read_csv()

---

## 8. Crypto & Digital Assets

Spot/futures crypto OHLCV archives, DeFi TVL & yields, on-chain metrics, and unified exchange wrappers.

### Binance Public REST & Vision Bulk Archives `[GLOBAL]` · `no-auth`

Deep historical spot & futures klines and trades via bulk daily/monthly zip archives (data.binance.vision) and live REST API.
- **Research Metadata:** Frequency: tick, intraday, daily · History from: 2017 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `personal-non-commercial` · redistribution: `no-redistribution` — Public historical market data for research/backtesting; subject to Binance ToS.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Bulk Historical Archives | `https://data.binance.vision/` | Avoids live API rate limits and geo-blocks on api.binance.com |
| Live Klines REST | `https://api.binance.com/api/v3/klines` | — |

- **R:** httr2
- **Python:** ccxt · requests

### DeFiLlama API `[GLOBAL]` · `no-auth`

Protocol TVL, chain TVL, stablecoin supply, DEX volumes, protocol fees/revenue, and DeFi yields.
- **Research Metadata:** Frequency: daily · History from: 2020 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Open DeFi analytics API (free tier); attribute DeFiLlama.

| Endpoint | URL | Notes |
| --- | --- | --- |
| Protocols / TVL API | `https://api.llama.fi/protocols` | — |
| Yields API | `https://yields.llama.fi/` | — |
| Coins Prices API | `https://coins.llama.fi/` | — |

- **R:** httr2
- **Python:** requests

### CoinMetrics Community & CoinGecko `[GLOBAL]` · `no-auth`

Daily on-chain metrics (active addresses, hash rate, MVRV, realized cap) from CoinMetrics and broad token prices/market cap from CoinGecko.
- **Research Metadata:** Frequency: daily · History from: 2013 · Survivorship-bias-free: No
- **License:** `personal-non-commercial` · redistribution: `no-redistribution` — Community/free tiers for personal & research use; commercial redistribution requires paid plan.
- **Auth / Rate Limit:** CoinMetrics Community is no-auth; CoinGecko Demo API requires a free API key.

| Endpoint | URL | Notes |
| --- | --- | --- |
| CoinMetrics Community v4 - asset metrics | `https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=PriceUSD&frequency=1d` | — |
| CoinGecko API v3 (free-key) | `https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&per_page=5` | — |

- **R:** httr2 · geckor
- **Python:** coinmetrics-api-client · pycoingecko

### Feel.cash Tokenized Stock Quotes `[GLOBAL]` · `no-auth`

Indicative onchain buy and sell quotes per share for tokenized US equities across multiple issuers, blockchains, and order sizes ($1,000, $10,000, and $100,000), enabling cross-issuer pricing and liquidity/slippage comparisons.
- **Coverage:** Up to 6 tokenized-stock issuers across multiple chains; liquid markets refresh every ~5 minutes (less liquid every 15–60 minutes). Methodology page also includes a historical sample of hourly comparisons for 11 companies (Nov 30 – Dec 24, 2026).
- **Research Metadata:** Frequency: intraday, snapshot · History from: 2026 · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Public read-only snapshot API and historical sample; cite the Feel.cash tokenized stock prices page with observation time and order size.
- **Auth / Rate Limit:** Zero-auth public CSV snapshot, OpenAPI spec, and Streamable HTTP MCP server.
- **Portal / Repo:** https://feel.cash/tokenized-stock-prices/methodology

| Endpoint | URL | Notes |
| --- | --- | --- |
| Current Snapshot Quotes (CSV) | `https://api.feel.cash/v1/stocks/quotes.csv` | Indicative buy/sell prices per share at $1k, $10k, and $100k order sizes by issuer, chain, and contract address |
| OpenAPI Spec | `https://api.feel.cash/v1/stocks/openapi.json` | Machine-readable schema for public tokenized-stock endpoints |
| MCP Server (Streamable HTTP) | `https://api.feel.cash/mcp` | Read-only MCP over HTTP, zero auth |

- **Key Series IDs:** `Indicative onchain buy/sell price per share at $1,000, $10,000, and $100,000 order sizes` · `Spread vs. reference share price (vs_share_price_percent) and implied execution cost (cost_percent)` · `Token liquidity (liquidity_usd) and 24h volume (volume_24h_usd) by issuer and chain`
- **R:** read.csv() / readr (direct CSV snapshot) · httr2
- **Python:** pandas.read_csv() / csv · requests
- **MCP:** Feel.cash MCP — https://api.feel.cash/mcp (Streamable HTTP)
- **Gotchas:**
  - Identify tokens uniquely by chain and contract address (not symbol alone); filter for status == 'ok' and preserve missing prices.
  - Quotes are indicative (no execution data), exclude network/app fees, and different issuers can be observed minutes apart—check quoted_at on each row.
  - For custom order sizes, check returned sizeUsd, asOf, and source (amounts are rounded to two significant figures; source == 'board' indicates a stored quote).

### Deribit Public API (Crypto Options, Greeks & DVOL) `[GLOBAL]` · `no-auth`

Unauthenticated JSON-RPC REST and WebSocket API for the dominant crypto options exchange, offering full BTC/ETH options chains, implied volatility surfaces, Greeks, perpetual funding, and the DVOL index.
- **Research Metadata:** Frequency: tick, intraday, daily · History from: 2016 · Survivorship-bias-free: No · Point-in-time: Yes
- **License:** `personal-non-commercial` · redistribution: `no-redistribution` — Public market API for personal/research use; commercial redistribution requires Deribit agreement.
- **Portal / Repo:** https://docs.deribit.com/

| Endpoint | URL | Notes |
| --- | --- | --- |
| BTC Index Price Sample (JSON-RPC REST) | `https://www.deribit.com/api/v2/public/get_index_price?index_name=btc_usd` | — |
| Options Book Summary Template | `https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency={BTC|ETH}&kind=option` | — |

- **R:** httr2 · jsonlite
- **Python:** requests · ccxt

### Hyperliquid Public Info API (On-Chain Perpetuals & Funding) `[GLOBAL]` · `no-auth`

Zero-auth public JSON API for on-chain Layer-1 perpetual futures and spot order books, historical funding rates, open interest, liquidations, and candlestick OHLCV data.
- **Research Metadata:** Frequency: tick, intraday, daily · History from: 2023 · Survivorship-bias-free: No · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Public on-chain L1 exchange data; attribute Hyperliquid.
- **Portal / Repo:** https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api

| Endpoint | URL | Notes |
| --- | --- | --- |
| Public Info Endpoint (POST JSON) | `https://api.hyperliquid.xyz/info` | — |
| Official Python SDK (GitHub) | `https://github.com/hyperliquid-dex/hyperliquid-python-sdk` | — |

- **R:** httr2
- **Python:** hyperliquid-python-sdk · requests · ccxt

### Dune Analytics API & MCP (Multi-Chain SQL Analytics) `[GLOBAL]` · `freemium`

SQL-queryable decoded blockchain tables across Ethereum, Solana, Bitcoin, and L2s (DEX volumes, stablecoins, tokenized RWAs, protocol cash flows) accessible via REST API, CSV export, and MCP wrappers.
- **Research Metadata:** Frequency: intraday, daily · History from: 2015 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Freemium API credits; commercial redistribution follows Dune Terms of Service.
- **Portal / Repo:** https://docs.dune.com/api-reference/overview/introduction

| Endpoint | URL | Notes |
| --- | --- | --- |
| Query Results REST v1 | `https://api.dune.com/api/v1/query/{query_id}/results` | — |
| Official Python Client (PyPI) | `https://pypi.org/project/dune-client/` | — |

- **R:** httr2
- **Python:** dune-client (pip install dune-client) · requests
- **MCP:** Community Dune Analytics MCP (dune-analytics-mcp)

---

## 9. Reference Identifiers & Alternative Data

Entity identifier crosswalks (OpenFIGI, GLEIF LEI), global news/sentiment (GDELT), and paid/freemium APIs for earnings call transcripts, audio, NLP sentiment, ESG, and order-book alternative data.

### Entity Identifier Crosswalk (Ticker, CIK, ISIN, FIGI, LEI, CNPJ, CVM) `[GLOBAL]` `[US]` `[BR]` · `no-auth`

Free public lookup tables and APIs to map between US, Brazilian, and global security/entity identifiers (Ticker, CIK, ISIN, CUSIP, SEDOL, FIGI, LEI, CNPJ, CD_CVM) when merging multi-source financial panels.
- **Coverage:** US equities/funds (SEC), Global instruments & legal entities (OpenFIGI, GLEIF), and Brazilian public/private companies (CVM FCA/CAD, Receita Federal).
- **Research Metadata:** Frequency: snapshot · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Combines public-domain SEC/CVM/RFB registries with open-data bridges; check each source.
- **Auth / Rate Limit:** All crosswalk endpoints are free and public; SEC company_tickers.json requires a User-Agent email header.

| Endpoint | URL | Notes |
| --- | --- | --- |
| US Ticker <-> CIK | `https://www.sec.gov/files/company_tickers.json` | Also company_tickers_exchange.json for primary exchange mapping |
| ISIN / CUSIP / SEDOL / Ticker <-> FIGI | `https://api.openfigi.com/v3/mapping` | POST with JSON body [{"idType":"ID_ISIN","idValue":"US0378331005"}] |
| Company Name / BIC / ISIN <-> LEI (+ Corporate Tree) | `https://api.gleif.org/api/v1/lei-records?filter[fulltext]=Apple` | Returns LEI record and parent/child ownership hierarchy |
| Brazil Ticker (B3) <-> CNPJ <-> CVM Code (CD_CVM) | `https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/FCA/DADOS/` | Combine fca_cia_aberta_valor_mobiliario_{YYYY}.csv + cad_cia_aberta.csv (or cvm-mcp / GetDFPData2) |
| Brazil CNPJ <-> Partners / CNAE / Address | `https://github.com/msperlin/rfbpy` | Receita Federal Open Data (QSA, Estabelecimentos, Empresas) via rfbpy |

- **R:** httr2 · GetDFPData2 (msperlin)
- **Python:** requests · rfbpy (msperlin)
- **MCP:** cvm-mcp (msperlin)
- **Gotchas:**
  - Never join multi-year financial datasets on ticker symbols or company names alone — tickers change and get reused after mergers or delistings.

### OpenFIGI API `[GLOBAL]` · `no-auth`

Map ISIN, CUSIP, SEDOL, and tickers to OpenFIGI permanent instrument identifiers.
- **Research Metadata:** Frequency: snapshot · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Open identifier standard by Bloomberg (Apache/MIT-style terms); free to use and redistribute.
- **Auth / Rate Limit:** No-auth allows 10 jobs/request (25 req/min); free X-OPENFIGI-APIKEY raises to 100 jobs/request (250 req/min).

| Endpoint | URL | Notes |
| --- | --- | --- |
| Mapping Endpoint (POST) | `https://api.openfigi.com/v3/mapping` | — |

- **R:** httr2
- **Python:** requests

### GLEIF LEI API `[GLOBAL]` · `no-auth`

Global Legal Entity Identifier (LEI) records with parent/child corporate hierarchy, BIC, and ISIN links.
- **Research Metadata:** Frequency: daily, snapshot · History from: 2012 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — GLEIF LEI data is published under CC0 1.0 (public domain); unrestricted redistribution.

| Endpoint | URL | Notes |
| --- | --- | --- |
| LEI Records Search | `https://api.gleif.org/api/v1/lei-records?filter[fulltext]=Apple` | — |

- **R:** httr2
- **Python:** requests

### GDELT Project (Global News & Tone) `[GLOBAL]` · `no-auth`

Global news events, article search, and tone/sentiment metrics updated every 15 minutes.
- **Research Metadata:** Frequency: intraday, daily · History from: 1979 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Open platform free for research and commercial use; cite the GDELT Project.

| Endpoint | URL | Notes |
| --- | --- | --- |
| DOC 2.0 API | `https://api.gdeltproject.org/api/v2/doc/doc` | — |

- **R:** gdeltr2
- **Python:** gdeltdoc · Google BigQuery (gdelt-bq.gdeltv2)
- **Gotchas:**
  - DOC 2.0 API queries are limited to rolling 3-month windows; use BigQuery for multi-year historical news.

### TradingLookup Open Data (Brokers, CFD Loss Rates, Prop Firms & Market Calendars) `[GLOBAL]` `[US]` `[EU]` · `no-auth`

31 free, source-cited open datasets (CC BY 4.0) covering retail CFD account loss-rate disclosures, prop firm fee/rule/payout ledgers, crypto exchange fees and regulatory access, Crowd Gauge retail positioning, global exchange hours/holidays, and macro release calendars.
- **Coverage:** 29 UK/EU CFD providers (quarterly history), 157 prop firms (rules, costs, pass/payout rates & closures register), 64 crypto exchanges (FCA register & US 50-state access), Crowd Gauge across 19 futures markets (weekly since 2006), plus global stock exchange hours and economic calendars.
- **Research Metadata:** Frequency: weekly, quarterly, event-driven, snapshot · History from: 2006 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Published under CC BY 4.0 (commercial use and redistribution allowed with attribution to TradingLookup).
- **Auth / Rate Limit:** Zero-auth read-only CSV/JSON downloads, REST v1 API, Python/JS SDKs, and Streamable HTTP MCP server under CC BY 4.0.
- **Portal / Repo:** https://tradinglookup.com/data/

| Endpoint | URL | Notes |
| --- | --- | --- |
| Open Data Catalog (JSON) | `https://tradinglookup.com/data/catalog.json` | Master index of all 31 datasets with CSV/JSON URLs, Frictionless Data Package, and Croissant metadata |
| OpenAPI 3.1 Spec | `https://tradinglookup.com/openapi.json` | Machine-readable schema for all unauthenticated REST v1 endpoints |
| REST v1 — CFD Loss Rates | `https://tradinglookup.com/api/v1/cfd-loss-rates` | Retail CFD account loss rates filterable by broker or regulator (includes mandatory FCA COBS 22.5 warning) |
| REST v1 — Market Hours | `https://tradinglookup.com/api/v1/market-hours` | Live open, closed, pre-market, post-market, and holiday status across global exchanges |
| REST v1 — Economic Calendar | `https://tradinglookup.com/api/v1/economic-calendar` | Scheduled central bank decisions (FOMC, ECB, BoE, RBA, RBI) and macro releases |
| MCP Server (Streamable HTTP) | `https://tradinglookup.com/mcp` | 26 tools, zero auth; use https://tradinglookup.com/mcp/directory (20 read-only tools) to exclude promo-code tools |

- **Key Series IDs:** `CFD loss-rate series (29 providers' own published loss figures, quarterly history)` · `Crowd Gauge (retail positioning across 19 futures markets, weekly since 2006)` · `Prop firm ledgers (forex, futures, crypto, stocks), pass/payout rates & closures register` · `Crypto exchange fees, perpetuals & UK FCA / US 50-state availability` · `Global exchange market hours, holidays & economic news-day calendar`
- **R:** httr2 · readr (direct CSV/JSON downloads)
- **Python:** tradinglookup (pip install tradinglookup · optional tradinglookup[pandas]) · requests
- **MCP:** TradingLookup MCP (Official) — https://tradinglookup.com/mcp (or /mcp/directory)
- **Gotchas:**
  - All datasets are licensed under CC BY 4.0: credit TradingLookup and preserve the canonical source URL and last-checked date.
  - When displaying retail CFD loss-rate figures, retain the mandatory FCA COBS 22.5 risk warning verbatim.
  - Use https://tradinglookup.com/mcp/directory (20 tools) instead of /mcp (26 tools) if your workflow excludes promotional code tools.

### Quartr API (Earnings Call Audio, Transcripts & Slides) `[GLOBAL]` `[US]` `[BR]` · `paid`

Live and historical earnings call audio recordings (MPEG/HLS), synchronized speaker-tagged transcripts (JSON/JSONL), slide decks, and investor event calendars across 10,000+ global public companies.
- **Coverage:** Global equities (including US, Europe, and Brazilian B3/ADR issuers); ideal for multimodal vocal-tone and NLP earnings research.
- **Research Metadata:** Frequency: quarterly, event-driven · History from: 2016 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Paid commercial/enterprise license; no unauthorized redistribution.
- **Auth / Rate Limit:** Commercial/enterprise API key required via x-api-key header.
- **Portal / Repo:** https://quartr.com/docs/api-reference

| Endpoint | URL | Notes |
| --- | --- | --- |
| Backlog Audio Recordings | `https://api.quartr.com/public/audio` | Historical earnings call audio CDN URLs (MPEG download & M3U8 stream) |
| Backlog Transcripts | `https://api.quartr.com/public/transcripts` | Speaker-identified, timestamped JSON transcripts |
| Live Audio & Transcripts | `https://api.quartr.com/public/live/transcripts` | Real-time word-by-word JSONL streams (/public/live/audio for live M3U8) |

- **R:** httr2
- **Python:** requests
- **Gotchas:**
  - Pricing is enterprise-oriented; academic researchers should ask about university/research licensing.

### EarningsCall API (Transcripts & Audio) `[US]` `[GLOBAL]` · `freemium`

Developer-friendly REST API and Python SDK for structured earnings call transcripts (prepared remarks vs. Q&A, speaker names/titles) and downloadable MP3 audio files.
- **Coverage:** 5,000+ US and international listed companies with quarterly call history and earnings event calendars.
- **Research Metadata:** Frequency: quarterly, event-driven · History from: 2018 · Survivorship-bias-free: No · Point-in-time: Yes
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Proprietary API ToS (freemium); no raw transcript redistribution.
- **Auth / Rate Limit:** Free demo key works for AAPL & MSFT; paid plans unlock 5,000+ US/global companies, speaker-level segmentation, and MP3 audio downloads.
- **Portal / Repo:** https://earningscall.biz
- **R:** httr2
- **Python:** earningscall (pip install earningscall · company.get_transcript(level=2) & download_audio_file())
- **Gotchas:**
  - Speaker-level segmentation (level=2) and raw MP3 audio downloads require a paid tier beyond the AAPL/MSFT demo.

### Financial Modeling Prep (FMP) — Transcripts & Alternative Data `[US]` `[GLOBAL]` · `freemium`

Affordable developer API providing historical earnings call transcripts, analyst consensus estimates, US Senate/House trading disclosures, insider trades, and ESG ratings.
- **Research Metadata:** Frequency: daily, quarterly, event-driven · History from: 2010 · Survivorship-bias-free: No
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Proprietary API ToS; commercial/redistribution rights require enterprise plan.
- **Auth / Rate Limit:** Free tier offers limited daily calls on basic endpoints; paid plans unlock full historical earnings call transcripts, Congressional trading, and ESG.
- **Portal / Repo:** https://site.financialmodelingprep.com/developer/docs

| Endpoint | URL | Notes |
| --- | --- | --- |
| Earnings Call Transcripts | `https://financialmodelingprep.com/stable/earning-call-transcript?symbol=AAPL&year=2025&quarter=1&apikey={KEY}` | Full quarterly earnings transcript text by symbol, year, and quarter |

- **R:** httr2
- **Python:** requests · fmpsdk
- **Gotchas:**
  - Legacy /api/v3/ endpoints are being phased out in favor of /stable/ endpoints on newer accounts.

### RavenPack Analytics (News & Earnings NLP Sentiment) `[GLOBAL]` `[US]` · `paid`

Institutional-grade entity-level NLP analytics over global financial news, press releases, and earnings transcripts — providing event taxonomy, relevance, novelty, and sentiment scores.
- **Coverage:** Global equities, sovereigns, commodities, and FX back to 2000 (Dow Jones Newswires, Wall Street Journal, Barron's, and web sources).
- **Research Metadata:** Frequency: tick, intraday, daily · History from: 2000 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Enterprise/academic (WRDS) commercial license; strictly no redistribution.
- **Auth / Rate Limit:** Commercial license or university subscription (commonly available via WRDS for academic researchers).
- **Portal / Repo:** https://www.ravenpack.com
- **R:** httr2 · WRDS PostgreSQL (RPostgres)
- **Python:** ravenpackapi · wrds
- **Gotchas:**
  - Filter by Relevance Score (>= 75–90) and Event Novelty Score (ENS = 100) to avoid counting duplicate wire reprints.

### S&P Capital IQ Transcripts & Trucost ESG (via WRDS / S&P Marketplace) `[GLOBAL]` `[US]` `[BR]` · `paid`

Gold-standard academic dataset for historical earnings call transcripts (tagged by speaker role: CEO, CFO, Analyst Q&A), corporate supply-chain links, and Trucost carbon/ESG emissions.
- **Coverage:** 10,000+ global firms back to ~2004 with permanent GVKEY/CIQ Company IDs for clean Compustat/CRSP merging.
- **Research Metadata:** Frequency: quarterly, annual, event-driven · History from: 2004 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Proprietary S&P Global institutional/WRDS license; strictly no redistribution.
- **Auth / Rate Limit:** Institutional / university license (widely accessible to Master's & PhD students through WRDS).
- **Portal / Repo:** https://www.marketplace.spglobal.com
- **R:** RPostgres (via WRDS)
- **Python:** wrds (Python library) · snowflake-connector-python (S&P Marketplace)
- **Gotchas:**
  - Always check if your university already has a WRDS license before buying commercial transcript feeds.

### Databento (Institutional Order-Book & Microstructure Data) `[US]` `[GLOBAL]` · `paid`

Direct exchange-normalized market microstructure data: full Level 2 / Level 3 order book (MBO/MBP), tick-by-tick trades, CME futures, Nasdaq ITCH/TotalView, and OPRA US options.
- **Coverage:** US equities, equity options (OPRA), and CME/ICE futures with nanosecond timestamps in compact DBN/Parquet format.
- **Research Metadata:** Frequency: tick, intraday, daily · History from: 2010 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `commercial-restricted` · redistribution: `no-redistribution` — Usage-based commercial market data; exchange redistribution requires exchange licenses.
- **Auth / Rate Limit:** Usage-based pay-as-you-go pricing (includes free starter credits upon signup; no annual enterprise contract required).
- **Portal / Repo:** https://databento.com
- **R:** arrow (read Parquet exports)
- **Python:** databento (pip install databento · Historical & Live client)
- **Gotchas:**
  - Order-book (MBO) datasets can be gigabytes per day — always run metadata.get_cost() before downloading to estimate usage charges.

### GribStream (Weather Forecasts and Revisions) `[GLOBAL]` `[US]` · `freemium`

Compare archived and current temperature, wind and solar irradiance forecasts for the same location and delivery hour to study gas demand and renewable power supply.
- **Coverage:** Global and regional models. Archives include NOAA GFS since March 2021 and HRRR for the contiguous US since July 2014.
- **Research Metadata:** Frequency: intraday, daily · History from: 2014
- **License:** `open-data` · redistribution: `with-attribution` — API plans cover access and processing. Reuse depends on the dataset. NOAA permits public reuse, ECMWF requires attribution, and Met Office adaptations also require share-alike terms.
- **Auth / Rate Limit:** API token required. The free plan includes 1,200 credits per day.
- **Portal / Repo:** https://gribstream.com/

| Endpoint | URL | Notes |
| --- | --- | --- |
| REST API documentation (JSON and CSV) | `https://gribstream.com/docs` | — |
| Model coverage and archive dates | `https://gribstream.com/models` | — |
| Data sources, licenses and attribution by dataset | `https://gribstream.com/data-attribution` | — |

- **R:** httr2
- **Python:** gribstream · requests
- **MCP:** GribStream MCP (https://gribstream.com/mcp)
- **Gotchas:**
  - The asOf filter uses model initialization time. For backtests, account separately for the delay before each forecast was available.

### Prediction Markets: Polymarket & Kalshi Public APIs `[GLOBAL]` `[US]` · `no-auth`

Real-time and historical market-implied event probabilities and L2 order books for Federal Reserve rate decisions, CPI releases, GDP/recession odds, and elections across Polymarket (on-chain) and Kalshi (CFTC-regulated).
- **Research Metadata:** Frequency: tick, intraday, daily · History from: 2020 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `personal-non-commercial` · redistribution: `no-redistribution` — Public read-only APIs for research; subject to Polymarket/Kalshi ToS and regional access restrictions.
- **Auth / Rate Limit:** Public market discovery, prices, and order books require no auth; order placement requires credentials.
- **Portal / Repo:** https://github.com/Polymarket/py-clob-client

| Endpoint | URL | Notes |
| --- | --- | --- |
| Polymarket Gamma Markets API | `https://gamma-api.polymarket.com/markets?slug={slug}` | — |
| Kalshi Markets REST v2 | `https://api.elections.kalshi.com/trade-api/v2/markets/{ticker}` | — |
| Polymarket Python SDK (PyPI) | `https://pypi.org/project/py-clob-client/` | — |
| Kalshi Python SDK (PyPI) | `https://pypi.org/project/kalshi-python/` | — |

- **R:** httr2
- **Python:** py-clob-client · kalshi-python · requests
- **Gotchas:**
  - Prediction-market web and API domains may be geo- or DNS-restricted in some jurisdictions (e.g., Brazil).

### Climate TRACE Open Emissions API (v7) `[GLOBAL]` `[US]` `[EU]` `[BR]` · `no-auth`

Independent, satellite- and AI-derived greenhouse gas (GHG) emissions estimates down to physical assets (power plants, steel mills, mines, ships, oil/gas fields) linked to countries, sectors, and ownership under CC BY 4.0.
- **Research Metadata:** Frequency: monthly, annual · History from: 2015 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Published under CC BY 4.0; commercial use and redistribution allowed with attribution to Climate TRACE.
- **Portal / Repo:** https://climatetrace.org/

| Endpoint | URL | Notes |
| --- | --- | --- |
| API v7 Sector Definitions | `https://api.climatetrace.org/v7/definitions/sectors` | — |
| API v7 Asset Emissions Query | `https://api.climatetrace.org/v7/sources?sectors={sector}&countries={ISO3}` | — |

- **R:** httr2 · jsonlite
- **Python:** requests · pandas

### OpenSanctions (Global Sanctions, PEPs & Ownership Graph) `[GLOBAL]` `[US]` `[EU]` `[BR]` · `freemium`

Unified open-data graph combining international sanctions lists (OFAC, EU, UN, UK), politically exposed persons (PEPs), debarments, and corporate ownership links in FollowTheMoney JSON/CSV format.
- **Research Metadata:** Frequency: daily, snapshot · History from: 2017 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `commercial-restricted` · redistribution: `with-attribution` — CC BY-NC 4.0 for non-commercial/academic bulk downloads; commercial use/API requires paid OpenSanctions license.
- **Auth / Rate Limit:** Bulk datasets are free for non-commercial/academic research; hosted matching API and commercial usage require a license/API key.
- **Portal / Repo:** https://www.opensanctions.org/

| Endpoint | URL | Notes |
| --- | --- | --- |
| OpenSanctions API & Bulk Docs | `https://www.opensanctions.org/docs/api/` | — |
| Entity Matching Endpoint (POST) | `https://api.opensanctions.org/match/{dataset}` | — |

- **R:** httr2 · readr
- **Python:** requests · pandas

### US Senate LDA (Lobbying) & USAspending.gov APIs `[US]` · `no-auth`

Official US federal corporate lobbying filings (LD-1/LD-2/LD-203 via lda.gov) and federal procurement contracts, grants, and loans (api.usaspending.gov), widely used in political-economy and government-customer corporate finance studies.
- **Research Metadata:** Frequency: event-driven, quarterly, daily · History from: 1999 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — US federal government open data (US Senate LDA & USAspending DATA Act); public domain.
- **Portal / Repo:** https://api.usaspending.gov/

| Endpoint | URL | Notes |
| --- | --- | --- |
| USAspending Agencies API | `https://api.usaspending.gov/api/v2/references/toptier_agencies/` | — |
| USAspending Awards Search (POST) | `https://api.usaspending.gov/api/v2/search/spending_by_award/` | — |
| US Senate LDA Lobbying API v1 | `https://lda.gov/api/v1/` | — |

- **R:** httr2 · jsonlite
- **Python:** requests · pandas

### Portal da Transparência API (CGU — Brazil Contracts & Sanctions) `[BR]` · `free-key`

Official Brazilian Office of the Comptroller General (CGU) REST API exposing federal contracts, public tenders, budget transfers, and corporate debarment/anti-corruption registries (CEIS, CNEP, CEPIM) keyed by CNPJ.
- **Research Metadata:** Frequency: daily, monthly, event-driven · History from: 2013 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Brazilian Open Government Data (Lei de Acesso à Informação); cite CGU / Portal da Transparência.
- **Auth / Rate Limit:** Free API token (`chave-api-dados` HTTP header) registered via Gov.br.
- **Portal / Repo:** https://api.portaldatransparencia.gov.br/swagger-ui/index.html

| Endpoint | URL | Notes |
| --- | --- | --- |
| Swagger / OpenAPI Docs | `https://api.portaldatransparencia.gov.br/swagger-ui/index.html` | — |
| Corporate Sanctions (CEIS) Query | `https://api.portaldatransparencia.gov.br/api-de-dados/ceis?cnpjSancionado={CNPJ}&pagina=1` | — |

- **R:** httr2 · jsonlite
- **Python:** requests · pandas

### Indeed Hiring Lab Open Data (Job Postings & Wage Tracker) `[GLOBAL]` `[US]` `[EU]` `[BR]` · `no-auth`

Frequently updated open CSV datasets tracking daily job postings by country and occupational sector, monthly posted wage growth, remote-work shares, and AI/GenAI job-posting shares.
- **Research Metadata:** Frequency: daily, weekly, monthly · History from: 2020 · Survivorship-bias-free: Yes
- **License:** `open-data` · redistribution: `with-attribution` — Published under CC BY 4.0 on GitHub; attribution to Indeed Hiring Lab required.
- **Portal / Repo:** https://github.com/hiring-lab/data

| Endpoint | URL | Notes |
| --- | --- | --- |
| Open CSV Datasets (GitHub) | `https://github.com/hiring-lab/data` | — |
| Hiring Lab Research Portal | `https://www.hiringlab.org/` | — |

- **R:** readr::read_csv()
- **Python:** pandas.read_csv()

### USPTO PatentsView & Open Data Portal (Corporate Innovation) `[US]` · `free-key`

Disambiguated US patent grants, applications, corporate assignees, inventors, CPC technology classes, and citation networks for empirical corporate innovation and R&D valuation research.
- **Research Metadata:** Frequency: weekly, annual · History from: 1976 · Survivorship-bias-free: Yes · Point-in-time: Yes
- **License:** `public-domain` · redistribution: `allowed` — US federal government (USPTO) public patent records; public domain.
- **Auth / Rate Limit:** Requires a free USPTO / PatentsView API key.
- **Portal / Repo:** https://patentsview.org/apis/api-endpoints

| Endpoint | URL | Notes |
| --- | --- | --- |
| PatentsView API Endpoints | `https://patentsview.org/apis/api-endpoints` | — |
| USPTO Open Data Portal (ODP) | `https://data.uspto.gov/apis/getting-started` | — |
| PatentSearch REST v1 | `https://search.patentsview.org/api/v1/patent/?q={JSON_QUERY}` | — |

- **R:** patentsview · httr2
- **Python:** requests · pandas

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
- **Merge on permanent IDs, not tickers or names:** Tickers change and get recycled, and company names vary in spelling. Use permanent keys — CIK (US), CD_CVM / CNPJ (Brazil), ISIN, FIGI, or LEI — via the Entity Identifier Crosswalk dataset under Reference Identifiers & Alternative Data.
- **Make every data pull reproducible:** Fetch data via scripts (R, Python, or APIs) rather than manual spreadsheet downloads, cache raw files locally, record the exact retrieval date, and document any winsorization or outlier filters.

### Financial Identifier Crosswalks

| Region | From ID | To ID | Bridge Source | Auth | Notes |
| --- | --- | --- | --- | --- | --- |
| `US` | Ticker / Exchange | SEC CIK (10-digit) | SEC company_tickers_exchange.json | `user-agent` | Official zero-cost JSON mapping current US tickers to CIKs. Zero-pad CIK to 10 digits for data.sec.gov URLs. |
| `US` | CUSIP / ISIN / Ticker | FIGI / Composite FIGI | OpenFIGI Mapping API v3 | `no-auth` | Free batch POST endpoint (no key needed for light usage; free key raises rate limits). Bridges market tickers to permanent security IDs. |
| `GLOBAL` | Legal Name / BIC / ISIN | LEI (20-char Legal Entity ID) | GLEIF LEI API v1 | `no-auth` | Includes parent-subsidiary corporate ownership trees and official ISIN-to-LEI relationship files. |
| `US` | SEC Form N-PORT / 13F CUSIP | Ticker & Issuer Name | SEC EDGAR Index Composition / OpenFIGI | `user-agent` | 13F and N-PORT report CUSIPs; map via OpenFIGI or SEC company_tickers.json to join with Yahoo Finance prices. |
| `BR` | B3 Ticker (e.g. PETR4) | CD_CVM & CNPJ | CVM cad_cia_aberta.csv + B3 COTAHIST / GetDFPData2 | `no-auth` | Match issuer root (first 4 chars of B3 ticker) or ISIN from B3 COTAHIST against CVM cadastro (CNPJ_CIA, CD_CVM). |
| `BR` | CNPJ (14-digit) | Partners (QSA), CNAE & Status | Receita Federal Open CNPJ (rfbpy) | `no-auth` | Links listed and private Brazilian firms, subsidiaries, and controlling shareholders by 8-digit CNPJ root. |
| `BR` | FII / Fund Ticker (e.g. HGLG11) | Fund CNPJ (CVM FI / FII) | CVM Registro de Fundos / cvm-mcp | `no-auth` | All CVM fund tables (INF_DIARIO, CDA, FII mensal) are keyed by CNPJ_FUNDO; use cvm-mcp search_fund() to resolve by ticker or name. |
| `GLOBAL` | Any (Ticker, CIK, ISIN, FIGI, LEI, CNPJ) | Unified Crosswalk Table | Entity Identifier Crosswalk Guide | `no-auth` | Reference workflow combining SEC, CVM, OpenFIGI, and GLEIF for survivorship-safe multi-source panel merges. |

---

## Research Recipes: Multi-Source Workflows

*Copy-pasteable Python, R, and AI Agent workflows that join 2–3 public financial data sources for real empirical research.*

### US Fama-French 5-Factor Alpha & Risk-Adjusted Returns `[US]` `[GLOBAL]` · `Beginner`

Combine daily/monthly equity total returns from Yahoo Finance with Kenneth French's 5 factors and risk-free rate to estimate CAPM and FF5 alpha.

- **Research Question:** Does a stock or portfolio generate statistically significant abnormal return (alpha) after controlling for Market, Size, Value, Profitability, and Investment factors?
- **Sources Combined:** `yahoo-finance`, `ken-french`
- **Join Keys:** Monthly YYYY-MM date (end-of-month return aligned to Ken French YYYYMM)
- **Pitfalls:**
  - Ken French returns are in percentage points (e.g., 1.25 = 1.25%), whereas yfinance pct_change() is in decimals (0.0125). Multiply stock returns by 100 before subtracting RF.
  - Always use auto_adjust=True (adjusted close) so dividends and splits are included in total returns.

```python
import io, zipfile, requests, pandas as pd, yfinance as yf
import statsmodels.api as sm

# 1. Monthly total returns from Yahoo Finance (auto-adjusted for splits & dividends)
px = yf.download("AAPL", start="2015-01-01", auto_adjust=True, progress=False)["Close"]
ret = px.resample("ME").last().pct_change().dropna() * 100
ret.index = ret.index.to_period("M")

# 2. Kenneth French 5-Factor monthly CSV (zero-auth ZIP)
url = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip"
z = zipfile.ZipFile(io.BytesIO(requests.get(url, timeout=30).content))
raw = pd.read_csv(z.open(z.namelist()[0]), skiprows=3)
ff = raw[raw.iloc[:, 0].astype(str).str.match(r"^\d{6}$")].copy()
ff.columns = ["ym", "Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF"]
ff.index = pd.PeriodIndex(ff["ym"].astype(str), freq="M")
ff = ff.drop(columns="ym").astype(float)

# 3. Merge and run FF5 OLS regression
df = ff.join(ret.rename("Ret"), how="inner")
df["Excess"] = df["Ret"] - df["RF"]
X = sm.add_constant(df[["Mkt-RF", "SMB", "HML", "RMW", "CMA"]])
model = sm.OLS(df["Excess"], X).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
print(model.summary())
```

```r
library(yfR)
library(dplyr)
library(lubridate)

# 1. Monthly adjusted returns for AAPL
px <- yf_get("AAPL", first_date = "2015-01-01", freq_data = "monthly") |>
  mutate(ym = format(ref_date, "%Y%m"), ret_pct = ret_adjusted_prices * 100)

# 2. Download Kenneth French 5-Factor monthly ZIP
tmp <- tempfile(fileext = ".zip")
download.file(
  "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip",
  tmp, mode = "wb"
)
ff_raw <- read.csv(unz(tmp, unzip(tmp, list = TRUE)$Name[1]), skip = 3)
ff <- ff_raw |>
  filter(grepl("^[0-9]{6}$", X)) |>
  transmute(ym = as.character(X), Mkt_RF = as.numeric(Mkt.RF),
            SMB = as.numeric(SMB), HML = as.numeric(HML),
            RMW = as.numeric(RMW), CMA = as.numeric(CMA), RF = as.numeric(RF))

# 3. Merge and estimate FF5 regression
df <- inner_join(px, ff, by = "ym") |> mutate(excess = ret_pct - RF)
fit <- lm(excess ~ Mkt_RF + SMB + HML + RMW + CMA, data = df)
summary(fit)
```

**AI Agent Prompt:**

> Estimate a Fama-French 5-Factor regression for AAPL from 2015 to today.
Use Yahoo Finance adjusted close prices resampled to monthly returns, and join
with Kenneth French's monthly F-F_Research_Data_5_Factors_2x3_CSV.zip (convert
both to percentage points). Report monthly alpha, annualized alpha, factor
loadings, and Newey-West (HAC) t-statistics.

### Brazil Event Study & Market-Adjusted Returns (B3 / Yahoo + NEFIN) `[BR]` · `Intermediate`

Pair Brazilian stock returns with NEFIN-USP daily market & factor series to compute Cumulative Abnormal Returns (CAR) around corporate announcements.

- **Research Question:** How does a Brazilian listed firm's stock price react in the [-5, +5] trading-day window around a material event (e.g., M&A, dividend, or earnings release)?
- **Sources Combined:** `yahoo-finance`, `nefin-usp`, `cvm-open-data`
- **Join Keys:** Trading date (YYYY-MM-DD in Brazil business-day calendar)
- **Pitfalls:**
  - Use B3 COTAHIST (rb3 / b3fileparser) instead of Yahoo Finance for multi-firm academic samples so delisted Brazilian firms are not dropped.
  - Verify whether an announcement happened after market close (17:00 BRT) — if so, Day 0 is the next B3 trading day.

```python
import pandas as pd, yfinance as yf, statsmodels.api as sm

# 1. Daily total returns for Petrobras (PETR4.SA)
px = yf.download("PETR4.SA", start="2023-01-01", end="2024-12-31", auto_adjust=True, progress=False)["Close"]
ret = px.pct_change().dropna().rename("ret")
ret.index = pd.to_datetime(ret.index).tz_localize(None)

# 2. NEFIN-USP daily Brazilian factors (zero-auth CSV)
nefin = pd.read_csv("https://nefin.com.br/nefindata/risk-factors/nefin_factors.csv", parse_dates=["Date"])
nefin = nefin.set_index("Date")[["Rm_minus_Rf", "SMB", "HML", "Risk_Free"]]

# 3. Align by trading date & estimate Market Model in [-120, -11] before event
df = nefin.join(ret, how="inner")
df["excess"] = df["ret"] - df["Risk_Free"]
event_date = pd.Timestamp("2024-03-08")
pos = df.index.get_indexer([event_date], method="bfill")[0]
est = df.iloc[pos - 120 : pos - 10]
win = df.iloc[pos - 5 : pos + 6].copy()

model = sm.OLS(est["excess"], sm.add_constant(est["Rm_minus_Rf"])).fit()
win["ar"] = win["excess"] - model.predict(sm.add_constant(win["Rm_minus_Rf"]))
win["car"] = win["ar"].cumsum()
print(win[["ret", "Rm_minus_Rf", "ar", "car"]])
```

```r
library(yfR)
library(dplyr)

# 1. Daily returns for PETR4.SA
px <- yf_get("PETR4.SA", first_date = "2023-01-01", last_date = "2024-12-31") |>
  select(Date = ref_date, ret = ret_adjusted_prices)

# 2. NEFIN-USP daily factors
nefin <- read.csv("https://nefin.com.br/nefindata/risk-factors/nefin_factors.csv") |>
  mutate(Date = as.Date(Date))

# 3. Market model estimation window [-120, -11] and event window [-5, +5]
df <- inner_join(nefin, px, by = "Date") |>
  mutate(excess = ret - Risk_Free) |>
  arrange(Date)
idx <- which(df$Date >= as.Date("2024-03-08"))[1]
est <- df[(idx - 120):(idx - 11), ]
win <- df[(idx - 5):(idx + 5), ]

fit <- lm(excess ~ Rm_minus_Rf, data = est)
win$ar  <- win$excess - predict(fit, newdata = win)
win$car <- cumsum(win$ar)
print(win[, c("Date", "ret", "ar", "car")])
```

**AI Agent Prompt:**

> Run an event study for PETR4.SA around 2024-03-08 using daily adjusted returns
from Yahoo Finance (or B3 COTAHIST) and daily Brazilian factors from NEFIN-USP
(nefin_factors.csv). Estimate a market model over trading days [-120, -11] and
compute daily Abnormal Returns (AR) and Cumulative Abnormal Returns (CAR) over [-5, +5].

### Brazil Real Yields, Selic & Inflation (Tesouro Direto + BCB SGS) `[BR]` · `Beginner`

Combine Tesouro IPCA+ (NTN-B) yields with BCB SGS 12-month IPCA inflation and Selic to compare nominal, ex-post real, and ex-ante real interest rates.

- **Research Question:** How does the real interest rate offered by Brazilian inflation-linked bonds (NTN-B) compare to the ex-post real Selic rate over time?
- **Sources Combined:** `tesouro-direto-anbima`, `bcb-sgs-olinda`
- **Join Keys:** Date (YYYY-MM-DD, aligned to monthly or business-day observations)
- **Pitfalls:**
  - BCB SGS enforces a 10-year maximum window per request for daily series (like Selic 11/432). Chunk requests by decade.
  - Use the Fisher formula (1+i)/(1+pi) - 1 rather than simple subtraction (i - pi) when inflation or rates are high.

```python
import pandas as pd, requests

# 1. BCB SGS: Selic target (432) and Monthly IPCA % (433) — note 10-year window limit on daily series
def bcb_sgs(code: int, start: str, end: str) -> pd.Series:
    url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados?formato=json&dataInicial={start}&dataFinal={end}"
    df = pd.DataFrame(requests.get(url, timeout=30).json())
    df["data"] = pd.to_datetime(df["data"], dayfirst=True)
    return df.set_index("data")["valor"].astype(float)

selic = bcb_sgs(432, "01/01/2019", "31/12/2025").resample("ME").last()
ipca_m = bcb_sgs(433, "01/01/2018", "31/12/2025").resample("ME").last()
ipca_12m = ((1 + ipca_m / 100).rolling(12).apply(lambda x: x.prod(), raw=True) - 1) * 100

# 2. Ex-post real Selic via Fisher equation: (1 + Selic) / (1 + IPCA_12m) - 1
macro = pd.DataFrame({"selic": selic, "ipca_12m": ipca_12m}).dropna()
macro["real_selic_expost"] = ((1 + macro["selic"] / 100) / (1 + macro["ipca_12m"] / 100) - 1) * 100
print(macro.tail(12))
```

```r
library(GetBCBData)
library(GetTDData)
library(dplyr)

# 1. Fetch Selic (432) and Monthly IPCA (433) from BCB SGS
bcb <- gbcbd_get_series(
  id = c(selic = 432, ipca_m = 433),
  first.date = "2019-01-01"
)

# 2. Fetch Tesouro IPCA+ (NTN-B) historical yields
td <- td_get("NTN-B", first_year = 2020)
head(td)
```

**AI Agent Prompt:**

> Using bcb-mcp and tesourodireto-mcp, fetch Brazilian Selic (SGS 432), monthly IPCA
(SGS 433), and current Tesouro IPCA+ (NTN-B) yields. Compute the 12-month trailing
IPCA and ex-post real Selic via the Fisher equation, and compare against current
NTN-B real yields across maturities.

### US Corporate Fundamental Panel (SEC EDGAR XBRL + FRED Macro) `[US]` · `Intermediate`

Extract standardized accounting fundamentals directly from SEC EDGAR XBRL CompanyFacts JSON and pair with FRED macro controls (GDP / 10Y Treasury).

- **Research Question:** How do firm leverage and cash-to-assets ratios evolve across interest-rate cycles?
- **Sources Combined:** `sec-edgar`, `fred`
- **Join Keys:** Fiscal period end date (YYYY-MM-DD) & 10-digit SEC CIK
- **Pitfalls:**
  - SEC EDGAR returns HTTP 403 without a custom User-Agent header containing your name/email, and rate-limits above 10 req/sec.
  - A single 10-K includes 2–3 comparative years; deduplicate by (end, form) using the 'filed' date to avoid double-counting or look-ahead bias.

```python
import requests, pandas as pd

HEADERS = {"User-Agent": "ResearchProject your.email@university.edu"}

# 1. Pull Apple (CIK 0000320193) XBRL CompanyFacts from data.sec.gov
facts = requests.get(
    "https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json",
    headers=HEADERS, timeout=30
).json()["facts"]["us-gaap"]

def annual_series(tag: str) -> pd.Series:
    rows = [r for r in facts[tag]["units"]["USD"] if r.get("form") == "10-K" and r.get("fp") == "FY"]
    df = pd.DataFrame(rows).sort_values("filed").drop_duplicates("end", keep="last")
    return df.set_index(pd.to_datetime(df["end"]))["val"]

panel = pd.DataFrame({
    "assets": annual_series("Assets"),
    "cash": annual_series("CashAndCashEquivalentsAtCarryingValue"),
}).dropna()
panel["cash_to_assets"] = panel["cash"] / panel["assets"]

# 2. Zero-auth FRED 10-Year Treasury Yield CSV (DGS10)
dgs10 = pd.read_csv(
    "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10",
    parse_dates=["observation_date"], na_values="."
).set_index("observation_date")["DGS10"].resample("YE").mean()

panel["year"] = panel.index.year
panel["dgs10_avg"] = panel["year"].map(dgs10.groupby(dgs10.index.year).mean())
print(panel.tail(8))
```

```r
library(httr2)
library(dplyr)

# 1. SEC EDGAR XBRL CompanyFacts (mandatory User-Agent email)
resp <- request("https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json") |>
  req_headers(`User-Agent` = "ResearchProject your.email@university.edu") |>
  req_perform() |>
  resp_body_json()

# 2. FRED 10-Year Treasury CSV (zero-auth)
dgs10 <- read.csv("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10", na.strings = ".")
tail(dgs10)
```

**AI Agent Prompt:**

> Build an annual fundamental panel for AAPL (CIK 0000320193) and MSFT (CIK 0000789019)
using SEC EDGAR data.sec.gov XBRL CompanyFacts (Assets, Cash, LongTermDebt) joined with
FRED DGS10 (10-Year Treasury yield) via its zero-auth CSV endpoint. Always pass a
descriptive User-Agent header with an email to SEC EDGAR and deduplicate comparative
10-K rows by keeping the latest filing or point-in-time first filing.

### Brazil Corporate Financials & Governance (CVM DFP + FRE + RFB) `[BR]` · `Intermediate`

Join CVM annual consolidated financial statements (DFP) with governance/shareholder tables (FRE) and Receita Federal registry attributes using permanent CNPJ / CD_CVM keys.

- **Research Question:** How does ownership concentration or board independence relate to ROA and leverage among B3-listed Brazilian firms?
- **Sources Combined:** `cvm-open-data`, `rfb-cnpj`
- **Join Keys:** CD_CVM & 14-digit CNPJ_CIA (never merge on company name)
- **Pitfalls:**
  - Always filter ORDEM_EXERC == 'ÚLTIMO' in CVM DFP/ITR CSVs; otherwise each file includes both the current and prior comparative year.
  - Check ESCALA_MOEDA ('MIL' vs 'UNIDADE') before comparing VL_CONTA across companies.

```python
import io, zipfile, requests, pandas as pd

# 1. Download CVM 2024 Consolidated Balance Sheet (BPA) & Income Statement (DRE)
url = "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2024.zip"
z = zipfile.ZipFile(io.BytesIO(requests.get(url, timeout=60).content))

def read_cvm(name: str) -> pd.DataFrame:
    return pd.read_csv(z.open(name), sep=";", encoding="latin1", decimal=".", low_memory=False)

bpa = read_cvm("dfp_cia_aberta_BPA_con_2024.csv")
dre = read_cvm("dfp_cia_aberta_DRE_con_2024.csv")

# Keep only final exercise ("ÚLTIMO") and total assets ("1") / net income ("3.11")
assets = bpa[(bpa["ORDEM_EXERC"] == "ÚLTIMO") & (bpa["CD_CONTA"] == "1")][["CD_CVM", "CNPJ_CIA", "DENOM_CIA", "VL_CONTA"]]
net_inc = dre[(dre["ORDEM_EXERC"] == "ÚLTIMO") & (dre["CD_CONTA"] == "3.11")][["CD_CVM", "VL_CONTA"]]

df = assets.merge(net_inc, on="CD_CVM", suffixes=("_assets", "_net_inc"))
df["roa"] = df["VL_CONTA_net_inc"] / df["VL_CONTA_assets"]
print(df.dropna().sort_values("VL_CONTA_assets", ascending=False).head(10))
```

```r
library(GetDFPData2)
library(GetFREData)
library(dplyr)

# 1. Fetch consolidated annual financials (DFP) for Petrobras (CD_CVM = 9512)
dfp <- get_dfp_data(
  companies_cvm_codes = 9512,
  first_year = 2020,
  last_year = 2024,
  type_docs = c("BPA", "DRE")
)

# 2. Fetch governance & shareholder structure (FRE)
fre <- get_fre_data(
  companies_cvm_codes = 9512,
  fre_to_read = "last",
  first_year = 2020,
  last_year = 2024
)
```

**AI Agent Prompt:**

> Using cvm-mcp, retrieve the latest 5 years of consolidated Total Assets (CD_CONTA '1')
and Net Income (CD_CONTA '3.11') from DFP for Petrobras, Vale, and Itaú, along with
their controlling shareholders and board governance summary from FRE. Compute ROA
and compare governance scores across the three firms.

### US Corporate Bond Credit Spreads & Fitted Yield Curves (OSBAP + Fed GSW) `[US]` · `Intermediate`

Combine Open Bond Asset Pricing (OSBAP) corporate bond monthly panels with Federal Reserve Gürkaynak-Sack-Wright (GSW) fitted nominal zero-coupon yields to study credit spreads and duration risk.

- **Research Question:** How do investment-grade vs. high-yield corporate bond returns and credit spreads behave across shifts in the US Treasury term structure?
- **Sources Combined:** `open-bond-asset-pricing`, `fed-gsw-yield-curves`
- **Join Keys:** Monthly YYYY-MM observation date (end-of-month GSW yields joined to OSBAP bond panel)
- **Pitfalls:**
  - Remember to install pyarrow and huggingface_hub before reading hf:// Parquet paths in pandas.
  - Check bond credit spread units (basis points vs. decimal percentages) and match maturity (tmt) when computing excess returns.

```python
import pandas as pd

# 1. Load OSBAP monthly corporate bond panel from Hugging Face Parquet (zero-auth)
bonds = pd.read_parquet(
    "hf://datasets/OpenBondAssetPricing/CorporateBonds/monthly/monthly_main/main_panel_2026.parquet",
    columns=["cusip", "date", "ret_exc", "cs", "tmt", "rating_num"],
)
bonds["ym"] = pd.to_datetime(bonds["date"]).dt.to_period("M")

# 2. Load Fed GSW nominal zero-coupon yield curve CSV (since 1961)
gsw = pd.read_csv(
    "https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv",
    skiprows=9, index_col=0, parse_dates=True,
)[["SVENY02", "SVENY10"]].dropna()
gsw["slope_10_2"] = gsw["SVENY10"] - gsw["SVENY02"]
gsw_m = gsw.resample("ME").last()
gsw_m.index = gsw_m.index.to_period("M")

# 3. Join monthly credit spreads (cs) by rating bucket with Treasury slope
ig_spread = bonds[bonds["rating_num"] <= 10].groupby("ym")["cs"].median().rename("ig_cs_med")
hy_spread = bonds[bonds["rating_num"] > 10].groupby("ym")["cs"].median().rename("hy_cs_med")
df = gsw_m.join([ig_spread, hy_spread], how="inner")
print(df.tail(12))
```

```r
library(arrow)
library(readr)
library(dplyr)

# 1. Read Fed GSW nominal Treasury yield curve CSV
gsw <- read_csv(
  "https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv",
  skip = 9, show_col_types = FALSE
) |>
  mutate(slope_10_2 = SVENY10 - SVENY02) |>
  select(Date = 1, SVENY02, SVENY10, slope_10_2)

# 2. Download OSBAP Parquet locally or via Hugging Face and load with arrow::read_parquet()
# bonds <- read_parquet("main_panel_2026.parquet")
tail(gsw)
```

**AI Agent Prompt:**

> Load the Open Bond Asset Pricing (OSBAP) corporate bond monthly panel from Hugging Face
(OpenBondAssetPricing/CorporateBonds) and join it by month with the Federal Reserve GSW
fitted Treasury yield curve CSV (feds200628.csv). Compare median investment-grade and
high-yield credit spreads against the 10Y-2Y Treasury term slope.

### Cross-Market Bank Capital & Leverage Analysis (FDIC BankFind + BCB IF.data) `[US]` `[BR]` · `Intermediate`

Compare bank asset concentration, equity-to-assets leverage, and profitability across US banks (FDIC Call Reports) and Brazilian prudential conglomerates (BCB IF.data OData).

- **Research Question:** How do leverage and capital buffers of large US commercial banks compare to Brazil's largest prudential conglomerates?
- **Sources Combined:** `fdic-bankfind`, `bcb-ifdata`
- **Join Keys:** Quarterly reporting period (YYYYMM in BCB IF.data vs. REPDTE YYYYMMDD in FDIC)
- **Pitfalls:**
  - FDIC BankFind reports ASSET and EQ in thousands of USD; BCB IF.data reports monetary figures in thousands of BRL.
  - Always check TipoInstituicao=1 (prudential conglomerates) in IF.data to avoid double-counting bank subsidiaries.

```python
import requests, pandas as pd

# 1. Largest active US banks from FDIC BankFind API (zero-auth)
fdic_url = (
    "https://banks.data.fdic.gov/api/institutions"
    "?filters=ACTIVE%3A1&fields=NAME,CERT,ASSET,EQ,ROA&sort_by=ASSET&sort_order=DESC&limit=10&format=json"
)
us_banks = pd.DataFrame([d["data"] for d in requests.get(fdic_url, timeout=30).json()["data"]])
us_banks["equity_to_assets"] = us_banks["EQ"] / us_banks["ASSET"]
print("US Top 5:\n", us_banks[["NAME", "ASSET", "equity_to_assets", "ROA"]].head())

# 2. List available reports in BCB IF.data Olinda OData (zero-auth)
bcb_reports = requests.get(
    "https://olinda.bcb.gov.br/olinda/servico/IFDATA/versao/v1/odata/ListaDeRelatorio()?$format=json",
    timeout=30,
).json()["value"]
print("BCB IF.data reports:", pd.DataFrame(bcb_reports).head(5))
```

```r
library(httr2)
library(dplyr)

# 1. Fetch top 10 US banks by assets from FDIC BankFind
fdic <- request("https://banks.data.fdic.gov/api/institutions") |>
  req_url_query(
    filters = "ACTIVE:1",
    fields = "NAME,CERT,ASSET,EQ,ROA",
    sort_by = "ASSET", sort_order = "DESC", limit = 10, format = "json"
  ) |>
  req_perform() |>
  resp_body_json()

# 2. List BCB IF.data reports via Olinda OData
bcb <- request("https://olinda.bcb.gov.br/olinda/servico/IFDATA/versao/v1/odata/ListaDeRelatorio()?$format=json") |>
  req_perform() |>
  resp_body_json()
length(bcb$value)
```

**AI Agent Prompt:**

> Compare the top 10 active US banks by total assets using the FDIC BankFind Suite API
(equity-to-assets ratio and ROA) with Brazil's largest prudential conglomerates via
BCB IF.data Olinda OData (TipoInstituicao=1, Report 1 Summary). Highlight regulatory
accounting differences between US GAAP and Brazil's COSIF/Basel III framework.

### Policy Uncertainty, Geopolitical Risk & Equity Volatility (EPU/GPR + VIX + FRED) `[GLOBAL]` `[US]` · `Beginner`

Pair Economic Policy Uncertainty (EPU) and Geopolitical Risk (GPR) indices with CBOE VIX and FRED macro series to analyze how uncertainty shocks transmit into market volatility.

- **Research Question:** How strongly do spikes in geopolitical risk (GPR) and economic policy uncertainty (EPU) co-move with implied equity volatility (VIX) and recession risk?
- **Sources Combined:** `epu-gpr-uncertainty`, `cboe-volatility`, `fred`
- **Join Keys:** Monthly YYYY-MM date (resample daily VIX to monthly average or month-end)
- **Pitfalls:**
  - Daily EPU (USEPUINDXD) is much noisier than monthly news-based EPU (USEPUINDXM); choose the frequency that matches your econometric specification.
  - Check date formats in CBOE CSVs carefully (MM/DD/YYYY vs ISO YYYY-MM-DD).

```python
import pandas as pd

# 1. Daily CBOE VIX history CSV (zero-auth) -> monthly mean
vix = pd.read_csv(
    "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv",
    parse_dates=["DATE"],
).set_index("DATE")["CLOSE"].resample("ME").mean().rename("vix_mean")

# 2. Zero-auth FRED US Economic Policy Uncertainty Index (USEPUINDXD) -> monthly mean
epu = pd.read_csv(
    "https://fred.stlouisfed.org/graph/fredgraph.csv?id=USEPUINDXD",
    parse_dates=["observation_date"], na_values=".",
).set_index("observation_date")["USEPUINDXD"].resample("ME").mean().rename("epu_us")

# 3. Merge and compute rolling correlation
df = pd.concat([vix, epu], axis=1).dropna()
print("Full-sample correlation:", df.corr().iloc[0, 1].round(3))
print(df.tail(12))
```

```r
library(readr)
library(dplyr)
library(lubridate)

# 1. CBOE VIX daily history
vix <- read_csv("https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv", show_col_types = FALSE) |>
  mutate(ym = floor_date(as.Date(DATE, "%m/%d/%Y"), "month")) |>
  group_by(ym) |>
  summarise(vix_mean = mean(CLOSE, na.rm = TRUE), .groups = "drop")

# 2. FRED US Economic Policy Uncertainty CSV (zero-auth)
epu <- read_csv("https://fred.stlouisfed.org/graph/fredgraph.csv?id=USEPUINDXD", show_col_types = FALSE) |>
  mutate(ym = floor_date(observation_date, "month")) |>
  group_by(ym) |>
  summarise(epu_us = mean(USEPUINDXD, na.rm = TRUE), .groups = "drop")

df <- inner_join(vix, epu, by = "ym")
cor(df$vix_mean, df$epu_us, use = "complete.obs")
```

**AI Agent Prompt:**

> Download CBOE VIX_History.csv and FRED USEPUINDXD (US Economic Policy Uncertainty),
resample both to monthly averages, and optionally join with the Caldara-Iacoviello GPR
index (matteoiacoviello.com/gpr.htm). Compute correlations and identify the top 5
months with the largest joint uncertainty-volatility spikes.

### European & UK Structured XBRL Filings + Macro Controls (ESEF + Eurostat) `[EU]` `[UK]` · `Intermediate`

Query European and UK ESEF/UKSEF annual XBRL filings from filings.xbrl.org and pair them with Eurostat HICP inflation and GDP controls.

- **Research Question:** How do European listed issuers' reporting timelines and profitability metrics evolve across Euro area inflation regimes?
- **Sources Combined:** `esef-xbrl-filings`, `eurostat`
- **Join Keys:** ISO-2 country code (e.g., DE, FR, NL) & fiscal period year/month
- **Pitfalls:**
  - ESEF uses IFRS XBRL taxonomies (plus company-specific extension tags) rather than US GAAP.
  - Eurostat JSON-stat flattens values into an integer-keyed dictionary; use eurostat (Python) or eurostat (R) packages for multi-dimensional pulls.

```python
import requests, pandas as pd

# 1. Fetch recent German ESEF filings from filings.xbrl.org JSON:API (zero-auth)
esef_url = "https://filings.xbrl.org/api/filings?filter[country]=DE&page[size]=20"
data = requests.get(esef_url, timeout=30).json()["data"]
filings = pd.DataFrame([
    {"id": d["id"], "period_end": d["attributes"].get("period_end"), "date_added": d["attributes"].get("date_added")}
    for d in data
])
print(filings.head(10))

# 2. Fetch Euro area annual HICP inflation from Eurostat API (zero-auth)
hicp_url = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_manr?geo=EA&coicop=CP00&lastTimePeriod=6"
hicp = requests.get(hicp_url, timeout=30).json()
print("Eurostat HICP periods:", list(hicp["dimension"]["time"]["category"]["index"].keys()))
```

```r
library(httr2)

# 1. Recent German ESEF filings from filings.xbrl.org
filings <- request("https://filings.xbrl.org/api/filings") |>
  req_url_query(`filter[country]` = "DE", `page[size]` = 10) |>
  req_perform() |>
  resp_body_json()
length(filings$data)

# 2. Eurostat HICP inflation for Euro area (EA)
hicp <- request("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_manr") |>
  req_url_query(geo = "EA", coicop = "CP00", lastTimePeriod = 6) |>
  req_perform() |>
  resp_body_json()
names(hicp$dimension$time$category$index)
```

**AI Agent Prompt:**

> Use filings.xbrl.org JSON:API (zero-auth) to retrieve recent annual ESEF filings for
Germany (DE) and France (FR), including period_end and submission dates, and pair them
with Euro area HICP inflation (prc_hicp_manr) from Eurostat. Note differences between
IFRS taxonomy tags and US GAAP.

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
| [**EODHD MCP (Official)**](https://eodhd.com/financial-apis/) | `[GLOBAL]` `[US]` `[BR]` `[EU]` | `freemium` | `Remote https://mcp.eodhd.com/v2/mcp (OAuth 2.1) or /v1/mcp?apikey={KEY}` | 72+ tools: global EOD/bulk/intraday/tick, fundamentals, dividends/splits, US options & Greeks, macro & economic events, calendars, US Treasury & bonds, insider trades, news/tweet sentiment, technicals, and screener. |
| **Massive / Polygon MCP (Official)** | `[US]` | `freemium` | `Hosted mcp.massive.com or local` | US equities, options, FX, crypto market data. |
| [**TradingLookup MCP (Official)**](https://tradinglookup.com/for-ai-agents/) | `[GLOBAL]` `[US]` `[EU]` | `no-auth` | `Remote https://tradinglookup.com/mcp (or /mcp/directory, Streamable HTTP)` | 26 read-only tools (20 on /mcp/directory): prop firm rules & comparisons, retail CFD loss rates, crypto exchange fees & FCA/US access, global exchange market hours, and economic release calendars (CC BY 4.0). |
| [**AI K-Stock Data MCP**](https://aikstockdata.com) | `[KR]` | `no-auth` | `Remote https://mcp.aikstockdata.com/mcp (Streamable HTTP)` | 12 read-only tools: T+1 confirmed KOSPI/KOSDAQ/KONEX closing prices, DART disclosure receipt timestamps (HH:MM + session flag), and filing-derived earnings/valuation metrics for 2,780+ Korean stocks. |
| [**Feel.cash MCP**](https://feel.cash/tokenized-stock-prices/methodology) | `[GLOBAL]` | `no-auth` | `Remote https://api.feel.cash/mcp (Streamable HTTP)` | Indicative onchain buy/sell quotes per share for tokenized equities across issuers, chains, and order sizes ($1k / $10k / $100k). |
| [**GribStream MCP**](https://gribstream.com/mcp) | `[GLOBAL]` `[US]` | `freemium` | `Remote https://gribstream.com/mcp` | Archived and current weather forecasts (temperature, wind, solar irradiance) across NOAA GFS/HRRR, ECMWF, and Met Office models for energy & commodities research. |
| [**Official FRED MCP Connector**](https://fredhelp.stlouisfed.org/fred/data/downloading-data/using-the-fred-mcp-connector/) | `[US]` `[GLOBAL]` | `free-key` | `Remote https://mcp.stlouisfed.org (free FRED MCP Connector account)` | Official St. Louis Fed MCP connector for searching and querying 800,000+ FRED economic time series, metadata, transformations, and graphs. |
| [**Twelve Data MCP (Official)**](https://github.com/twelvedata/mcp) | `[GLOBAL]` `[US]` `[EU]` `[BR]` | `freemium` | `Remote https://mcp.twelvedata.com/mcp (or uvx twelvedata-mcp)` | Global equities, ETFs, forex, crypto, real-time quotes, historical time series, and technical indicators. |
| [**Alpaca MCP Server (Official)**](https://github.com/alpacahq/alpaca-mcp-server) | `[US]` | `freemium` | `uvx alpaca-mcp-server` | US equities, options, and crypto bars, quotes, trades, news, and optional brokerage/paper trading operations. |
