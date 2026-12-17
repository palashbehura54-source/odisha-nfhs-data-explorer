# Odisha Data Explorer

An interactive Python & Streamlit analytics dashboard exploring district-level health, nutrition, education, and household infrastructure outcomes across **all 30 districts of Odisha, India**, comparing **NFHS-4 (2015–16)** and **NFHS-5 (2019–21)**.

---

## Project Overview

**Odisha Data Explorer** transforms raw National Family Health Survey (NFHS) district factsheets into a clean, reproducible analytical pipeline and an interactive dashboard. The codebase separates **data acquisition**, **data cleaning**, **statistical computation**, and **visualisation** from the Streamlit UI so every metric is testable, transparent, and interview-ready.

---

## Features

- **4 Period-Aware KPI Cards:** Average across district estimates, Median across district estimates, Highest District, and Lowest District—dynamically updating for NFHS-5, NFHS-4, or Change (with explicit units and percentage-point `pp` formatting), plus counts of valid, low-sample, and suppressed districts.
- **Interactive Sidebar Controls:** Filter by Odisha's 3 Revenue Divisions (**Central**, **Northern**, **Southern**), individual districts, indicator theme/category, primary indicator (`104` total), and survey period (`NFHS-5`, `NFHS-4`, or `Change`).
- **Period-Aware Survey Reliability Toggle:** Option to exclude low-sample estimates (`25–49 unweighted cases`) using `nfhs5_reliability` for NFHS-5, `nfhs4_reliability` for NFHS-4, and both periods for Change, while keeping suppressed cells (`<25 cases`) as `NaN`.
- **4 Interactive Plotly Visualisations:**
  1. **District Ranking Bar Chart** — sorted horizontal bars colored by Revenue Division with a filtered mean reference line and `*` markers for low-sample estimates.
  2. **NFHS-4 vs. NFHS-5 Shift Chart** — dumbbell chart showing each district's directional shift from 2015–16 to 2019–21.
  3. **Revenue Division Comparison** — grouped bar chart comparing unweighted division means across NFHS-4 and NFHS-5.
  4. **Two-Indicator Relationship Scatter** — cross-district scatter plot with OLS linear trendline (via NumPy) and Pearson correlation `r`.
- **Searchable Data Table & CSV Export:** Keyword search across districts, indicators, and themes, reliability filter, and one-click CSV download.
- **Verified Findings & Methodology:** Dynamically computed findings and transparent documentation of statistical caveats.

---

## Technology Stack

- **Language:** Python 3.11 (`3.11.18`)
- **Data Processing:** `pandas`, `numpy`
- **Visualisation:** `plotly`
- **Dashboard UI:** `streamlit`
- **Testing:** `pytest`
- **Version Control:** Git & GitHub

---

## Dataset Source, Attribution & Licensing

- **Original Publisher & Data Owner:** Ministry of Health and Family Welfare (**MoHFW**), Government of India, and International Institute for Population Sciences (**IIPS**), Mumbai — [nfhsiips.in](https://www.nfhsiips.in/nfhsuser/index.php).
- **Official Citation:**
  > International Institute for Population Sciences (IIPS) and ICF. 2021. *National Family Health Survey (NFHS-5), 2019–21: India / State & District Fact Sheets*. Mumbai: IIPS.
- **Survey Rounds:** National Family Health Survey **NFHS-5 (2019–21)** and **NFHS-4 (2015–16)** (Odisha NFHS-5 fieldwork implemented by IIHMR).
- **Upstream Extraction Software:** Local CSV preparation uses tabular extracts compiled from official MoHFW/IIPS Phase 2 PDFs by [`jvargh7/nfhs5_factsheets`](https://github.com/jvargh7/nfhs5_factsheets). That repository's **MIT License covers only its extraction software/scripts—not the NFHS survey data itself**.
- **Public Repository Data Policy:** Under IIPS terms of use, NFHS data is intended for personal, educational, or research purposes, and public redistribution without prior written permission from MoHFW/IIPS is not permitted. Accordingly, **raw and processed NFHS CSV files are excluded from Git** (`data/raw/*.csv`, `data/processed/*.csv`) and live only on your local machine. See [`data/raw/SOURCE_ATTRIBUTION.md`](data/raw/SOURCE_ATTRIBUTION.md).

---

## Project Structure

```text
Odisha-Data-Explorer/
├── .gitignore
├── LICENSE                             # MIT License (original repository code & docs only)
├── pyproject.toml
├── requirements.txt
├── README.md
├── app.py                              # Streamlit UI
├── data/
│   ├── raw/
│   │   ├── SOURCE_ATTRIBUTION.md       # Original publisher, IIPS citation, license notice
│   │   └── *.csv (gitignored)          # User's local authorized raw NFHS CSVs (not bundled)
│   └── processed/
│       └── *.csv (gitignored)          # Locally generated cleaned CSV (not bundled)
├── src/
│   ├── __init__.py
│   ├── acquire_data.py                 # Reproducible download & Odisha raw extraction
│   ├── data_loader.py                  # Cleaning, disambiguation, division mapping
│   ├── analytics.py                    # KPIs, division summaries, correlations, findings
│   └── charts.py                       # Reusable Plotly figure builders
└── tests/
    ├── test_analytics.py
    ├── test_app.py
    ├── test_charts.py
    └── test_data_loader.py
```

---

## Installation & Running Locally

### 1. Clone and activate the Python 3.11 virtual environment

```bash
git clone <your-repo-url>
cd Odisha-Data-Explorer
python3.11 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run tests (works immediately on a fresh clone)

All unit, chart, and Streamlit `AppTest` checks use self-contained synthetic fixtures and pass without local NFHS CSVs:

```bash
pytest -v
```

### 4. Obtain authorized NFHS data locally & prepare the cleaned dataset

Because NFHS data is not redistributed in this repository, you must obtain your own authorized local copy under MoHFW/IIPS terms (personal, educational, or research use):

1. Obtain the Odisha NFHS-4 & NFHS-5 district factsheet data from an authorized source (such as the official IIPS/NFHS portal at [nfhsiips.in](https://www.nfhsiips.in/nfhsuser/index.php)) and place the district table at `data/raw/odisha_nfhs_districts_raw.csv` with columns: `state`, `district`, `Indicator`, `NFHS5`, `NFHS4`, `Flag_NFHS5`, `Flag_NFHS4`.
   *(Note: `src/acquire_data.py` downloads from the third-party `jvargh7/nfhs5_factsheets` GitHub extraction mirror—**not** an official MoHFW/IIPS endpoint. Only run `python src/acquire_data.py --confirm-terms` locally if you have independently confirmed that accessing that mirror complies with MoHFW/IIPS terms for your personal, educational, or research use.)*
2. Clean and prepare `data/processed/odisha_nfhs_clean.csv`:

```bash
python src/data_loader.py
```

### 5. Launch the Streamlit dashboard

```bash
streamlit run app.py
```

Then open the local URL printed by Streamlit (typically `http://localhost:8501`). If local CSVs are missing, the app displays an on-screen setup guide instead of crashing.

---

## Key Verified Findings

The findings below were computed locally on the 30-district × 104-indicator Odisha NFHS-4/5 dataset (and the underlying calculation pipeline is verified with deterministic fixtures in [`tests/test_analytics.py`](tests/test_analytics.py)):

1. **Rapid Expansion in Sanitation & Menstrual Hygiene Access:**
   - Unweighted mean improved household sanitation (`Indicator #9`, `n=30`, `0` low-sample flags) rose from **28.5%** in NFHS-4 to **59.7%** in NFHS-5 (**+31.2 pp**), led by Khordha (**73.2%**) vs. Koraput (**39.4%**).
   - Hygienic menstrual protection among women age 15–24 (`Indicator #19`, `n=30`, `0` low-sample flags) climbed **+34.9 pp** from **45.7%** to **80.6%**, with Balangir gaining **+49.3 pp**.

2. **Child & Women's Anaemia Worsened Despite Healthcare Delivery Gains:**
   - Institutional births (`Indicator #42`) rose **+7.6 pp** to a district mean of **92.4%**, yet anaemia among children age 6–59 months (`Indicator #81`, `n=30`, `0` low-sample flags) increased **+17.9 pp** from **46.8%** to **64.7%** (peaking in Malkangiri at **78.7%**), and anaemia among all women age 15–49 (`Indicator #84`) rose **+11.3 pp** from **53.0%** to **64.3%**.

3. **Persistent Regional Divide Across Revenue Divisions:**
   - In NFHS-5, women with 10+ years of schooling (`Indicator #15`) averaged **37.7%** in Central Division and **34.7%** in Northern Division vs. **23.3%** in Southern Division (Jagatsinghapur **46.6%** vs. Malkangiri **14.0%**).
   - Under-5 child stunting (`Indicator #73`) averaged **39.0%** in Southern Division vs. **32.8%** in Northern and **23.2%** in Central Division (Malkangiri **44.3%** vs. Jagatsinghapur **13.2%**).

4. **Women's Secondary Schooling Strongly Correlates With Lower Early Marriage & Stunting:**
   - Across all 30 districts in NFHS-5 (`n=30`), women with 10+ years of schooling correlates negatively with marriage before age 18 (`Indicator #16`, Pearson `r = -0.793`) and with under-5 stunting (`Indicator #73`, Pearson `r = -0.745`). These ecological district-level correlations indicate structural co-variation, not individual-level causation.

---

## Methodology & Limitations

- **Percentage Points (`pp`) vs. Percentage Change:** Period shifts between NFHS-4 and NFHS-5 are reported in percentage points (`pp`) for `%` indicators, never mixed with relative `%` growth or non-percentage units (`Rs.`, `per 1,000 males`).
- **Average Across District Estimates vs. State Totals:** District averages weight all 30 districts equally; they differ from Odisha's population-weighted official state averages published in the state factsheet.
- **Period-Aware Survey Reliability Flags & Missingness:** NFHS suppresses estimates with `<25` unweighted cases (`181` cells in NFHS-5; `124` in NFHS-4) and flags estimates with `25–49` unweighted cases (`253` cells in NFHS-5; `160` in NFHS-4). Missing values remain `NaN`, and newly added NFHS-5 modules lack NFHS-4 baselines (`904` missing `NFHS4` cells). Low-sample exclusion checks `nfhs5_reliability` for NFHS-5, `nfhs4_reliability` for NFHS-4, and both periods for Change.
- **Stripped Official Footnote Definitions & Comparability:** The machine-readable CSV extraction does not preserve the complete official footnote definitions from the original MoHFW/IIPS factsheets. Some indicator definitions, reference periods, or survey-specific nuances may therefore require verification against the original official NFHS-4 and NFHS-5 PDFs before interpreting changes as directly comparable.
- **Disambiguation of PDF-Extracted Indicators:** Indicators `#86–#97` shared identical text in the raw district extract; cross-checking district averages against the Odisha state factsheet verified `[Women]` (`#86–#88`, `#92–#94`) vs. `[Men]` (`#89–#91`, `#95–#97`).
- **Timeliness:** Data reflects NFHS-5 fieldwork conducted in **2019–21**.

---

## Screenshots

> Add screenshots of your running dashboard here before pushing to GitHub (e.g. `docs/screenshots/dashboard_overview.png` and `docs/screenshots/relationship_scatter.png`).

---

## License

- **Project Code, Tests & Documentation:** Licensed under the [MIT License](LICENSE) (`Copyright (c) 2026 Palash Behura`).
- **Exclusions:** This MIT License **strictly excludes** the NFHS-4 and NFHS-5 survey data, factsheet figures, and any third-party materials. All NFHS data remains the intellectual property of the **Ministry of Health and Family Welfare (MoHFW), Government of India**, and the **International Institute for Population Sciences (IIPS)**, Mumbai, and is governed by MoHFW/IIPS terms of use. Upstream extraction scripts in `jvargh7/nfhs5_factsheets` carry their own MIT License (`Copyright (c) 2020 Jithin Sam Varghese`) covering extraction software only.
