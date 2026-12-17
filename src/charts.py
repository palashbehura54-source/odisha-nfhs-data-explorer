"""Reusable Plotly chart builders for the Odisha Data Explorer dashboard."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.analytics import format_metric_value

DIVISION_COLORS: dict[str, str] = {
    "Central": "#0F766E",   # Deep teal
    "Northern": "#2563EB",  # Royal blue
    "Southern": "#D97706",  # Warm amber
    "Unknown": "#64748B",
}

NFHS4_COLOR = "#94A3B8"
NFHS5_COLOR = "#0F766E"
INCREASE_COLOR = "#059669"
DECREASE_COLOR = "#E11D48"

_BASE_LAYOUT = dict(
    template="plotly_white",
    font=dict(family="Inter, -apple-system, BlinkMacSystemFont, sans-serif", size=12, color="#1E293B"),
    margin=dict(l=16, r=24, t=88, b=28),
    hoverlabel=dict(bgcolor="#FFFFFF", font_size=12, bordercolor="#CBD5E1"),
)


def _empty_figure(title: str, message: str) -> go.Figure:
    """Return a clean placeholder figure when filters leave no plottable records."""
    fig = go.Figure()
    fig.update_layout(
        **_BASE_LAYOUT,
        title=dict(text=title, x=0.0, font=dict(size=15)),
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        annotations=[
            dict(
                text=message,
                x=0.5,
                y=0.5,
                xref="paper",
                yref="paper",
                showarrow=False,
                font=dict(size=13, color="#64748B"),
            )
        ],
        height=380,
    )
    return fig


def build_district_ranking_chart(
    df: pd.DataFrame,
    indicator_name: str,
    period_col: str = "nfhs5",
) -> go.Figure:
    """Horizontal bar chart ranking Odisha districts for one indicator and survey period."""
    period_labels = {
        "nfhs5": "NFHS-5 (2019–21)",
        "nfhs4": "NFHS-4 (2015–16)",
        "change_nfhs4_to_5": "Change (NFHS-4 → NFHS-5)",
    }
    if period_col not in period_labels:
        raise ValueError(f"Unsupported period_col: {period_col}")

    sub = df[df["indicator_name"] == indicator_name].dropna(subset=[period_col]).copy()
    if sub.empty:
        return _empty_figure(
            "District Ranking",
            "No district values available for the selected filters and survey period.",
        )

    unit = str(sub["unit"].iloc[0])
    is_change = period_col == "change_nfhs4_to_5"

    if period_col == "nfhs4":
        sub["_rel_label"] = sub["nfhs4_reliability"]
        has_low_sample = sub["nfhs4_reliability"] == "Low sample (25-49 cases)"
    elif period_col == "nfhs5":
        sub["_rel_label"] = sub["nfhs5_reliability"]
        has_low_sample = sub["nfhs5_reliability"] == "Low sample (25-49 cases)"
    else:
        sub["_rel_label"] = (
            "NFHS-4: " + sub["nfhs4_reliability"] + " | NFHS-5: " + sub["nfhs5_reliability"]
        )
        has_low_sample = (sub["nfhs4_reliability"] == "Low sample (25-49 cases)") | (
            sub["nfhs5_reliability"] == "Low sample (25-49 cases)"
        )

    sub["_has_low"] = has_low_sample
    sub = sub.sort_values(period_col, ascending=True).reset_index(drop=True)
    sub["display_district"] = np.where(
        sub["_has_low"],
        sub["district"] + " *",
        sub["district"],
    )
    sub["formatted_val"] = sub[period_col].apply(
        lambda v: format_metric_value(v, unit, is_change=is_change)
    )

    fig = go.Figure()
    for division in ["Central", "Northern", "Southern"]:
        part = sub[sub["division"] == division]
        if part.empty:
            continue
        fig.add_trace(
            go.Bar(
                y=part["display_district"],
                x=part[period_col],
                orientation="h",
                name=f"{division} Division",
                marker_color=DIVISION_COLORS[division],
                customdata=np.stack(
                    [part["formatted_val"], part["_rel_label"], part["division"]], axis=-1
                ),
                hovertemplate=(
                    "<b>%{y}</b> (%{customdata[2]} Division)<br>"
                    f"{period_labels[period_col]}: "
                    "<b>%{customdata[0]}</b><br>"
                    "Reliability: %{customdata[1]}<extra></extra>"
                ),
            )
        )

    mean_val = float(sub[period_col].mean())
    fig.add_vline(
        x=mean_val,
        line_dash="dash",
        line_color="#334155",
        annotation_text=f"Filtered Mean: {format_metric_value(mean_val, unit, is_change=is_change)}",
        annotation_position="bottom right",
        annotation_font=dict(size=11, color="#334155"),
    )

    axis_unit = "Percentage points (pp)" if (unit == "%" and is_change) else unit
    height = max(440, 22 * len(sub) + 140)
    fig.update_layout(
        **_BASE_LAYOUT,
        title=dict(
            text=f"District Ranking — {period_labels[period_col]}<br>"
            "<sup style='color:#64748B'>* indicates Low sample (25–49 unweighted cases)</sup>",
            x=0.0,
            y=0.97,
            font=dict(size=15),
        ),
        barmode="overlay",
        xaxis_title=axis_unit,
        yaxis=dict(categoryorder="array", categoryarray=list(sub["display_district"])),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0.0),
        height=height,
    )
    return fig


def build_nfhs_comparison_dumbbell(
    df: pd.DataFrame,
    indicator_name: str,
) -> go.Figure:
    """Dumbbell chart comparing NFHS-4 (2015–16) and NFHS-5 (2019–21) across districts."""
    sub = (
        df[df["indicator_name"] == indicator_name]
        .dropna(subset=["nfhs4", "nfhs5"])
        .sort_values("nfhs5", ascending=True)
        .reset_index(drop=True)
    )
    if sub.empty:
        return _empty_figure(
            "NFHS-4 vs. NFHS-5 Comparison",
            "Both NFHS-4 and NFHS-5 values are required for comparison (unavailable for this indicator/filter).",
        )

    unit = str(sub["unit"].iloc[0])
    fig = go.Figure()

    # Connecting line segments colored by direction of change
    for _, row in sub.iterrows():
        delta = float(row["change_nfhs4_to_5"])
        seg_color = INCREASE_COLOR if delta >= 0 else DECREASE_COLOR
        fig.add_trace(
            go.Scatter(
                x=[row["nfhs4"], row["nfhs5"]],
                y=[row["district"], row["district"]],
                mode="lines",
                line=dict(color=seg_color, width=2.5),
                showlegend=False,
                hoverinfo="skip",
            )
        )

    fig.add_trace(
        go.Scatter(
            x=sub["nfhs4"],
            y=sub["district"],
            mode="markers",
            name="NFHS-4 (2015–16)",
            marker=dict(color=NFHS4_COLOR, size=9, line=dict(width=1, color="#475569")),
            customdata=np.stack(
                [
                    sub["nfhs4"].apply(lambda v: format_metric_value(v, unit)),
                    sub["nfhs4_reliability"],
                ],
                axis=-1,
            ),
            hovertemplate=(
                "<b>%{y}</b><br>NFHS-4: %{customdata[0]}<br>"
                "NFHS-4 Reliability: %{customdata[1]}<extra></extra>"
            ),
        )
    )

    fig.add_trace(
        go.Scatter(
            x=sub["nfhs5"],
            y=sub["district"],
            mode="markers",
            name="NFHS-5 (2019–21)",
            marker=dict(color=NFHS5_COLOR, size=10, line=dict(width=1, color="#064E3B")),
            customdata=np.stack(
                [
                    sub["nfhs5"].apply(lambda v: format_metric_value(v, unit)),
                    sub["change_nfhs4_to_5"].apply(
                        lambda v: format_metric_value(v, unit, is_change=True)
                    ),
                    sub["nfhs5_reliability"],
                    sub["nfhs4_reliability"],
                ],
                axis=-1,
            ),
            hovertemplate=(
                "<b>%{y}</b><br>NFHS-5: <b>%{customdata[0]}</b><br>"
                "Change: %{customdata[1]}<br>"
                "NFHS-5 Reliability: %{customdata[2]}<br>"
                "NFHS-4 Reliability: %{customdata[3]}<extra></extra>"
            ),
        )
    )

    height = max(440, 22 * len(sub) + 140)
    fig.update_layout(
        **_BASE_LAYOUT,
        title=dict(
            text="NFHS-4 (2015–16) vs. NFHS-5 (2019–21) Shift by District<br>"
            "<sup style='color:#64748B'>Green segment = increase; Rose segment = decrease</sup>",
            x=0.0,
            y=0.97,
            font=dict(size=15),
        ),
        xaxis_title=unit,
        yaxis=dict(categoryorder="array", categoryarray=list(sub["district"])),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0.0),
        height=height,
    )
    return fig


def build_division_comparison_chart(
    div_df: pd.DataFrame,
    unit: str,
    period_col: str = "nfhs5",
) -> go.Figure:
    """Grouped bar chart comparing Central, Northern, and Southern Division averages."""
    if period_col == "change_nfhs4_to_5":
        if div_df.empty or div_df["mean_change"].isna().all():
            return _empty_figure(
                "Revenue Division Comparison — Change (NFHS-4 → NFHS-5)",
                "No division-level change data available for the selected filters.",
            )
        ordered = div_df.sort_values("mean_change", ascending=False).reset_index(drop=True)
        colors = [INCREASE_COLOR if float(v) >= 0 else DECREASE_COLOR for v in ordered["mean_change"]]
        fig = go.Figure(
            go.Bar(
                x=ordered["division"],
                y=ordered["mean_change"],
                name="Mean Change (NFHS-4 → NFHS-5)",
                marker_color=colors,
                text=ordered["mean_change"].apply(
                    lambda v: format_metric_value(v, unit, is_change=True)
                ),
                textposition="outside",
                customdata=ordered["districts_with_data"],
                hovertemplate=(
                    "<b>%{x} Division</b><br>Mean Change: %{text}<br>"
                    "Districts included: %{customdata}<extra></extra>"
                ),
            )
        )
        y_min = float(min(0.0, ordered["mean_change"].min()))
        y_max = float(max(0.0, ordered["mean_change"].max()))
        pad = max(1.0, (y_max - y_min) * 0.2)
        axis_unit = "Percentage points (pp)" if unit == "%" else unit
        fig.update_layout(
            **_BASE_LAYOUT,
            title=dict(
                text="Revenue Division Average Change (NFHS-4 → NFHS-5)<br>"
                "<sup style='color:#64748B'>Unweighted mean change across districts with both periods</sup>",
                x=0.0,
                y=0.97,
                font=dict(size=15),
            ),
            xaxis_title="Odisha Revenue Division",
            yaxis_title=axis_unit,
            yaxis=dict(range=[y_min - pad if y_min < 0 else 0, y_max + pad]),
            showlegend=False,
            height=420,
        )
        return fig

    if div_df.empty or (div_df["mean_nfhs5"].isna().all() and div_df["mean_nfhs4"].isna().all()):
        return _empty_figure(
            "Revenue Division Comparison",
            "No division-level data available for the selected filters.",
        )

    sort_col = "mean_nfhs4" if (period_col == "nfhs4" and not div_df["mean_nfhs4"].isna().all()) else "mean_nfhs5"
    ordered = div_df.sort_values(sort_col, ascending=False).reset_index(drop=True)
    fig = go.Figure()

    if not ordered["mean_nfhs4"].isna().all():
        fig.add_trace(
            go.Bar(
                x=ordered["division"],
                y=ordered["mean_nfhs4"],
                name="NFHS-4 Mean (2015–16)",
                marker_color=NFHS4_COLOR,
                text=ordered["mean_nfhs4"].apply(lambda v: format_metric_value(v, unit)),
                textposition="outside",
                hovertemplate="<b>%{x} Division</b><br>NFHS-4 Mean: %{text}<extra></extra>",
            )
        )

    fig.add_trace(
        go.Bar(
            x=ordered["division"],
            y=ordered["mean_nfhs5"],
            name="NFHS-5 Mean (2019–21)",
            marker_color=NFHS5_COLOR,
            text=ordered["mean_nfhs5"].apply(lambda v: format_metric_value(v, unit)),
            textposition="outside",
            customdata=ordered["districts_with_data"],
            hovertemplate=(
                "<b>%{x} Division</b><br>NFHS-5 Mean: %{text}<br>"
                "Districts included: %{customdata}<extra></extra>"
            ),
        )
    )

    ymax_candidates = [ordered["mean_nfhs5"].max()]
    if not ordered["mean_nfhs4"].isna().all():
        ymax_candidates.append(ordered["mean_nfhs4"].max())
    ymax = float(np.nanmax(ymax_candidates))

    fig.update_layout(
        **_BASE_LAYOUT,
        title=dict(
            text="Revenue Division Averages (Unweighted District Means)<br>"
            "<sup style='color:#64748B'>10 districts per Revenue Division in full dataset</sup>",
            x=0.0,
            y=0.97,
            font=dict(size=15),
        ),
        barmode="group",
        xaxis_title="Odisha Revenue Division",
        yaxis_title=unit,
        yaxis=dict(range=[0, ymax * 1.2 if ymax > 0 else 10]),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0.0),
        height=420,
    )
    return fig


def build_relationship_scatter(
    merged_df: pd.DataFrame,
    x_label: str,
    y_label: str,
    x_unit: str,
    y_unit: str,
    corr: float | None,
    period_label: str,
) -> go.Figure:
    """Scatter plot showing district-level relationship between two selected indicators."""
    if merged_df.empty:
        return _empty_figure(
            "Indicator Relationship",
            "Not enough overlapping districts with valid values for both indicators.",
        )

    fig = go.Figure()
    for division in ["Central", "Northern", "Southern"]:
        part = merged_df[merged_df["division"] == division]
        if part.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=part["x_value"],
                y=part["y_value"],
                mode="markers+text",
                name=f"{division} Division",
                text=part["district"],
                textposition="top center",
                textfont=dict(size=9, color="#475569"),
                marker=dict(
                    color=DIVISION_COLORS[division],
                    size=11,
                    line=dict(width=1, color="#FFFFFF"),
                ),
                customdata=np.stack(
                    [part["x_reliability"], part["y_reliability"]], axis=-1
                ),
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    f"X: %{{x:.1f}} ({x_unit}) [Flag: %{{customdata[0]}}]<br>"
                    f"Y: %{{y:.1f}} ({y_unit}) [Flag: %{{customdata[1]}}]<extra></extra>"
                ),
            )
        )

    # Fit simple linear regression line via numpy when >= 3 points have non-zero variance
    if len(merged_df) >= 3 and merged_df["x_value"].std() > 0:
        slope, intercept = np.polyfit(merged_df["x_value"], merged_df["y_value"], 1)
        x_line = np.linspace(merged_df["x_value"].min(), merged_df["x_value"].max(), 50)
        y_line = slope * x_line + intercept
        fig.add_trace(
            go.Scatter(
                x=x_line,
                y=y_line,
                mode="lines",
                name="Linear trend (OLS)",
                line=dict(color="#334155", width=2, dash="dot"),
                hoverinfo="skip",
            )
        )

    corr_text = f"Pearson r = {corr:.3f} (n = {len(merged_df)})" if corr is not None else f"n = {len(merged_df)}"
    short_x = x_label if len(x_label) <= 55 else x_label[:52] + "..."
    short_y = y_label if len(y_label) <= 55 else y_label[:52] + "..."

    fig.update_layout(
        **_BASE_LAYOUT,
        title=dict(
            text=f"Cross-District Relationship ({period_label})<br>"
            f"<sup style='color:#64748B'>{corr_text} — association only, not causation</sup>",
            x=0.0,
            y=0.97,
            font=dict(size=15),
        ),
        xaxis_title=f"{short_x} [{x_unit}]",
        yaxis_title=f"{short_y} [{y_unit}]",
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0.0),
        height=480,
    )
    return fig
