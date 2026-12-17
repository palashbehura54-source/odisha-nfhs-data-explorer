"""Odisha Data Explorer — Interactive Streamlit Dashboard for NFHS-4 & NFHS-5."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.analytics import (
    compute_division_summary,
    compute_indicator_summary,
    compute_pair_correlation,
    compute_verified_findings,
    filter_dataset,
    format_metric_value,
)
from src.charts import (
    build_district_ranking_chart,
    build_division_comparison_chart,
    build_nfhs_comparison_dumbbell,
    build_relationship_scatter,
)
from src.data_loader import load_clean_data

st.set_page_config(
    page_title="Odisha Data Explorer | NFHS-4 & NFHS-5",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Subtle, consistent typography and card styling without visual clutter
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
    }
    .hero-subtitle {
        color: #475569;
        font-size: 1.02rem;
        margin-top: -0.5rem;
        margin-bottom: 1rem;
    }
    div[data-testid="stMetric"] {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #0F766E;
        border-radius: 8px;
        padding: 0.75rem 1rem;
    }
    .finding-card {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 1rem 1.15rem;
        margin-bottom: 0.75rem;
    }
    .finding-title {
        color: #0F172A;
        font-weight: 600;
        font-size: 1rem;
        margin-bottom: 0.35rem;
    }
    .finding-evidence {
        color: #0F766E;
        font-size: 0.82rem;
        font-weight: 500;
        margin-top: 0.45rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading Odisha NFHS-4 & NFHS-5 dataset...")
def get_data() -> pd.DataFrame:
    """Load and cache the processed Odisha dataset."""
    return load_clean_data()


def _render_missing_data_guide() -> None:
    """Display clear local setup instructions when NFHS CSV data is not present."""
    st.warning(
        "Local NFHS dataset not found (`data/processed/odisha_nfhs_clean.csv` and "
        "`data/raw/odisha_nfhs_districts_raw.csv` are missing)."
    )
    st.markdown(
        """
        ### Why is data not bundled in this repository?
        The NFHS-4 and NFHS-5 survey data is owned by the **Ministry of Health and Family Welfare (MoHFW)**
        and the **International Institute for Population Sciences (IIPS)**, Mumbai. Because public redistribution
        of NFHS datasets requires prior written permission from MoHFW/IIPS, this repository publishes the
        application code only and keeps NFHS CSVs local and gitignored.

        ### How to set up local data for personal, educational, or research use
        1. Obtain an authorized copy of the Odisha NFHS-4 & NFHS-5 district factsheet data from the official
           IIPS/NFHS portal ([nfhsiips.in](https://www.nfhsiips.in/nfhsuser/index.php)) or another authorized
           source permitted under IIPS terms, and save it at:
           `data/raw/odisha_nfhs_districts_raw.csv`
           *(Required columns: `state`, `district`, `Indicator`, `NFHS5`, `NFHS4`, `Flag_NFHS5`, `Flag_NFHS4`)*
        2. Run the local cleaning script to generate `data/processed/odisha_nfhs_clean.csv`:
        """
    )
    st.code("python src/data_loader.py", language="bash")
    st.info(
        "Refer to `README.md` and `data/raw/SOURCE_ATTRIBUTION.md` for official citation requirements "
        "and data-use terms."
    )


def main() -> None:
    st.title("Odisha Data Explorer")
    st.markdown(
        '<p class="hero-subtitle">'
        "Interactive district-level analytics of <strong>Odisha's 30 districts</strong> across "
        "<strong>104 health, nutrition, education, and household indicators</strong> from India's "
        "National Family Health Survey (NFHS-4: 2015–16 &amp; NFHS-5: 2019–21)."
        "</p>",
        unsafe_allow_html=True,
    )

    try:
        df = get_data()
    except FileNotFoundError:
        _render_missing_data_guide()
        st.stop()
        return

    with st.expander("Dataset Source & Context", expanded=False):
        st.markdown(
            """
            - **Original Publisher & Data Owner:** Ministry of Health and Family Welfare (**MoHFW**),
              Government of India, and International Institute for Population Sciences (**IIPS**), Mumbai
              ([nfhsiips.in](https://www.nfhsiips.in/nfhsuser/index.php)).
            - **Official Citation:** International Institute for Population Sciences (IIPS) and ICF. 2021.
              *National Family Health Survey (NFHS-5), 2019–21: India / State & District Fact Sheets*.
              Mumbai: IIPS.
            - **Odisha Fieldwork (NFHS-5):** Implemented by the Indian Institute of Health Management Research (IIHMR).
            - **Machine-Readable Extract & Licensing:** Structured CSVs parsed from MoHFW/IIPS PDFs via
              `jvargh7/nfhs5_factsheets` (MIT License covers extraction software only, **not** NFHS data).
              Local CSVs are gitignored and never redistributed by this repository.
            - **Coverage:** 3,120 records (`30 districts × 104 indicators`), grouped into Odisha's 3 official
              Revenue Divisions (**Central**, **Northern**, **Southern** — 10 districts each).
            """
        )

    # ------------------------------------------------------------------
    # Sidebar Controls
    # ------------------------------------------------------------------
    st.sidebar.header("Filters & Analysis Controls")

    all_divisions = sorted(df["division"].unique().tolist())
    selected_divisions = st.sidebar.multiselect(
        "Revenue Division",
        options=all_divisions,
        default=all_divisions,
        help="Odisha's 30 districts are divided into Central, Northern, and Southern Revenue Divisions (10 each).",
    )

    available_districts = (
        sorted(df[df["division"].isin(selected_divisions)]["district"].unique().tolist())
        if selected_divisions
        else []
    )
    selected_districts = st.sidebar.multiselect(
        "Districts (leave empty for all in selected divisions)",
        options=available_districts,
        default=[],
    )

    all_categories = sorted(df["category"].unique().tolist())
    selected_category = st.sidebar.selectbox(
        "Indicator Theme / Category",
        options=["All Categories"] + all_categories,
        index=0,
    )

    category_mask = (
        df["category"] == selected_category
        if selected_category != "All Categories"
        else pd.Series(True, index=df.index)
    )
    indicator_options = (
        df.loc[category_mask, ["indicator_no", "indicator_name"]]
        .drop_duplicates()
        .sort_values("indicator_no")["indicator_name"]
        .tolist()
    )

    default_primary = "Population living in households that use an improved sanitation facility (%)"
    default_idx = indicator_options.index(default_primary) if default_primary in indicator_options else 0
    selected_indicator = st.sidebar.selectbox(
        "Primary Indicator",
        options=indicator_options,
        index=default_idx,
    )

    period_map = {
        "NFHS-5 (2019–21)": "nfhs5",
        "NFHS-4 (2015–16)": "nfhs4",
        "Change (NFHS-4 → NFHS-5)": "change_nfhs4_to_5",
    }
    short_period_map = {
        "nfhs5": "NFHS-5",
        "nfhs4": "NFHS-4",
        "change_nfhs4_to_5": "Change",
    }
    selected_period_label = st.sidebar.radio(
        "Survey Period",
        options=list(period_map.keys()),
        index=0,
    )
    selected_period_col = period_map[selected_period_label]
    short_period = short_period_map[selected_period_col]
    is_change_period = selected_period_col == "change_nfhs4_to_5"

    st.sidebar.divider()
    exclude_low_sample = st.sidebar.checkbox(
        "Exclude low-sample estimates (25–49 cases)",
        value=False,
        help=(
            "Uses period-aware NFHS reliability rules: NFHS-5 filters by nfhs5_reliability; "
            "NFHS-4 filters by nfhs4_reliability; Change requires both NFHS-4 and NFHS-5 to meet "
            "the Standard (50+ cases) threshold. Values with fewer than 25 cases are already suppressed."
        ),
    )
    if exclude_low_sample:
        st.sidebar.info(
            f"Low-sample estimates (25–49 cases) for **{short_period}** are excluded from KPIs and charts."
        )
    else:
        st.sidebar.caption(
            "Low-sample estimates (25–49 unweighted cases) are included and marked with `*`."
        )

    # Apply filters reactively; empty division selection produces an explicit empty result
    if not selected_divisions:
        active_districts: list[str] = []
        filtered_df = df.iloc[0:0].copy()
        st.info(
            "No Revenue Division is selected. Choose at least one division in the sidebar "
            "to view district KPIs, charts, and records."
        )
    else:
        active_districts = selected_districts if selected_districts else available_districts
        filtered_df = filter_dataset(
            df,
            divisions=selected_divisions,
            districts=active_districts,
            exclude_low_sample=exclude_low_sample,
            period_col=selected_period_col,
        )

    # ------------------------------------------------------------------
    # KPI Cards (Period-aware, unweighted district statistics)
    # ------------------------------------------------------------------
    summary = compute_indicator_summary(
        filtered_df, selected_indicator, period_col=selected_period_col
    )
    unit = str(summary["unit"]) or str(
        df.loc[df["indicator_name"] == selected_indicator, "unit"].iloc[0]
    )

    st.subheader(selected_indicator)
    st.caption(
        f"Viewing: **{selected_period_label}** · Unit: **{unit}** "
        "(district-level unweighted estimates, not official population-weighted state totals)"
    )

    kpi_cols = st.columns(4)
    if selected_period_col == "nfhs5":
        if pd.notna(summary["mean_change"]):
            mean_delta = f"{format_metric_value(summary['mean_change'], unit, is_change=True)} vs NFHS-4"
            mean_delta_arrow = "auto"
        else:
            mean_delta = "NFHS-4 baseline N/A"
            mean_delta_arrow = "off"
    elif selected_period_col == "nfhs4":
        mean_delta = "Baseline survey (2015–16)"
        mean_delta_arrow = "off"
    else:
        mean_delta = "NFHS-4 (2015–16) → NFHS-5 (2019–21)"
        mean_delta_arrow = "off"

    kpi_cols[0].metric(
        label="Average across district estimates",
        value=format_metric_value(summary["mean_value"], unit, is_change=is_change_period),
        delta=mean_delta,
        delta_color="normal" if (selected_period_col == "nfhs5" and pd.notna(summary["mean_change"])) else "off",
        delta_arrow=mean_delta_arrow,
        help="Unweighted arithmetic mean across filtered districts with valid data for the selected survey period.",
    )
    kpi_cols[1].metric(
        label="Median across district estimates",
        value=format_metric_value(summary["median_value"], unit, is_change=is_change_period),
        help="Middle district value across the filtered selection (less sensitive to outliers).",
    )
    kpi_cols[2].metric(
        label=f"Highest District ({short_period})",
        value=format_metric_value(summary["top_value"], unit, is_change=is_change_period),
        delta=summary["top_district"] or "No data",
        delta_color="off",
        delta_arrow="off",
    )
    kpi_cols[3].metric(
        label=f"Lowest District ({short_period})",
        value=format_metric_value(summary["bottom_value"], unit, is_change=is_change_period),
        delta=summary["bottom_district"] or "No data",
        delta_color="off",
        delta_arrow="off",
    )

    st.caption(
        f"Districts with {short_period} data: **{summary['count']}** · "
        f"Low-sample (25–49 cases): **{summary['low_sample_count']}** · "
        f"Suppressed (<25 cases): **{summary['suppressed_count']}**"
    )

    # ------------------------------------------------------------------
    # Visualisations (4 Interactive Plotly Charts)
    # ------------------------------------------------------------------
    tab_overview, tab_relationship, tab_table, tab_findings = st.tabs(
        [
            "District & Division Charts",
            "Two-Indicator Relationship",
            "Searchable Data Table",
            "Verified Findings & Methodology",
        ]
    )

    with tab_overview:
        col_left, col_right = st.columns(2)
        with col_left:
            rank_fig = build_district_ranking_chart(
                filtered_df, selected_indicator, period_col=selected_period_col
            )
            st.plotly_chart(rank_fig)

        with col_right:
            dumbbell_fig = build_nfhs_comparison_dumbbell(filtered_df, selected_indicator)
            st.plotly_chart(dumbbell_fig)

        st.divider()
        div_df = compute_division_summary(
            filtered_df, selected_indicator, period_col=selected_period_col
        )
        div_fig = build_division_comparison_chart(
            div_df, unit=unit, period_col=selected_period_col
        )
        st.plotly_chart(div_fig)

    with tab_relationship:
        st.markdown(
            "Compare any two indicators across districts to examine structural patterns. "
            "Note that Pearson `r` is scale-invariant, so each axis clearly displays its own unit."
        )
        all_indicators_sorted = (
            df[["indicator_no", "indicator_name"]]
            .drop_duplicates()
            .sort_values("indicator_no")["indicator_name"]
            .tolist()
        )
        default_x = "Women with 10 or more years of schooling (%)"
        default_y = "Children under 5 years who are stunted (height-for-age) (%)"

        rel_c1, rel_c2, rel_c3 = st.columns([2, 2, 1])
        with rel_c1:
            x_ind = st.selectbox(
                "X-Axis Indicator",
                options=all_indicators_sorted,
                index=all_indicators_sorted.index(default_x) if default_x in all_indicators_sorted else 0,
            )
        with rel_c2:
            y_ind = st.selectbox(
                "Y-Axis Indicator",
                options=all_indicators_sorted,
                index=all_indicators_sorted.index(default_y) if default_y in all_indicators_sorted else 1,
            )
        with rel_c3:
            rel_period_label = st.selectbox(
                "Period",
                options=list(period_map.keys()),
                index=0,
                key="rel_period",
            )

        rel_period_col = period_map[rel_period_label]
        if not selected_divisions:
            rel_filtered_df = df.iloc[0:0].copy()
        else:
            rel_filtered_df = filter_dataset(
                df,
                divisions=selected_divisions,
                districts=active_districts,
                exclude_low_sample=exclude_low_sample,
                period_col=rel_period_col,
            )

        merged_rel, corr = compute_pair_correlation(
            rel_filtered_df, x_ind, y_ind, period_col=rel_period_col
        )
        x_unit = str(df.loc[df["indicator_name"] == x_ind, "unit"].iloc[0])
        y_unit = str(df.loc[df["indicator_name"] == y_ind, "unit"].iloc[0])

        if x_unit != y_unit:
            st.warning(
                f"Unit difference notice: X-axis is measured in **{x_unit}** while Y-axis is in **{y_unit}**. "
                "Do not compare their raw magnitudes directly; interpret correlation `r` only as co-variation."
            )

        scatter_fig = build_relationship_scatter(
            merged_rel,
            x_label=x_ind,
            y_label=y_ind,
            x_unit=x_unit,
            y_unit=y_unit,
            corr=corr,
            period_label=rel_period_label,
        )
        st.plotly_chart(scatter_fig)

    with tab_table:
        st.markdown("Search and inspect the cleaned district-level records (all values and survey flags preserved).")

        # Sync the checkbox automatically whenever the sidebar category changes,
        # while still letting users override it manually within the same category.
        if st.session_state.get("prev_sidebar_category") != selected_category:
            st.session_state["restrict_to_sidebar_cat"] = selected_category != "All Categories"
            st.session_state["prev_sidebar_category"] = selected_category

        t_col1, t_col2, t_col3 = st.columns([2, 1, 1])
        with t_col1:
            search_query = st.text_input(
                "Search by district, indicator, or theme",
                placeholder="e.g., Koraput, anaemia, clean fuel, vaccination...",
            )
        with t_col2:
            rel_filter_col = (
                "nfhs4_reliability" if selected_period_col == "nfhs4" else "nfhs5_reliability"
            )
            rel_filter_label = (
                "NFHS-4 Reliability" if selected_period_col == "nfhs4" else "NFHS-5 Reliability"
            )
            rel_options = sorted(df[rel_filter_col].unique().tolist())
            rel_filter = st.multiselect(
                rel_filter_label,
                options=rel_options,
                default=rel_options,
            )
        with t_col3:
            only_selected_cat = st.checkbox(
                "Restrict to sidebar theme",
                key="restrict_to_sidebar_cat",
            )

        table_df = filtered_df.copy()
        if only_selected_cat and selected_category != "All Categories":
            table_df = table_df[table_df["category"] == selected_category]
        if rel_filter:
            table_df = table_df[table_df[rel_filter_col].isin(rel_filter)]
        if search_query.strip():
            q = search_query.strip()
            mask = (
                table_df["district"].str.contains(q, case=False, na=False)
                | table_df["indicator_name"].str.contains(q, case=False, na=False)
                | table_df["category"].str.contains(q, case=False, na=False)
            )
            table_df = table_df[mask]

        display_cols = [
            "district",
            "division",
            "indicator_no",
            "indicator_name",
            "category",
            "unit",
            "nfhs4",
            "nfhs5",
            "change_nfhs4_to_5",
            "nfhs5_reliability",
            "nfhs4_reliability",
        ]
        st.caption(f"Showing **{len(table_df):,}** matching records.")
        st.dataframe(table_df[display_cols], hide_index=True, height=440)

        csv_bytes = table_df[display_cols].to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Filtered Records (CSV)",
            data=csv_bytes,
            file_name="odisha_nfhs_filtered.csv",
            mime="text/csv",
        )

    with tab_findings:
        st.subheader("Key Evidence-Based Findings (Computed from Full Odisha Dataset)")
        st.caption(
            "Every statistic below is calculated dynamically from all 30 Odisha districts in "
            "`data/processed/odisha_nfhs_clean.csv`."
        )
        for finding in compute_verified_findings(df):
            st.markdown(
                f"""
                <div class="finding-card">
                    <div class="finding-title">{finding['title']}</div>
                    <div>{finding['summary']}</div>
                    <div class="finding-evidence">{finding['evidence']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.subheader("Methodology & Limitations")
        st.markdown(
            """
            1. **Percentage Points (`pp`) vs. Percentage Change:** When comparing NFHS-4 and NFHS-5 survey
               percentages, differences are reported strictly in **percentage points (`pp`)** (for example,
               rising from `28.5%` to `59.7%` is `+31.2 pp`), not relative percentage growth.
            2. **Average Across District Estimates vs. Official State Totals:** KPI cards and Revenue Division
               bars report **unweighted averages across district estimates**. Because districts vary substantially
               in population (for example, Ganjam vs. Debagarh), an unweighted district average differs from
               Odisha's population-weighted official state figure published in the state factsheet.
            3. **Period-Aware Survey Reliability & Missing Values:** NFHS suppresses estimates based on fewer than
               25 unweighted cases (`181` cells in NFHS-5; `124` in NFHS-4) and flags estimates based on 25–49
               cases (`253` cells in NFHS-5; `160` in NFHS-4). Missing values are kept as `NaN` (never filled with
               zeros). When low-sample exclusion is enabled, filtering follows the selected survey period
               (`nfhs5_reliability` for NFHS-5, `nfhs4_reliability` for NFHS-4, and `Standard (50+ cases)` in both
               periods for Change).
            4. **NFHS-4 Baseline Gaps:** Newly introduced NFHS-5 modules (such as adult blood sugar, elevated blood
               pressure, and cancer screening) have `NA` for NFHS-4 (`904` district cells total), so period-to-period
               shift charts are shown only when both survey waves exist.
            5. **Stripped Official Footnote Definitions & Comparability:** The machine-readable CSV extraction does
               not preserve the complete official footnote definitions from the original MoHFW/IIPS factsheets.
               Some indicator definitions, reference periods, or survey-specific nuances may therefore require
               verification against the original official NFHS-4 and NFHS-5 PDFs before interpreting changes as
               directly comparable.
            6. **Ecological Correlation Caveat:** District-level scatter plots and Pearson `r` values measure
               district-level co-variation, not individual-level causation.
            7. **PDF Extraction Caveat & Timeliness:** Upstream CSVs were parsed from MoHFW/IIPS PDF compendiums;
               indicators 86–97 were disambiguated into `[Women]` and `[Men]` by cross-checking district means
               against the Odisha state factsheet. Data reflects **2019–21** fieldwork (latest full NFHS round).
            """
        )


if __name__ == "__main__":
    main()
