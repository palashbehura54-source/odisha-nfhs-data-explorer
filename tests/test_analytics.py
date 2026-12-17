"""Unit tests for src.analytics."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from src.analytics import (
    compute_division_summary,
    compute_indicator_summary,
    compute_pair_correlation,
    compute_verified_findings,
    filter_dataset,
    format_metric_value,
    top_movers,
)


def _sample_clean_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "district": "Khordha",
                "division": "Central",
                "indicator_name": "Clean fuel (%)",
                "category": "Population & Household Profile",
                "unit": "%",
                "nfhs5": 60.0,
                "nfhs4": 40.0,
                "change_nfhs4_to_5": 20.0,
                "nfhs5_reliability": "Standard (50+ cases)",
            },
            {
                "district": "Puri",
                "division": "Central",
                "indicator_name": "Clean fuel (%)",
                "category": "Population & Household Profile",
                "unit": "%",
                "nfhs5": 45.0,
                "nfhs4": 30.0,
                "change_nfhs4_to_5": 15.0,
                "nfhs5_reliability": "Low sample (25-49 cases)",
            },
            {
                "district": "Kalahandi",
                "division": "Southern",
                "indicator_name": "Clean fuel (%)",
                "category": "Population & Household Profile",
                "unit": "%",
                "nfhs5": 25.0,
                "nfhs4": 15.0,
                "change_nfhs4_to_5": 10.0,
                "nfhs5_reliability": "Standard (50+ cases)",
            },
            {
                "district": "Malkangiri",
                "division": "Southern",
                "indicator_name": "Clean fuel (%)",
                "category": "Population & Household Profile",
                "unit": "%",
                "nfhs5": float("nan"),
                "nfhs4": 10.0,
                "change_nfhs4_to_5": float("nan"),
                "nfhs5_reliability": "Suppressed (<25 cases)",
            },
            # Second indicator for correlation testing
            {
                "district": "Khordha",
                "division": "Central",
                "indicator_name": "Female schooling (%)",
                "category": "Population & Household Profile",
                "unit": "%",
                "nfhs5": 85.0,
                "nfhs4": 80.0,
                "change_nfhs4_to_5": 5.0,
                "nfhs5_reliability": "Standard (50+ cases)",
            },
            {
                "district": "Puri",
                "division": "Central",
                "indicator_name": "Female schooling (%)",
                "category": "Population & Household Profile",
                "unit": "%",
                "nfhs5": 75.0,
                "nfhs4": 70.0,
                "change_nfhs4_to_5": 5.0,
                "nfhs5_reliability": "Standard (50+ cases)",
            },
            {
                "district": "Kalahandi",
                "division": "Southern",
                "indicator_name": "Female schooling (%)",
                "category": "Population & Household Profile",
                "unit": "%",
                "nfhs5": 55.0,
                "nfhs4": 50.0,
                "change_nfhs4_to_5": 5.0,
                "nfhs5_reliability": "Standard (50+ cases)",
            },
        ]
    )


def test_filter_dataset_with_division_and_reliability() -> None:
    df = _sample_clean_df()
    central_std = filter_dataset(df, divisions=["Central"], exclude_low_sample=True)
    assert set(central_std["district"]) == {"Khordha", "Puri"}
    # Puri is excluded for Clean fuel (%) due to Low sample, kept for Female schooling (%)
    assert len(central_std[central_std["indicator_name"] == "Clean fuel (%)"]) == 1


def test_compute_indicator_summary() -> None:
    df = _sample_clean_df()
    summary = compute_indicator_summary(df, "Clean fuel (%)")
    assert summary["count"] == 3
    assert summary["mean_nfhs5"] == pytest.approx((60.0 + 45.0 + 25.0) / 3, abs=1e-6)
    assert summary["median_nfhs5"] == 45.0
    assert summary["top_district"] == "Khordha"
    assert summary["top_value"] == 60.0
    assert summary["bottom_district"] == "Kalahandi"
    assert summary["bottom_value"] == 25.0
    assert summary["low_sample_count"] == 1

    empty = compute_indicator_summary(df, "Does not exist")
    assert empty["count"] == 0
    assert math.isnan(empty["mean_nfhs5"])


def test_compute_division_summary_and_top_movers() -> None:
    df = _sample_clean_df()
    div = compute_division_summary(df, "Clean fuel (%)")
    assert list(div["division"]) == ["Central", "Southern"]
    central_row = div[div["division"] == "Central"].iloc[0]
    assert central_row["mean_nfhs5"] == 52.5
    assert central_row["mean_change"] == 17.5

    movers = top_movers(df, "Clean fuel (%)", n=2, ascending=False)
    assert list(movers["district"]) == ["Khordha", "Puri"]


def test_compute_pair_correlation() -> None:
    df = _sample_clean_df()
    merged, corr = compute_pair_correlation(df, "Female schooling (%)", "Clean fuel (%)")
    assert len(merged) == 3
    assert corr is not None and corr > 0.99


def test_format_metric_value_distinguishes_units_and_pp() -> None:
    assert format_metric_value(59.65, "%") == "59.6%" or format_metric_value(59.65, "%") == "59.7%"
    assert format_metric_value(31.18, "%", is_change=True) == "+31.2 pp"
    assert format_metric_value(-3.12, "%", is_change=True) == "-3.1 pp"
    assert format_metric_value(3150.0, "Rs.") == "Rs. 3,150"
    assert format_metric_value(1012.0, "per 1,000 males") == "1,012 / 1,000"
    assert format_metric_value(float("nan"), "%") == "N/A"


def test_compute_verified_findings_on_synthetic_fixture() -> None:
    districts = [
        ("Khordha", "Central", 72.0, 42.0, 92.0, 56.0, 97.0, 90.0, 22.0, 25.0, 58.0, 42.0, 60.0, 50.0, 42.0, 40.0, 12.0, 14.0),
        ("Cuttack", "Central", 68.0, 38.0, 88.0, 52.0, 96.0, 89.0, 24.0, 27.0, 60.0, 44.0, 61.0, 51.0, 38.0, 36.0, 14.0, 16.0),
        ("Sambalpur", "Northern", 62.0, 32.0, 82.0, 46.0, 93.0, 85.0, 32.0, 35.0, 65.0, 47.0, 64.0, 53.0, 34.0, 31.0, 18.0, 20.0),
        ("Bargarh", "Northern", 60.0, 30.0, 80.0, 44.0, 92.0, 84.0, 34.0, 37.0, 67.0, 49.0, 66.0, 54.0, 32.0, 29.0, 20.0, 22.0),
        ("Koraput", "Southern", 42.0, 18.0, 64.0, 28.0, 86.0, 78.0, 40.0, 43.0, 72.0, 54.0, 68.0, 56.0, 22.0, 20.0, 30.0, 32.0),
        ("Malkangiri", "Southern", 44.0, 20.0, 62.0, 24.0, 84.0, 76.0, 44.0, 46.0, 76.0, 58.0, 70.0, 58.0, 16.0, 14.0, 36.0, 38.0),
    ]
    rows = []
    indicator_specs = [
        (9, "Population living in households that use an improved sanitation facility (%)", 2, 3),
        (19, "Women age 15-24 years who use hygienic methods of protection during their menstrual period (%)", 4, 5),
        (42, "Institutional births (%)", 6, 7),
        (73, "Children under 5 years who are stunted (height-for-age) (%)", 8, 9),
        (81, "Children age 6-59 months who are anaemic (<11.0 g/dl) (%)", 10, 11),
        (84, "All women age 15-49 years who are anaemic (%)", 12, 13),
        (15, "Women with 10 or more years of schooling (%)", 14, 15),
        (16, "Women age 20-24 years married before age 18 years (%)", 16, 17),
    ]
    for rec in districts:
        dist, div = rec[0], rec[1]
        for ind_no, ind_name, idx5, idx4 in indicator_specs:
            v5, v4 = rec[idx5], rec[idx4]
            rows.append(
                {
                    "district": dist,
                    "division": div,
                    "indicator_no": ind_no,
                    "indicator_name": ind_name,
                    "category": "Synthetic",
                    "unit": "%",
                    "nfhs5": float(v5),
                    "nfhs4": float(v4),
                    "change_nfhs4_to_5": float(v5 - v4),
                    "nfhs5_reliability": "Standard (50+ cases)",
                    "nfhs4_reliability": "Standard (50+ cases)",
                }
            )
    df = pd.DataFrame(rows)
    findings = compute_verified_findings(df)
    assert len(findings) == 4
    for item in findings:
        assert item["title"]
        assert item["summary"]
        assert item["evidence"]
        assert "nan" not in item["summary"].lower()
    # Sanitation gain: mean (30+30+30+30+24+24)/6 = +28.0 pp
    assert "+28.0 pp" in findings[0]["summary"]
    # Negative correlation between women's schooling (#15) and early marriage (#16) & stunting (#73)
    assert "Pearson r = -" in findings[3]["summary"]


def test_period_aware_low_sample_filtering() -> None:
    df = pd.DataFrame(
        [
            {
                "district": "A",
                "division": "Central",
                "category": "Cat",
                "indicator_name": "Ind",
                "unit": "%",
                "nfhs5": 80.0,
                "nfhs4": 60.0,
                "change_nfhs4_to_5": 20.0,
                "nfhs5_reliability": "Standard (50+ cases)",
                "nfhs4_reliability": "Low sample (25-49 cases)",
            },
            {
                "district": "B",
                "division": "Central",
                "category": "Cat",
                "indicator_name": "Ind",
                "unit": "%",
                "nfhs5": 70.0,
                "nfhs4": 50.0,
                "change_nfhs4_to_5": 20.0,
                "nfhs5_reliability": "Low sample (25-49 cases)",
                "nfhs4_reliability": "Standard (50+ cases)",
            },
            {
                "district": "C",
                "division": "Northern",
                "category": "Cat",
                "indicator_name": "Ind",
                "unit": "%",
                "nfhs5": 90.0,
                "nfhs4": 65.0,
                "change_nfhs4_to_5": 25.0,
                "nfhs5_reliability": "Standard (50+ cases)",
                "nfhs4_reliability": "Standard (50+ cases)",
            },
        ]
    )

    # NFHS-5 keeps A and C
    f5 = filter_dataset(df, exclude_low_sample=True, period_col="nfhs5")
    assert list(f5["district"]) == ["A", "C"]

    # NFHS-4 keeps B and C
    f4 = filter_dataset(df, exclude_low_sample=True, period_col="nfhs4")
    assert list(f4["district"]) == ["B", "C"]

    # Change requires BOTH to be Standard (50+ cases) -> only C
    fc = filter_dataset(df, exclude_low_sample=True, period_col="change_nfhs4_to_5")
    assert list(fc["district"]) == ["C"]

    # Empty division list returns 0 rows cleanly
    f_empty = filter_dataset(df, divisions=[])
    assert f_empty.empty


def test_compute_indicator_summary_all_three_periods() -> None:
    df = _sample_clean_df().copy()
    df["nfhs4_reliability"] = "Standard (50+ cases)"
    s5 = compute_indicator_summary(df, "Clean fuel (%)", period_col="nfhs5")
    assert s5["mean_value"] == pytest.approx((60.0 + 45.0 + 25.0) / 3, abs=1e-6)
    assert s5["top_district"] == "Khordha"

    s4 = compute_indicator_summary(df, "Clean fuel (%)", period_col="nfhs4")
    assert s4["count"] == 4
    assert s4["mean_value"] == pytest.approx((40.0 + 30.0 + 15.0 + 10.0) / 4, abs=1e-6)
    assert s4["bottom_district"] == "Malkangiri"

    sc = compute_indicator_summary(df, "Clean fuel (%)", period_col="change_nfhs4_to_5")
    assert sc["count"] == 3
    assert sc["is_change"] is True
    assert sc["mean_value"] == pytest.approx((20.0 + 15.0 + 10.0) / 3, abs=1e-6)
    assert sc["top_value"] == 20.0


def test_pair_correlation_uses_matching_period_reliability() -> None:
    df = _sample_clean_df().copy()
    df["nfhs4_reliability"] = "Standard (50+ cases)"
    df.loc[df["district"] == "Puri", "nfhs4_reliability"] = "Low sample (25-49 cases)"

    m4, _ = compute_pair_correlation(df, "Female schooling (%)", "Clean fuel (%)", period_col="nfhs4")
    puri_4 = m4[m4["district"] == "Puri"].iloc[0]
    assert puri_4["y_reliability"] == "Low sample (25-49 cases)"

    mc, _ = compute_pair_correlation(
        df, "Female schooling (%)", "Clean fuel (%)", period_col="change_nfhs4_to_5"
    )
    puri_c = mc[mc["district"] == "Puri"].iloc[0]
    assert "NFHS-4: Low sample (25-49 cases)" in puri_c["y_reliability"]
    assert "NFHS-5: Low sample (25-49 cases)" in puri_c["y_reliability"]
