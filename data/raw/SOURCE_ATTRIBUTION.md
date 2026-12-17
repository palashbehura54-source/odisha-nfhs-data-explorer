# Dataset Source Attribution & Licensing Notice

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

## Important Survey Notes & Flags
- `Flag_NFHS5` and `Flag_NFHS4` preserve official NFHS reliability annotations:
  - `( )` / `parentheses`: Estimate is based on **25–49 unweighted cases** (interpret with caution).
  - `*`: Percentage **not shown**; based on **fewer than 25 unweighted cases**.
  - `NA` / missing: Data not available in the factsheet.
- Raw files placed locally under `data/raw/` are never modified by `src/data_loader.py`.
