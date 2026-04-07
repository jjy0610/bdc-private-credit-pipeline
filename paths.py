# src/paths.py
from pathlib import Path

# ========= Project root =========
# ROOT = Path(__file__).resolve().parents[1]   # final/
ROOT = Path(__file__).resolve().parent 

# ========= Data =========
DATA_DIR = ROOT / "data"
PROCESSED_DIR = DATA_DIR / "processed"

# ========= Cache (downloader outputs) =========
CACHE_DIR = ROOT / "cache"
METADATA_CSV = CACHE_DIR / "all_metadata.csv"
FAILURES_CSV = CACHE_DIR / "download_failures.csv"

def cik_cache_dir(cik: str) -> Path:
    """cache/{cik}/ (HTML filings live here)."""
    return CACHE_DIR / str(cik)

# ========= iXBRL outputs (new) =========
IXBRL_DIR = DATA_DIR / "ixbrl"
IXBRL_RAW_XML_DIR = IXBRL_DIR / "raw_xml"
IXBRL_PER_FILE_DIR = IXBRL_DIR / "per_file"

IXBRL_COMBINED_DIR = IXBRL_DIR / "combined"
IXBRL_WIDE_ALL_CSV = IXBRL_COMBINED_DIR / "wide_all.csv"

IXBRL_CLEANED_DIR = IXBRL_DIR / "cleaned"
IXBRL_PANEL_CSV = IXBRL_CLEANED_DIR / "panel_clean.csv"

IXBRL_METADATA_AUGMENTED_CSV = IXBRL_DIR / "metadata_augmented.csv"

# ========= Stage 1 outputs (preprocessor final output) =========
BDC_FILINGS_CSV  = PROCESSED_DIR / "BDC_filings_2001_present.csv"
BDC_INTERVALS_CSV = PROCESSED_DIR / "BDC_intervals.csv"
IXBRL_CLEAN_CSV  = PROCESSED_DIR / "ixbrl_clean.csv"

# ========= Stage 2 output (ixbrl cleaning pipeline) =========
IXBRL_CLEANED_OUT_CSV = PROCESSED_DIR / "ixbrl_cleaned_out.csv"
# ========= Reference data =========
FX_CSV   = PROCESSED_DIR / "FX.csv"
SOFR_CSV = PROCESSED_DIR / "SOFR.csv"

# ========= Stage 3 output (seniority + sector enrichment) =========
ENRICHED_CSV = PROCESSED_DIR / "ixbrl_with_seniority_sector.csv"

# ========= Stage 4 outputs (index construction) =========
OUTPUTS_DIR   = ROOT / "outputs"
INDEX_DIR     = OUTPUTS_DIR / "index"
PLOTS_DIR     = OUTPUTS_DIR / "plots"
CDLI_BENCHMARK_CSV  = PROCESSED_DIR / "CDLI_benchmark.csv"
INTEREST_RATES_XLSX = PROCESSED_DIR / "interest_rates.xlsx"


def ensure_dirs() -> None:
    for p in [
        DATA_DIR,
        PROCESSED_DIR,
        CACHE_DIR,
        IXBRL_RAW_XML_DIR,
        IXBRL_PER_FILE_DIR,
        IXBRL_COMBINED_DIR,
        IXBRL_CLEANED_DIR,
        OUTPUTS_DIR,
        INDEX_DIR, 
        PLOTS_DIR,
    ]:
        p.mkdir(parents=True, exist_ok=True)
