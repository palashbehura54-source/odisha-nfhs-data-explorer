"""Unit and data-integrity tests for src.data_loader."""

from __future__ import annotations

import math

from pathlib import Path

import pandas as pd
import pytest

from src.data_loader import (
    DISTRICT_TO_DIVISION,
    build_processed_dataset,
    classify_reliability,
    clean_indicator_label,
    clean_odisha_nfhs,
    load_clean_data,
)


def test_clean_indicator_label_disambiguates_and_removes_footnotes() -> None:
    no_1, label_1 = clean_indicator_label(
        "8. Population living in households with an improved drinking-water source1 (%)"
    )
    assert no_1 == 8
    assert label_1 == "Population living in households with an improved drinking-water source (%)"

    no_86, label_86 = clean_indicator_label("86. Blood sugar level - high (141-160 mg/dl)23 (%)")
    no_89, label_89 = clean_indicator_label("89. Blood sugar level - high (141-160 mg/dl)23 (%)")
    assert no_86 == 86 and label_86.startswith("[Women] ")
    assert no_89 == 89 and label_89.startswith("[Men] ")
    assert label_86 != label_89

    no_94, label_94 = clean_indicator_label(
        "94. Elevated blood pressure (Systolic =140 mm of Hg and/or Diastolic =90 mm of Hg) or taking medicine to control blood pressure (%)"
    )
    assert no_94 == 94
    assert "Systolic >=140" in label_94
    assert "Diastolic >=90" in label_94


def test_classify_reliability_preserves_survey_meaning() -> None:
    assert classify_reliability(72.5, "NA") == "Standard (50+ cases)"
    assert (
        classify_reliability(41.2, "Based on 25-49 unweighted cases")
        == "Low sample (25-49 cases)"
    )
    assert (
        classify_reliability(
            float("nan"), "Percentage not shown; based on fewer than 25 unweighted cases"
        )
        == "Suppressed (<25 cases)"
    )
    assert classify_reliability(float("nan"), "NA") == "Unavailable"


def test_clean_odisha_nfhs_preserves_flags_dedupes_and_computes_change() -> None:
    sample_raw = pd.DataFrame(
        [
            {
                "state": "Odisha",
                "district": "Khordha",
                "Indicator": "10. Households using clean fuel for cooking3 (%)",
                "NFHS5": "55.0",
                "NFHS4": "35.0",
                "Flag_NFHS5": "NA",
                "Flag_NFHS4": "NA",
            },
            # Duplicate of the first row that should be deduplicated
            {
                "state": "Odisha",
                "district": "Khordha",
                "Indicator": "10. Households using clean fuel for cooking3 (%)",
                "NFHS5": "99.9",
                "NFHS4": "99.9",
                "Flag_NFHS5": "NA",
                "Flag_NFHS4": "NA",
            },
            {
                "state": "Odisha",
                "district": "Malkangiri",
                "Indicator": "63. Children with diarrhoea in the 2 weeks preceding the survey who received zinc (%)",
                "NFHS5": "NA",
                "NFHS4": "28.4",
                "Flag_NFHS5": "Percentage not shown; based on fewer than 25 unweighted cases",
                "Flag_NFHS4": "Based on 25-49 unweighted cases",
            },
            # Non-Odisha row should be filtered out
            {
                "state": "Bihar",
                "district": "Patna",
                "Indicator": "10. Households using clean fuel for cooking3 (%)",
                "NFHS5": "40.0",
                "NFHS4": "20.0",
                "Flag_NFHS5": "NA",
                "Flag_NFHS4": "NA",
            },
        ]
    )

    cleaned = clean_odisha_nfhs(sample_raw)
    assert len(cleaned) == 2
    assert set(cleaned["district"]) == {"Khordha", "Malkangiri"}

    khordha = cleaned[cleaned["district"] == "Khordha"].iloc[0]
    assert khordha["nfhs5"] == 55.0
    assert khordha["change_nfhs4_to_5"] == 20.0
    assert khordha["division"] == "Central"
    assert khordha["nfhs5_reliability"] == "Standard (50+ cases)"

    malkangiri = cleaned[cleaned["district"] == "Malkangiri"].iloc[0]
    assert math.isnan(malkangiri["nfhs5"])
    assert math.isnan(malkangiri["change_nfhs4_to_5"])
    assert malkangiri["nfhs5_reliability"] == "Suppressed (<25 cases)"
    assert malkangiri["nfhs4_reliability"] == "Low sample (25-49 cases)"
    assert malkangiri["flag_nfhs5"] != ""


def test_clean_odisha_nfhs_raises_on_missing_columns() -> None:
    bad_df = pd.DataFrame([{"state": "Odisha", "district": "Puri"}])
    with pytest.raises(ValueError, match="Missing required columns"):
        clean_odisha_nfhs(bad_df)


def test_build_processed_dataset_roundtrip_and_missing_raw_error(tmp_path: Path) -> None:
    # Verify all 30 official Odisha districts map cleanly without 'Unknown'
    assert len(DISTRICT_TO_DIVISION) == 30
    assert set(DISTRICT_TO_DIVISION.values()) == {"Central", "Northern", "Southern"}

    raw_csv = tmp_path / "raw_odisha.csv"
    processed_csv = tmp_path / "clean_odisha.csv"

    with pytest.raises(FileNotFoundError, match="Raw dataset not found"):
        build_processed_dataset(raw_path=raw_csv, processed_path=processed_csv)

    sample_rows = pd.DataFrame(
        [
            {
                "state": "Odisha",
                "district": "Khordha",
                "Indicator": "9. Population living in households that use an improved sanitation facility2 (%)",
                "NFHS5": "73.2",
                "NFHS4": "48.3",
                "Flag_NFHS5": "NA",
                "Flag_NFHS4": "NA",
            },
            {
                "state": "Odisha",
                "district": "Sambalpur",
                "Indicator": "39. Average out-of-pocket expenditure per delivery in a public health facility (Rs.)",
                "NFHS5": "3500",
                "NFHS4": "NA",
                "Flag_NFHS5": "Based on 25-49 unweighted cases",
                "Flag_NFHS4": "NA",
            },
            {
                "state": "Odisha",
                "district": "Koraput",
                "Indicator": "3. Sex ratio of the total population (females per 1,000 males)",
                "NFHS5": "1040",
                "NFHS4": "1032",
                "Flag_NFHS5": "NA",
                "Flag_NFHS4": "NA",
            },
        ]
    )
    sample_rows.to_csv(raw_csv, index=False)

    built = build_processed_dataset(raw_path=raw_csv, processed_path=processed_csv)
    assert processed_csv.exists()
    assert built.shape == (3, 15)
    assert "Unknown" not in set(built["division"])
    assert list(built["unit"]) == ["%", "per 1,000 males", "Rs."]

    loaded = load_clean_data(processed_path=processed_csv)
    assert loaded.shape == (3, 15)
    assert loaded.loc[loaded["district"] == "Sambalpur", "nfhs5_reliability"].iloc[0] == "Low sample (25-49 cases)"
