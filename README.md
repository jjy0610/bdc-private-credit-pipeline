# Private Credit Data Pipeline & Index Construction

A complete end-to-end system that scrapes SEC EDGAR iXBRL filings from Business Development Companies (BDCs), extracts loan-level data from Schedule of Investment tables, cleans and enriches the data, and constructs a flow-based private credit market index with downstream analysis.

The system is intentionally split into two layers:

- **Data pipeline** (`run_pipeline.py` + `scripts/`) — reproducible, CLI-driven, produces a clean loan-level dataset
- **Analysis layer** (`notebooks/index_construction_pipeline.ipynb`) — index construction, return decomposition, benchmark comparison, and visualizations

---

## Pipeline Overview

```
                        DATA PIPELINE
                        ─────────────
SEC EDGAR (master.idx + submissions JSON)
   ↓
BDC universe construction (N-54A / N-54C filings)
   ↓
10-K / 10-Q filing download (iXBRL filings only)
   ↓
iXBRL parsing (typed contexts + facts → wide table)
   ↓
Preprocess & normalize (prefix merge, quarter labels, scaling)
   ↓  ixbrl_clean.csv
Interest rate cleaning (spread/rate normalization, SOFR estimation)
   ↓  ixbrl_cleaned_out.csv          ← final pipeline output
Seniority + sector enrichment (rules-based + optional LLM)
   ↓  ixbrl_with_seniority_sector.csv  ← optional, for subindices only

                        ANALYSIS LAYER
                        ──────────────
Index construction & return decomposition
   ↓
Benchmark comparison (CDLI / CDLI-S)
   ↓
Outputs: index levels, plots, tracking error metrics
```

---

## Project Structure

```
private-credit-index/
│
├── run_pipeline.py                    # Master pipeline runner (Stages 1–2)
├── paths.py                           # Single source of truth for all file paths
├── requirements.txt
├── .gitignore
│
├── pipelines/                         # Core reusable modules (not executed directly)
│   ├── bdc.py                         # Stage 1: BDC universe from master.idx
│   ├── filings.py                     # Stage 1: SEC submissions → download filings
│   ├── ixbrl_parser.py                # Stage 1: Parse iXBRL XML → wide table
│   ├── preprocessor.py                # Stage 1: Normalize wide table
│   ├── ixbrl_utils.py                 # Stage 2: Interest rate cleaning utilities
│   ├── get_seniority_debttype.py      # Stage 3: Seniority + sector enrichment (optional)
│   ├── index_construction.py          # Stage 4: Index construction functions
│   └── helpers.py                     # Shared utilities (quarter label helpers)
│
├── scripts/                           # CLI entry points, one per pipeline stage
│   ├── run_bdc_universe.py            # Stage 1a
│   ├── run_downloader.py              # Stage 1b
│   ├── run_ixbrl_parser.py            # Stage 1c
│   ├── run_preprocessor.py            # Stage 1d
│   └── run_ixbrl_pipeline.py          # Stage 2
│
├── notebooks/
│   └── index_construction_pipeline.ipynb  # Analysis layer (Stage 3 optional + Stage 4)
│
├── data/
│   ├── processed/                     # Pipeline outputs — not committed to git
│   │   ├── BDC_filings_2001_present.csv
│   │   ├── BDC_intervals.csv
│   │   ├── ixbrl_clean.csv            # Stage 1 final output
│   │   ├── ixbrl_cleaned_out.csv      # Stage 2 final output
│   │   ├── ixbrl_with_seniority_sector.csv  # Stage 3 output (optional)
│   │   ├── FX.csv                     # Reference: quarterly FX rates
│   │   ├── SOFR.csv                   # Reference: SOFR time series
│   │   ├── cdli.csv                   # Reference: CDLI benchmark
│   │   ├── cdli-s.csv                 # Reference: CDLI-S benchmark (senior loans)
│   │   └── Search.xlsx                # Reference: SOFR/EFFR interest rate data
│   └── ixbrl/
│       ├── raw_xml/                   # Downloaded XBRL instance documents
│       ├── per_file/                  # Optional per-filing outputs (off by default)
│       └── combined/
│           ├── wide_all.csv           # Combined parsed iXBRL wide table
│           └── ixbrl_parse_failures.csv
│
├── cache/                             # Raw SEC downloads — not committed to git
│   ├── {CIK}/
│   │   └── {accession}.{ext}
│   ├── all_metadata.csv
│   └── download_failures.csv
│
└── outputs/                           # Generated charts and index tables
    ├── index/
    └── plots/
```

> `data/`, `cache/`, and `outputs/` are excluded from version control via `.gitignore`. Reference files (`FX.csv`, `SOFR.csv`, `cdli.csv`, etc.) are available in `Final Data.zip`.

---

## Quick Start

### Run the full data pipeline

```bash
python run_pipeline.py --user-agent "Your Name your.email@domain.com" --mode full
```

Runs all pipeline stages in order (Stages 1a through 2) and produces the final cleaned loan-level dataset at `data/processed/ixbrl_cleaned_out.csv`.

### Run in test mode (single CIK, fast)

```bash
python run_pipeline.py --user-agent "Your Name your.email@domain.com" --mode test
```

Downloads one BDC company, parses up to 20 filings, and verifies the pipeline runs end-to-end without processing the full universe. Use this to confirm your environment is set up correctly before running full mode.

### Run individual stages

Each script accepts CLI arguments and can be run independently:

```bash
python scripts/run_bdc_universe.py  --user-agent "Your Name your.email@domain.com"
python scripts/run_downloader.py    --user-agent "Your Name your.email@domain.com" --mode full
python scripts/run_ixbrl_parser.py  --user-agent "Your Name your.email@domain.com" --mode full
python scripts/run_preprocessor.py  --mode full
python scripts/run_ixbrl_pipeline.py
```

### Run the analysis layer

Once the pipeline has produced `ixbrl_cleaned_out.csv`, open the notebook:

```
notebooks/index_construction_pipeline.ipynb
```

Set `user_agent` and `flag_llm` in the config cell, then run cells in order.

---

## Stage-by-Stage Reference

### Stage 1 — SEC EDGAR scraping & preprocessing

Constructs the BDC universe, downloads all 10-K/10-Q iXBRL filings, parses Schedule of Investment tables, and produces a normalized analysis-ready dataset.

**Stage 1a — BDC universe** (`scripts/run_bdc_universe.py`)

Scans EDGAR `master.idx` files year by year, filters N-54A (BDC registration) and N-54C (BDC deregistration) forms, and derives active BDC intervals per CIK.

```bash
python scripts/run_bdc_universe.py --user-agent "Name email" --start-year 2001 --end-year 2025
```

Outputs: `data/processed/BDC_filings_2001_present.csv`, `data/processed/BDC_intervals.csv`

**Stage 1b — filing downloader** (`scripts/run_downloader.py`)

Fetches SEC submissions JSON for each CIK and downloads primary filing documents into `cache/`. Supports incremental resume (`only_new=True`) and failure retry.

```bash
python scripts/run_downloader.py --user-agent "Name email" --mode full
python scripts/run_downloader.py --user-agent "Name email" --mode retry_failed
```

Outputs: `cache/{CIK}/{accession}.htm`, `cache/all_metadata.csv`

**Stage 1c — iXBRL parser** (`scripts/run_ixbrl_parser.py`)

Locates the extracted XBRL instance document for each filing, extracts typed-member contexts matching the report date, and builds a wide table keyed by `context_id`. Already-parsed `(cik, accession)` pairs are skipped automatically on resume.

```bash
python scripts/run_ixbrl_parser.py --user-agent "Name email" --mode full
python scripts/run_ixbrl_parser.py --user-agent "Name email" --mode retry_failed
```

Output: `data/ixbrl/combined/wide_all.csv`

**Stage 1d — preprocessor** (`scripts/run_preprocessor.py`)

Merges namespace-prefixed columns (`us-gaap:Foo`, `dei:Foo` → `Foo`), adds calendar quarter labels, filters by quarter range, classifies context types (`terms_only`, `amounts_only`, `mixed`, `empty`), and normalizes interest rate scales. Adds `*_normalized` and `*_scale_flag` columns.

```bash
python scripts/run_preprocessor.py --mode full
python scripts/run_preprocessor.py --mode test   # 2024Q1–2024Q2, with diagnostics
```

Output: `data/processed/ixbrl_clean.csv`

**Runner modes summary:**

| Mode | Behavior |
|---|---|
| `test` | Single CIK, narrow date window, fast end-to-end verification |
| `full` | Full BDC universe with incremental resume |
| `retry_failed` | Retries only previously failed filings |

---

### Stage 2 — Interest rate cleaning (`scripts/run_ixbrl_pipeline.py`)

A rule-based cleaning pipeline for interest rates, spreads, currency normalization, and SOFR-based rate estimation. Every change is explicitly recorded in audit columns — no black-box imputation.

```bash
python scripts/run_ixbrl_pipeline.py
```

**Input:** `data/processed/ixbrl_clean.csv`
**Output:** `data/processed/ixbrl_cleaned_out.csv`

**Cleaning steps applied in order:**

1. Normalize interest rates and spreads to consistent decimal form
2. Convert monetary values to USD using quarterly FX rates
3. Classify fixed vs floating rate investments
4. Apply deterministic cleaning passes to fix rate/spread misplacements
5. Resolve partially-missing configurations (enforce PIC + PIK = IR)
6. Estimate missing rates using 3M SOFR for USD-denominated loans

**Key audit columns added:**

| Column | Description |
|---|---|
| `*_normalized` | Cleaned numeric version of raw rate/spread fields |
| `change_tracker` | Pipe-delimited log of every applied fix |
| `check_1` | Resolved / unresolved status per row |
| `check_2` | Which rate components are present |
| `check_3` | SOFR estimation quality flags |
| `estimate` | SOFR-based estimated rate (when applicable) |

**Design principles:** rule-based, conservative (prefer tagging over aggressive fixing), fully auditable, modular. Missing currency defaults to USD. Floating-point tolerance: `1e-6`.

---

### Stage 3 — Seniority & sector enrichment (optional)

Enriches the loan-level dataset with instrument seniority and sector classifications. Only required for senior loan subindices or sector subindices — skip for the main index.

Run via the notebook (seniority section) with `flag_llm = True`, or set `flag_llm = False` to skip.

**Input:** `data/processed/ixbrl_cleaned_out.csv`
**Output:** `data/processed/ixbrl_with_seniority_sector.csv`

**How it works:**

1. Rules-based seniority classifier derives `instrument_seniority` from `investment_identifier` — no LLM required
2. Rules-based sector mapping resolves most borrower names without the LLM
3. An optional OpenAI LLM step resolves remaining `Other / Unknown` borrowers in batches
4. LLM output is accepted only when `sector_llm_conf >= conf_thresh`

**Configuration:**

| Parameter | Default | Description |
|---|---|---|
| `conf_thresh` | `0.90` | LLM acceptance threshold (lower = more coverage, higher = more precision) |
| `llm_model` | `gpt-4.1` | OpenAI model |
| `batch_size` | `32` | Borrower names per LLM call |

---

### Stage 4 — Index construction & analysis (notebook only)

Constructs a flow-based private credit market return index, decomposes returns by component, and compares against the CDLI benchmark. Runs entirely in `notebooks/index_construction_pipeline.ipynb`.

**Input:** `data/processed/ixbrl_cleaned_out.csv` (or enriched CSV for subindices)

**Pipeline functions in execution order:**

| Function | Description |
|---|---|
| `load_and_prepare_investment_data()` | Load into Polars, cast fields, create FV/COST/PAR/rate aliases |
| `compute_final_interest_rates()` | Infer missing PIC/PIK/IR components |
| `compute_position_level_flows()` | Lagged FV, fair value changes, cash/PIK income, position returns |
| `compute_market_weights()` | Investment-level market weights by lagged fair value |
| `aggregate_return_decomposition()` | Quarterly price / PIC / PIK return contributions |
| `plot_quarterly_return_decomposition()` | Stacked bar chart of return decomposition |
| `compute_flow_based_market_index()` | Cumulative market-level index (base = 100) |
| `plot_index_vs_cdli_returns()` | Index vs CDLI benchmark quarterly returns |
| `compute_annualized_return_and_vol()` | Geometric annualized return and volatility |
| `compute_tracking_error()` | Correlation and tracking error vs CDLI |
| `plot_index_cdli_sofr()` | Joint plot of index, CDLI, and SOFR rate context |

**Subindex support:** filter `df` by `sector` or `instrument_seniority` before `compute_market_weights()` to produce sector or seniority subindices. Compare the senior loan subindex against `cdli-s.csv`.

**Implementation:** Polars for performance on large panels, Pandas for interoperability, Matplotlib for publication-ready charts. All calculations at quarterly frequency. Returns are flow-based, not price-only.

---

## Setup

### Requirements

Python 3.9 or later is recommended.

```bash
pip install -r requirements.txt
```

Key packages: `pandas`, `polars`, `numpy`, `requests`, `beautifulsoup4`, `lxml`, `pyarrow`, `matplotlib`, `openpyxl`, `openai` (Stage 3 only)

### SEC EDGAR user agent

The SEC requires a descriptive `User-Agent` string (name + email) for all API requests. Pass it via the `--user-agent` flag:

```bash
python run_pipeline.py --user-agent "Jane Smith jane@university.edu" --mode full
```

### OpenAI API key (Stage 3 only)

```bash
export OPENAI_API_KEY="your_key_here"
```

Add `.env` to `.gitignore`. Never commit API keys to the repository.

---

## Data Sources

| File | Source | Notes |
|---|---|---|
| SEC EDGAR filings | https://www.sec.gov | Fetched via API — not committed |
| `FX.csv` | Quarterly FX rates | Required for Stage 2 currency conversion |
| `SOFR.csv` | Federal Reserve / FRED | Required for Stage 2 rate estimation |
| `cdli.csv` | Cliffwater Direct Lending Index | Stage 4 main benchmark |
| `cdli-s.csv` | Cliffwater Senior Loan Index | Stage 4 senior loan subindex benchmark |
| `Search.xlsx` | SOFR / EFFR daily rates | Stage 4 interest rate context plots |

Reference files are available in `Final Data.zip`. SEC filing data is reproduced by running the pipeline from scratch.

---

## paths.py — centralized path definitions

All file paths are defined in `paths.py` at the project root. Nothing is hardcoded elsewhere. Import from it in any script or module:

```python
from paths import IXBRL_CLEAN_CSV, IXBRL_CLEANED_OUT_CSV, FX_CSV
```

| Constant | Resolves to |
|---|---|
| `IXBRL_CLEAN_CSV` | `data/processed/ixbrl_clean.csv` |
| `IXBRL_CLEANED_OUT_CSV` | `data/processed/ixbrl_cleaned_out.csv` |
| `ENRICHED_CSV` | `data/processed/ixbrl_with_seniority_sector.csv` |
| `BDC_INTERVALS_CSV` | `data/processed/BDC_intervals.csv` |
| `METADATA_CSV` | `cache/all_metadata.csv` |
| `FX_CSV` | `data/processed/FX.csv` |
| `SOFR_CSV` | `data/processed/SOFR.csv` |
| `CDLI_BENCHMARK_CSV` | `data/processed/cdli.csv` |
| `CDLI_S_CSV` | `data/processed/cdli-s.csv` |
| `INTEREST_RATES_XLSX` | `data/processed/Search.xlsx` |
