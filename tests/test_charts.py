"""Tests for Plotly chart builders in src.charts using self-contained synthetic fixtures."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from src.analytics import compute_division_summary, compute_pair_correlation
from src.charts import (
    build_district_ranking_chart,
    build_division_comparison_chart,
    build_nfhs_comparison_dumbbell,
    build_relationship_scatter,
)


def _synthetic_chart_df() -> pd.DataFrame:
    ind_a = "Population living in households that use an improved sanitation facility (%)"
    ind_b = "Children under 5 years who are stunted (height-for-age) (%)"
    records = [
        ("Khordha", "Central", ind_a, 73.2, 48.3, "Standard (50+ cases)", "Standard (50+ cases)"),
        ("Cuttack", "Central", ind_a, 66.0, 40.0, "Low sample (25-49 cases)", "Standard (50+ cases)"),
        ("Sambalpur", "Northern", ind_a, 61.5, 31.0, "Standard (50+ cases)", "Low sample (25-49 cases)"),
        ("Koraput", "Southern", ind_a, 39.4, 18.5, "Standard (50+ cases)", "Standard (50+ cases)"),
        ("Khordha", "Central", ind_b, 20.0, 24.0, "Standard (50+ cases)", "Standard (50+ cases)"),
        ("Cuttack", "Central", ind_b, 24.0, 27.0, "Standard (50+ cases)", "Standard (50+ cases)"),
        ("Sambalpur", "Northern", ind_b, 31.0, 34.0, "Standard (50+ cases)", "Standard (50+ cases)"),
        ("Koraput", "Southern", ind_b, 41.0, 45.0, "Standard (50+ cases)", "Standard (50+ cases)"),
    ]
    return pd.DataFrame(
        [
            {
                "district": d,
                "division": div,
                "indicator_name": ind,
                "unit": "%",
                "nfhs5": v5,
                "nfhs4": v4,
                "change_nfhs4_to_5": round(v5 - v4, 2),
                "nfhs5_reliability": r5,
                "nfhs4_reliability": r4,
            }
            for d, div, ind, v5, v4, r5, r4 in records
        ]
    )


def test_charts_render_non_empty_figures_from_synthetic_fixture() -> None:
    df = _synthetic_chart_df()
    ind_a = "Population living in households that use an improved sanitation facility (%)"
    ind_b = "Children under 5 years who are stunted (height-for-age) (%)"

    fig_rank = build_district_ranking_chart(df, ind_a, period_col="nfhs5")
    assert isinstance(fig_rank, go.Figure)
    assert len(fig_rank.data) == 3  # Central, Northern, Southern

    fig_dumbbell = build_nfhs_comparison_dumbbell(df, ind_a)
    assert isinstance(fig_dumbbell, go.Figure)
    assert len(fig_dumbbell.data) == 6  # 4 segment traces + 2 marker traces

    div_df = compute_division_summary(df, ind_a)
    fig_div = build_division_comparison_chart(div_df, unit="%")
    assert isinstance(fig_div, go.Figure)
    assert len(fig_div.data) == 2

    merged, corr = compute_pair_correlation(df, ind_a, ind_b, period_col="nfhs5")
    fig_rel = build_relationship_scatter(
        merged,
        x_label=ind_a,
        y_label=ind_b,
        x_unit="%",
        y_unit="%",
        corr=corr,
        period_label="NFHS-5 (2019–21)",
    )
    assert isinstance(fig_rel, go.Figure)
    assert len(fig_rel.data) == 4  # 3 divisions + OLS line


def test_charts_period_variants_and_dumbbell_reliability_hovers() -> None:
    df = _synthetic_chart_df()
    ind = "Population living in households that use an improved sanitation facility (%)"

    fig_rank_chg = build_district_ranking_chart(df, ind, period_col="change_nfhs4_to_5")
    assert isinstance(fig_rank_chg, go.Figure)
    assert "Percentage points (pp)" in fig_rank_chg.layout.xaxis.title.text

    fig_dumbbell = build_nfhs_comparison_dumbbell(df, ind)
    assert "NFHS-4 Reliability" in fig_dumbbell.data[-2].hovertemplate
    assert "NFHS-5 Reliability" in fig_dumbbell.data[-1].hovertemplate
    assert "NFHS-4 Reliability" in fig_dumbbell.data[-1].hovertemplate

    div_df = compute_division_summary(df, ind, period_col="change_nfhs4_to_5")
    fig_div_chg = build_division_comparison_chart(
        div_df, unit="%", period_col="change_nfhs4_to_5"
    )
    assert isinstance(fig_div_chg, go.Figure)
    assert "Percentage points (pp)" in fig_div_chg.layout.yaxis.title.text


def test_charts_handle_empty_data_gracefully() -> None:
    empty_df = pd.DataFrame(
        columns=[
            "district",
            "division",
            "indicator_name",
            "unit",
            "nfhs5",
            "nfhs4",
            "change_nfhs4_to_5",
            "nfhs5_reliability",
            "nfhs4_reliability",
        ]
    )
    for fig in [
        build_district_ranking_chart(empty_df, "Missing Indicator"),
        build_nfhs_comparison_dumbbell(empty_df, "Missing Indicator"),
        build_division_comparison_chart(
            pd.DataFrame(columns=["division", "districts_with_data", "mean_nfhs5", "mean_nfhs4", "mean_change"]),
            unit="%",
        ),
        build_relationship_scatter(
            pd.DataFrame(), "X", "Y", "%", "%", None, "NFHS-5 (2019–21)"
        ),
    ]:
        assert isinstance(fig, go.Figure)
        assert len(fig.data) == 0
        assert len(fig.layout.annotations) == 1
