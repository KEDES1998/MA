"""Central project paths.

Usage (from a script in 02_code/):
    from utils.paths import RAW_DATA_DIR, lse_base_file

Usage (from a notebook in 03_notebooks/):
    import sys; sys.path.insert(0, "../02_code")
    from utils.paths import RAW_DATA_DIR, lse_base_file
"""
from __future__ import annotations

from pathlib import Path

# --- Root ----------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parents[2]  # .../MA

# --- Data ----------------------------------------------------------------
DATA_DIR = ROOT_DIR / "01_data"
RAW_DATA_DIR = DATA_DIR / "rawData"
RAW_DOC_DIR = RAW_DATA_DIR / "doc"
INTERMEDIATE_DATA_DIR = DATA_DIR / "intermediateData"
PROCESSED_DATA_DIR = DATA_DIR / "processedData"

# --- Code / notebooks ----------------------------------------------------
CODE_DIR = ROOT_DIR / "02_code"
NOTEBOOK_DIR = ROOT_DIR / "03_notebooks"

# --- Output --------------------------------------------------------------
OUTPUT_DIR = ROOT_DIR / "04_output"
FIGURES_DIR = OUTPUT_DIR / "figures"
TABLES_DIR = OUTPUT_DIR / "tables"

# --- Thesis --------------------------------------------------------------
THESIS_DIR = ROOT_DIR / "05_thesis"

# --- LSE waves -----------------------------------------------------------
LSE_YEARS = tuple(range(2008, 2025, 2))  # 2008, 2010, ..., 2024


def _check_year(year: int) -> None:
    if year not in LSE_YEARS:
        raise ValueError(f"{year} is not an LSE wave. Valid: {LSE_YEARS}")


def lse_base_file(year: int) -> Path:
    """Path to the LSE base file of a wave (handles *_BASE.csv vs *_Base.csv)."""
    _check_year(year)
    for suffix in ("Base", "BASE"):
        path = RAW_DATA_DIR / f"LSE{year}_{suffix}.csv"
        if path.exists():
            return path
    raise FileNotFoundError(f"No LSE base file for {year} in {RAW_DATA_DIR}")


def lse_isco_file(year: int) -> Path | None:
    """Path to the separate ISCO-19 (3-digit) file, merge key: id / ID.

    Delivered separately for 2012-2022. Returns None if there is no separate
    file (2008/2010: not available; 2024: isco19v2_3 is already in the base file).
    """
    _check_year(year)
    path = RAW_DATA_DIR / f"LSE{year}_ISCO19v2_3.csv"
    return path if path.exists() else None


def lse_harmonised_file(year: int) -> Path:
    """Harmonised wave (output of 01_load_lse.py)."""
    _check_year(year)
    return INTERMEDIATE_DATA_DIR / f"lse_harmonisiert_{year}.parquet"


def lse_plausi_file(year: int) -> Path:
    """Harmonised wave with plausibility flags (output of 02_plausi.py)."""
    _check_year(year)
    return INTERMEDIATE_DATA_DIR / f"lse_plausi_{year}.parquet"


if __name__ == "__main__":
    print(f"ROOT_DIR: {ROOT_DIR}")
    for year in LSE_YEARS:
        try:
            base = lse_base_file(year).name
        except FileNotFoundError:
            base = "MISSING"
        isco = lse_isco_file(year)
        print(f"{year}: base={base:<20} isco={isco.name if isco else '-'}")
