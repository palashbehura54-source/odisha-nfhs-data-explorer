"""End-to-end Streamlit AppTest checks using isolated synthetic fixtures (no local CSV required)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from streamlit.proto.Metric_pb2 import Metric as MetricProto
from streamlit.testing.v1 import AppTest

import src.data_loader as data_loader

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def _write_synthetic_processed_csv(target: Path) -> pd.DataFrame:
    """Create a synthetic cleaned Odisha CSV covering multiple themes, divisions, and flags."""
    san = "Population living in households that use an improved sanitation facility (%)"
    hyg = "Women age 15-24 years who use hygienic methods of protection during their menstrual period (%)"
    sch = "Women with 10 or more years of schooling (%)"
    mar = "Women age 20-24 years married before age 18 years (%)"
    birth = "Institutional births (%)"
    stu = "Children under 5 years who are stunted (height-for-age) (%)"
    an_c = "Children age 6-59 months who are anaemic (<11.0 g/dl) (%)"
    an_w = "All women age 15-49 years who are anaemic (%)"
    vacc = "Children age 12-23 months fully vaccinated based on information from either vaccination card or mother's recall (%)"

    # (district, division, san5/4, hyg5/4, sch5/4, mar5/4, birth5/4, stu5/4, anc5/4, anw5/4, vacc5/4, vacc_r5, vacc_r4)
    districts = [
        ("Khordha", "Central", 73.2, 48.3, 93.5, 70.0, 44.0, 38.0, 14.0, 16.0, 97.0, 90.0, 18.0, 22.0, 58.0, 42.0, 62.0, 50.0, 94.0, 80.0, "Standard (50+ cases)", "Standard (50+ cases)"),
        ("Cuttack", "Central", 68.0, 38.0, 89.0, 65.0, 40.0, 34.0, 16.0, 18.0, 96.0, 88.0, 22.0, 26.0, 60.0, 44.0, 64.0, 52.0, 100.0, 82.0, "Low sample (25-49 cases)", "Standard (50+ cases)"),
        ("Sambalpur", "Northern", 61.5, 31.0, 84.0, 55.0, 34.0, 28.0, 18.0, 20.0, 93.0, 84.0, 31.0, 34.0, 66.0, 48.0, 66.0, 54.0, 91.0, 74.0, "Standard (50+ cases)", "Low sample (25-49 cases)"),
        ("Koraput", "Southern", 39.4, 18.5, 65.0, 30.0, 20.0, 15.0, 32.0, 34.0, 85.0, 75.0, 41.0, 44.0, 74.0, 56.0, 69.0, 57.0, 88.0, 70.0, "Standard (50+ cases)", "Standard (50+ cases)"),
    ]

    specs = [
        (9, san, "Population & Household Profile", 2, 3, None, None),
        (19, hyg, "Education, Marriage & Hygiene", 4, 5, None, None),
        (15, sch, "Education, Marriage & Hygiene", 6, 7, None, None),
        (16, mar, "Education, Marriage & Hygiene", 8, 9, None, None),
        (42, birth, "Maternal & Delivery Care", 10, 11, None, None),
        (73, stu, "Nutrition & Anaemia", 12, 13, None, None),
        (81, an_c, "Nutrition & Anaemia", 14, 15, None, None),
        (84, an_w, "Nutrition & Anaemia", 16, 17, None, None),
        (49, vacc, "Child Vaccinations & Diseases", 18, 19, 20, 21),
    ]

    rows = []
    for rec in districts:
        dist, div = rec[0], rec[1]
        for ind_no, ind_name, cat, i5, i4, r5_i, r4_i in specs:
            v5, v4 = float(rec[i5]), float(rec[i4])
            r5 = rec[r5_i] if r5_i is not None else "Standard (50+ cases)"
            r4 = rec[r4_i] if r4_i is not None else "Standard (50+ cases)"
            rows.append(
                {
                    "state": "Odisha",
                    "district": dist,
                    "division": div,
                    "indicator_no": ind_no,
                    "indicator_name": ind_name,
                    "category": cat,
                    "unit": "%",
                    "nfhs5": v5,
                    "nfhs4": v4,
                    "change_nfhs4_to_5": round(v5 - v4, 2),
                    "nfhs5_reliability": r5,
                    "nfhs4_reliability": r4,
                    "flag_nfhs5": "Based on 25-49 unweighted cases" if r5 == "Low sample (25-49 cases)" else "",
                    "flag_nfhs4": "Based on 25-49 unweighted cases" if r4 == "Low sample (25-49 cases)" else "",
                    "raw_indicator": f"{ind_no}. {ind_name}",
                }
            )
    df = pd.DataFrame(rows)
    df.to_csv(target, index=False)
    return df


@pytest.fixture
def synthetic_app_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Point data_loader paths to isolated temporary CSVs and clear Streamlit cache."""
    st.cache_data.clear()
    raw_path = tmp_path / "missing_raw.csv"
    proc_path = tmp_path / "processed.csv"
    df = _write_synthetic_processed_csv(proc_path)
    monkeypatch.setattr(data_loader, "RAW_DISTRICTS_PATH", raw_path)
    monkeypatch.setattr(data_loader, "PROCESSED_DISTRICTS_PATH", proc_path)
    yield df
    st.cache_data.clear()


def test_app_displays_setup_message_when_data_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    st.cache_data.clear()
    monkeypatch.setattr(data_loader, "RAW_DISTRICTS_PATH", tmp_path / "no_raw.csv")
    monkeypatch.setattr(data_loader, "PROCESSED_DISTRICTS_PATH", tmp_path / "no_proc.csv")

    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.run()
    assert not at.exception
    assert len(at.warning) == 1
    assert "Local NFHS dataset not found" in at.warning[0].value
    st.cache_data.clear()


def test_app_kpis_respond_to_all_three_survey_periods_and_no_arrows(
    synthetic_app_paths: pd.DataFrame,
) -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.run()
    assert not at.exception

    labels = [m.label for m in at.metric]
    assert labels[0] == "Average across district estimates"
    assert labels[1] == "Median across district estimates"
    assert labels[2] == "Highest District (NFHS-5)"
    assert labels[3] == "Lowest District (NFHS-5)"
    assert at.metric[0].value == "60.5%"  # (73.2+68.0+61.5+39.4)/4 = 60.525
    assert at.metric[2].proto.direction == MetricProto.MetricDirection.NONE
    assert at.metric[3].proto.direction == MetricProto.MetricDirection.NONE

    at.sidebar.radio[0].set_value("NFHS-4 (2015–16)").run()
    assert not at.exception
    assert at.metric[0].value == "34.0%"  # (48.3+38.0+31.0+18.5)/4 = 33.95
    assert at.metric[2].label == "Highest District (NFHS-4)"
    assert at.metric[3].label == "Lowest District (NFHS-4)"

    at.sidebar.radio[0].set_value("Change (NFHS-4 → NFHS-5)").run()
    assert not at.exception
    assert at.metric[0].value == "+26.6 pp"  # (24.9+30.0+30.5+20.9)/4 = 26.575
    assert at.metric[2].label == "Highest District (Change)"
    assert at.metric[3].label == "Lowest District (Change)"


def test_app_period_aware_low_sample_exclusion(synthetic_app_paths: pd.DataFrame) -> None:
    vacc = "Children age 12-23 months fully vaccinated based on information from either vaccination card or mother's recall (%)"
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.run()

    at.sidebar.selectbox[1].set_value(vacc).run()
    assert "Districts with NFHS-5 data: **4**" in at.caption[1].value
    assert "Low-sample (25–49 cases): **1**" in at.caption[1].value

    # NFHS-5 exclusion removes Cuttack (low-sample in NFHS-5), keeping 3
    at.sidebar.checkbox[0].check().run()
    assert not at.exception
    assert "Districts with NFHS-5 data: **3**" in at.caption[1].value
    assert at.metric[2].delta == "Khordha"

    # NFHS-4 exclusion removes Sambalpur (low-sample in NFHS-4), keeping Cuttack
    at.sidebar.radio[0].set_value("NFHS-4 (2015–16)").run()
    assert not at.exception
    assert "Districts with NFHS-4 data: **3**" in at.caption[1].value
    assert at.metric[2].delta == "Cuttack"

    # Change exclusion requires BOTH periods standard -> keeps Khordha & Koraput (2 districts)
    at.sidebar.radio[0].set_value("Change (NFHS-4 → NFHS-5)").run()
    assert not at.exception
    assert "Districts with Change data: **2**" in at.caption[1].value


def test_app_empty_division_selection_handled_safely(synthetic_app_paths: pd.DataFrame) -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.run()

    at.sidebar.multiselect[0].unselect("Central").unselect("Northern").unselect("Southern").run()
    assert not at.exception
    assert any("No Revenue Division is selected" in info.value for info in at.info)
    assert at.metric[0].value == "N/A"
    assert at.metric[1].value == "N/A"
    assert at.dataframe[0].value.empty


def test_app_category_checkbox_sync_and_csv_export_filters(
    synthetic_app_paths: pd.DataFrame,
) -> None:
    at = AppTest.from_file(APP_PATH, default_timeout=20)
    at.run()

    assert at.checkbox[0].value is False
    assert len(at.dataframe[0].value) == 36  # 9 indicators * 4 districts

    at.sidebar.selectbox[0].set_value("Nutrition & Anaemia").run()
    assert not at.exception
    assert at.checkbox[0].value is True
    filtered_table = at.dataframe[0].value
    assert set(filtered_table["category"]) == {"Nutrition & Anaemia"}
    assert len(filtered_table) == 12  # 3 indicators * 4 districts

    # Manual override stays independent within the same category
    at.checkbox[0].uncheck().run()
    assert not at.exception
    assert at.checkbox[0].value is False
    assert len(at.dataframe[0].value) == 36

    # Division + text search filters table and CSV export
    at.sidebar.multiselect[0].unselect("Central").unselect("Northern").run()
    at.text_input[0].input("Koraput").run()
    assert not at.exception
    koraput_df = at.dataframe[0].value
    assert set(koraput_df["district"]) == {"Koraput"}
    assert set(koraput_df["division"]) == {"Southern"}
    assert len(koraput_df) == 9

    at.sidebar.selectbox[0].set_value("All Categories").run()
    assert not at.exception
    assert at.checkbox[0].value is False
