"""Data loading, cleaning, and transformation pipeline for Odisha NFHS-4/5 data.

Reads the unmodified raw Odisha extract from data/raw/odisha_nfhs_districts_raw.csv,
standardizes indicator labels and units, parses numeric values while preserving
official survey reliability flags, assigns thematic categories and Odisha Revenue
Divisions, and writes the analysis-ready table to data/processed/odisha_nfhs_clean.csv.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DISTRICTS_PATH = PROJECT_ROOT / "data" / "raw" / "odisha_nfhs_districts_raw.csv"
PROCESSED_DISTRICTS_PATH = PROJECT_ROOT / "data" / "processed" / "odisha_nfhs_clean.csv"

REQUIRED_RAW_COLUMNS = {
    "state",
    "district",
    "Indicator",
    "NFHS5",
    "NFHS4",
    "Flag_NFHS5",
    "Flag_NFHS4",
}

# Official 3 Revenue Divisions of Odisha (10 districts each = 30 districts total)
DISTRICT_TO_DIVISION: dict[str, str] = {
    # Central Division (HQ: Cuttack)
    "Baleshwar": "Central",
    "Bhadrak": "Central",
    "Cuttack": "Central",
    "Jagatsinghapur": "Central",
    "Jajapur": "Central",
    "Kendrapara": "Central",
    "Khordha": "Central",
    "Mayurbhanj": "Central",
    "Nayagarh": "Central",
    "Puri": "Central",
    # Northern Division (HQ: Sambalpur)
    "Anugul": "Northern",
    "Balangir": "Northern",
    "Bargarh": "Northern",
    "Debagarh": "Northern",
    "Dhenkanal": "Northern",
    "Jharsuguda": "Northern",
    "Kendujhar": "Northern",
    "Sambalpur": "Northern",
    "Subarnapur": "Northern",
    "Sundargarh": "Northern",
    # Southern Division (HQ: Berhampur)
    "Baudh": "Southern",
    "Gajapati": "Southern",
    "Ganjam": "Southern",
    "Kalahandi": "Southern",
    "Kandhamal": "Southern",
    "Koraput": "Southern",
    "Malkangiri": "Southern",
    "Nabarangapur": "Southern",
    "Nuapada": "Southern",
    "Rayagada": "Southern",
}

# Indicators 86-97 share identical text in the raw district extract for Women vs Men.
_GENDER_DISAMBIGUATION: dict[int, str] = {
    86: "Women",
    87: "Women",
    88: "Women",
    89: "Men",
    90: "Men",
    91: "Men",
    92: "Women",
    93: "Women",
    94: "Women",
    95: "Men",
    96: "Men",
    97: "Men",
}

_LOW_SAMPLE_FLAG = "Based on 25-49 unweighted cases"
_SUPPRESSED_FLAG = "Percentage not shown; based on fewer than 25 unweighted cases"


def categorize_indicator(indicator_no: int) -> str:
    """Map an NFHS-5 district factsheet indicator number (1-104) to its domain."""
    ranges = [
        (1, 12, "Population & Household Profile"),
        (13, 19, "Education, Marriage & Hygiene"),
        (20, 31, "Family Planning"),
        (32, 48, "Maternal & Delivery Care"),
        (49, 66, "Child Vaccinations & Diseases"),
        (67, 72, "Infant & Young Child Feeding"),
        (73, 85, "Nutrition & Anaemia"),
        (86, 97, "Adult Blood Sugar & Hypertension"),
        (98, 104, "Cancer Screening & Substance Use"),
    ]
    for low, high, label in ranges:
        if low <= indicator_no <= high:
            return label
    return "Other"


def extract_unit(raw_indicator: str) -> str:
    """Determine measurement unit from the indicator label."""
    if "(%)" in raw_indicator:
        return "%"
    if "(females per 1,000 males)" in raw_indicator:
        return "per 1,000 males"
    if "(Rs.)" in raw_indicator:
        return "Rs."
    return "value"


def clean_indicator_label(raw_indicator: str) -> tuple[int, str]:
    """Parse indicator number and produce a clean, disambiguated label.

    Removes leading index numbers and footnote markers left over from PDF extraction,
    fixes '=' characters that replaced '>=' in blood-pressure thresholds, and adds
    '(Women)' / '(Men)' tags to indicators 86-97.
    """
    match = re.match(r"^\s*(\d+)\.\s*(.+?)\s*$", raw_indicator)
    if not match:
        return -1, raw_indicator.strip()

    indicator_no = int(match.group(1))
    name = match.group(2)

    # Fix PDF-extracted '=' in systolic/diastolic threshold expressions (indicators 93-97)
    name = re.sub(r"\b(Systolic|Diastolic)\s*=\s*(\d+)", r"\1 >=\2", name)

    # Remove trailing footnote numbers right before the unit parenthesis, e.g. 'source1 (%)' or 'diet16, 17  (%)'
    name = re.sub(r"(?<=[A-Za-z\)])\d+(?:,\s*\d+)*\s*(?=\()", " ", name)
    name = re.sub(r"\bknowledge\d+\b", "knowledge", name)
    name = re.sub(r"\s{2,}", " ", name).strip()

    if indicator_no in _GENDER_DISAMBIGUATION:
        group = _GENDER_DISAMBIGUATION[indicator_no]
        name = f"[{group}] {name}"

    return indicator_no, name


def classify_reliability(value: float, raw_flag: str) -> str:
    """Translate raw NFHS survey flag and numeric value into a clear reliability status."""
    flag = (raw_flag or "").strip()
    if flag == _SUPPRESSED_FLAG:
        return "Suppressed (<25 cases)"
    if flag == _LOW_SAMPLE_FLAG:
        return "Low sample (25-49 cases)"
    if pd.isna(value):
        return "Unavailable"
    return "Standard (50+ cases)"


def clean_odisha_nfhs(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Clean and enrich raw Odisha NFHS district factsheet records without mutating input."""
    missing_cols = REQUIRED_RAW_COLUMNS - set(raw_df.columns)
    if missing_cols:
        raise ValueError(f"Missing required columns in raw dataset: {sorted(missing_cols)}")

    df = raw_df.copy()
    df["state"] = df["state"].astype(str).str.strip()
    df["district"] = df["district"].astype(str).str.strip()
    df["raw_indicator"] = df["Indicator"].astype(str).str.strip()

    # Filter defensively to Odisha in case a multi-state file is passed
    df = df[df["state"].str.lower() == "odisha"].copy()

    parsed = df["raw_indicator"].apply(clean_indicator_label)
    df["indicator_no"] = parsed.apply(lambda item: item[0]).astype("int64")
    df["indicator_name"] = parsed.apply(lambda item: item[1])
    df["category"] = df["indicator_no"].apply(categorize_indicator)
    df["unit"] = df["raw_indicator"].apply(extract_unit)
    df["division"] = df["district"].map(DISTRICT_TO_DIVISION).fillna("Unknown")

    # Parse numeric values safely; 'NA' and blanks become NaN
    df["nfhs5"] = pd.to_numeric(df["NFHS5"], errors="coerce").astype("float64")
    df["nfhs4"] = pd.to_numeric(df["NFHS4"], errors="coerce").astype("float64")

    # Preserve original flags verbatim while normalizing 'NA'/empty to ''
    df["flag_nfhs5"] = df["Flag_NFHS5"].fillna("").astype(str).str.strip()
    df.loc[df["flag_nfhs5"].isin(["NA", "nan", "None"]), "flag_nfhs5"] = ""

    df["flag_nfhs4"] = df["Flag_NFHS4"].fillna("").astype(str).str.strip()
    df.loc[df["flag_nfhs4"].isin(["NA", "nan", "None"]), "flag_nfhs4"] = ""

    df["nfhs5_reliability"] = [
        classify_reliability(val, flg) for val, flg in zip(df["nfhs5"], df["flag_nfhs5"])
    ]
    df["nfhs4_reliability"] = [
        classify_reliability(val, flg) for val, flg in zip(df["nfhs4"], df["flag_nfhs4"])
    ]

    # Change from NFHS-4 (2015-16) to NFHS-5 (2019-21); NaN if either period is unavailable
    df["change_nfhs4_to_5"] = (df["nfhs5"] - df["nfhs4"]).round(2)

    # Deduplicate on natural key (district, indicator_no)
    df = df.drop_duplicates(subset=["district", "indicator_no"], keep="first")

    ordered_columns = [
        "state",
        "district",
        "division",
        "indicator_no",
        "indicator_name",
        "category",
        "unit",
        "nfhs5",
        "nfhs4",
        "change_nfhs4_to_5",
        "nfhs5_reliability",
        "nfhs4_reliability",
        "flag_nfhs5",
        "flag_nfhs4",
        "raw_indicator",
    ]
    return (
        df[ordered_columns]
        .sort_values(["district", "indicator_no"], kind="mergesort")
        .reset_index(drop=True)
    )


def build_processed_dataset(
    raw_path: Path | None = None,
    processed_path: Path | None = None,
) -> pd.DataFrame:
    """Read raw CSV, clean it, save to data/processed/, and return the cleaned DataFrame."""
    raw_file = RAW_DISTRICTS_PATH if raw_path is None else raw_path
    processed_file = PROCESSED_DISTRICTS_PATH if processed_path is None else processed_path

    if not raw_file.exists():
        raise FileNotFoundError(
            f"Raw dataset not found at {raw_file}. Place an authorized local Odisha NFHS "
            "extract at data/raw/odisha_nfhs_districts_raw.csv (see README.md), then run "
            "`python src/data_loader.py`."
        )

    raw_df = pd.read_csv(raw_file, dtype=str, keep_default_na=False)
    clean_df = clean_odisha_nfhs(raw_df)

    processed_file.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(processed_file, index=False)
    return clean_df


def load_clean_data(processed_path: Path | None = None) -> pd.DataFrame:
    """Load the processed Odisha dataset, building it from raw data if missing."""
    processed_file = PROCESSED_DISTRICTS_PATH if processed_path is None else processed_path
    if not processed_file.exists():
        return build_processed_dataset(processed_path=processed_file)

    df = pd.read_csv(processed_file, keep_default_na=True)
    df["flag_nfhs5"] = df["flag_nfhs5"].fillna("").astype(str)
    df["flag_nfhs4"] = df["flag_nfhs4"].fillna("").astype(str)
    return df


if __name__ == "__main__":
    cleaned = build_processed_dataset()
    print(f"Saved cleaned dataset to {PROCESSED_DISTRICTS_PATH} with shape {cleaned.shape}")
    print("Districts:", cleaned["district"].nunique(), "| Indicators:", cleaned["indicator_no"].nunique())
    print("NFHS-5 reliability breakdown:\n", cleaned["nfhs5_reliability"].value_counts().to_string())
