"""Reproducible local data acquisition helper for Odisha NFHS-4 & NFHS-5 factsheets.

Original Data Publisher & Copyright Holder:
    Ministry of Health and Family Welfare (MoHFW), Government of India, and
    International Institute for Population Sciences (IIPS), Mumbai
    Official portal: https://www.nfhsiips.in/nfhsuser/index.php
    Suggested citation:
        International Institute for Population Sciences (IIPS) and ICF. 2021.
        National Family Health Survey (NFHS-5), 2019–21: India / State & District
        Fact Sheets. Mumbai: IIPS.

Machine-Readable Extraction Software:
    Upstream extraction scripts in jvargh7/nfhs5_factsheets are MIT licensed,
    but that MIT license covers only the extraction software—NOT the underlying
    NFHS survey data, which remains subject to MoHFW/IIPS terms of use
    (personal, educational, or research use; no public redistribution or
    commercial exploitation without prior written permission).

This script does NOT run automatically. Users must pass --confirm-terms after
verifying permitted use for their local environment. Raw CSV files stored under
data/raw/ are gitignored and never redistributed by this repository.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import ssl
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import certifi
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

DISTRICTS_URL = (
    "https://raw.githubusercontent.com/jvargh7/nfhs5_factsheets/"
    "main/data%20for%20analysis/districts.csv"
)
STATES_URL = (
    "https://raw.githubusercontent.com/jvargh7/nfhs5_factsheets/"
    "main/data%20for%20analysis/states.csv"
)

RAW_DISTRICTS_PATH = RAW_DIR / "odisha_nfhs_districts_raw.csv"
RAW_STATES_PATH = RAW_DIR / "odisha_nfhs_state_raw.csv"
ATTRIBUTION_PATH = RAW_DIR / "SOURCE_ATTRIBUTION.md"


def _fetch_csv(url: str, timeout: int = 90) -> pd.DataFrame:
    """Download a CSV from HTTPS using certifi's CA bundle and parse as strings."""
    ctx = ssl.create_default_context(cafile=certifi.where())
    req = urllib.request.Request(url, headers={"User-Agent": "Odisha-Data-Explorer/1.0"})
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        payload = resp.read().decode("utf-8")
    # Keep raw text values intact (including 'NA', flags, and formatting)
    return pd.read_csv(io.StringIO(payload), dtype=str, keep_default_na=False)


def _sha256(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_attribution(districts_rows: int, states_rows: int) -> None:
    """Document the original publisher, citation, license boundary, and checksums."""
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    content = f"""# Dataset Source Attribution & Licensing Notice

## Original Publisher & Official Citation
- **Survey:** National Family Health Survey — NFHS-5 (2019–21) and NFHS-4 (2015–16)
- **Original Publisher:** Ministry of Health and Family Welfare (**MoHFW**), Government of India
- **Nodal Agency:** International Institute for Population Sciences (**IIPS**), Mumbai
- **Official Portal:** https://www.nfhsiips.in/nfhsuser/index.php
- **Odisha Fieldwork Agency (NFHS-5):** Indian Institute of Health Management Research (IIHMR)
- **Suggested Citation:**
  > International Institute for Population Sciences (IIPS) and ICF. 2021. *National Family Health Survey (NFHS-5), 2019–21: India / State & District Fact Sheets*. Mumbai: IIPS.

## Data Licensing vs. Software Licensing
- **NFHS Survey Data:** All intellectual property and ownership rights to the NFHS factsheets and survey data remain with **MoHFW and IIPS**. Under IIPS terms of use, NFHS data is intended for personal, educational, or research use, and public redistribution or commercial use without prior written permission from MoHFW/IIPS is not permitted. **NFHS data is NOT licensed under the MIT License.**
- **Upstream Extraction Software:** Structured CSVs used locally were compiled from official MoHFW/IIPS NFHS-5 Phase 2 PDF compendiums by `jvargh7/nfhs5_factsheets`. That repository's **MIT License applies only to its extraction software/scripts**, not to the underlying NFHS survey figures.
- **Public Repository Policy:** Raw and processed NFHS CSV files are excluded from Git tracking in this repository and are kept strictly on the user's local machine.

## Local Raw Extracts (Unmodified Odisha Slices)
- `odisha_nfhs_districts_raw.csv` ({districts_rows} rows)
  - SHA-256: `{_sha256(RAW_DISTRICTS_PATH)}`
- `odisha_nfhs_state_raw.csv` ({states_rows} rows)
  - SHA-256: `{_sha256(RAW_STATES_PATH)}`
- **Acquired at:** {fetched_at}

## Important Survey Notes & Flags
- `Flag_NFHS5` and `Flag_NFHS4` preserve official NFHS reliability annotations:
  - `( )` / `parentheses`: Estimate is based on **25–49 unweighted cases** (interpret with caution).
  - `*`: Percentage **not shown**; based on **fewer than 25 unweighted cases**.
  - `NA` / missing: Data not available in the factsheet.
- Raw files placed locally under `data/raw/` are never modified by `src/data_loader.py`.
"""
    ATTRIBUTION_PATH.write_text(content, encoding="utf-8")


def acquire(force: bool = False, confirm_terms: bool = False) -> tuple[Path, Path]:
    """Fetch upstream NFHS-5 CSVs locally after explicit confirmation of permitted use."""
    if not confirm_terms:
        raise RuntimeError(
            "Download aborted: pass --confirm-terms after confirming that your local use "
            "complies with MoHFW/IIPS terms (personal, educational, or research use; no "
            "public redistribution or commercial exploitation)."
        )

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    if not force and RAW_DISTRICTS_PATH.exists() and RAW_STATES_PATH.exists():
        print("Raw Odisha files already exist; skipping download (pass --force to refresh).")
        return RAW_DISTRICTS_PATH, RAW_STATES_PATH

    print("Downloading district factsheets for local use...")
    districts_df = _fetch_csv(DISTRICTS_URL)
    odisha_districts = districts_df[
        districts_df["state"].str.strip().str.lower() == "odisha"
    ].copy()
    odisha_districts.to_csv(RAW_DISTRICTS_PATH, index=False)

    print("Downloading state factsheets for local use...")
    states_df = _fetch_csv(STATES_URL)
    odisha_state = states_df[
        states_df["state"].str.strip().str.lower() == "odisha"
    ].copy()
    odisha_state.to_csv(RAW_STATES_PATH, index=False)

    _write_attribution(len(odisha_districts), len(odisha_state))
    print(
        f"Saved {len(odisha_districts)} district rows and "
        f"{len(odisha_state)} state rows to {RAW_DIR}"
    )
    return RAW_DISTRICTS_PATH, RAW_STATES_PATH


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Locally acquire raw Odisha NFHS-4/5 datasets for personal/educational use."
    )
    parser.add_argument(
        "--confirm-terms",
        action="store_true",
        help="Confirm compliance with MoHFW/IIPS personal/educational/research use terms.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download and overwrite existing files in data/raw/.",
    )
    args = parser.parse_args()
    acquire(force=args.force, confirm_terms=args.confirm_terms)


if __name__ == "__main__":
    main()
