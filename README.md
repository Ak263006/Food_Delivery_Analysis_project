# Food Delivery Analysis — End-to-End Analytics Project (HCI / NASSCOM)

**Project No.:** 19  
**Domain:** Travel, Transport and Food  
**Core Stack:** Python (`pandas`, `numpy`, `matplotlib`, `seaborn`) • Oracle SQL (Star Schema DDL, Staging Merge, Analytical Queries, Views) & SQLite Verification • Interactive BI Dashboard & Power BI Export

---

## 1. Quick Start (Run End-to-End)

```powershell
# 1. Install dependencies (if not already installed)
pip install -r requirements.txt

# 2. Run the full pipeline (data generation -> cleaning -> SQL verification -> charts -> dashboard -> reports -> tests)
python app.py

# 3. Run and launch the live interactive dashboard on http://127.0.0.1:8501/food_delivery_dashboard.html
python app.py --serve
```

You can also open `dashboard/food_delivery_dashboard.html` directly in any browser (works 100% offline with live cross-filtering slicers and restaurant drill-down).

---

## 2. Project Structure

```text
food-delivery-analysis/
├── app.py                              # Single-command runner & local dashboard server
├── requirements.txt
├── README.md
├── dashboard/
│   └── food_delivery_dashboard.html    # Interactive Power BI-style offline dashboard
├── data/
│   ├── raw/
│   │   └── food_delivery_orders_raw.csv
│   ├── processed/
│   │   ├── cleaned_food_delivery_orders.csv
│   │   ├── food_delivery.db            # Local SQLite warehouse mirroring Oracle Star Schema
│   │   ├── data_quality_metrics.json
│   │   ├── verification_summary.json
│   │   ├── quarantine_*.csv            # Quarantined duplicates, invalid times & extreme outliers
│   │   └── sql_outputs/                # Exported query outputs & 5-restaurant verification
│   └── powerbi/                        # Star-schema CSVs (dim_restaurant, dim_rider, dim_date, fact_orders)
├── docs/
│   ├── problem_statement_and_kpis.md
│   └── er_star_schema.md               # Mermaid Star Schema ER Diagram
├── notebooks/
│   └── food_delivery_analysis.ipynb
├── powerbi/
│   ├── POWER_BI_BUILD_GUIDE.md         # Step-by-step guide to assemble & save .pbix
│   └── dax_measures.dax                # Production DAX measures
├── reports/
│   ├── data_quality_report.md
│   ├── insights_summary.md
│   └── figures/                        # High-DPI analytical PNG charts
├── sql/
│   └── oracle/
│       ├── 01_ddl_star_schema.sql
│       ├── 02_load_and_staging.sql
│       ├── 03_analytical_queries.sql
│       └── 04_views.sql
├── src/
│   ├── generate_dataset.py
│   ├── clean_data.py
│   ├── verify_analysis.py
│   ├── build_visuals_and_dashboard.py
│   ├── build_notebook.py
│   └── generate_reports.py
└── tests/
    └── test_food_delivery.py           # Automated acceptance & key test case suite
```

---

## 3. Verification & Acceptance Criteria Summary
- **Data Reconciliation:** `5,075` raw rows -> `75` duplicate `order_id`s removed, `13` invalid/non-positive delivery times removed, `42` extreme outliers (`> 120` min) quarantined -> **`4,945` clean analytical orders** reconciled 1:1 with SQL `fact_orders`.
- **Missing Ratings Handling:** `171` missing restaurant ratings and `172` missing delivery ratings preserved for delivery-time SLA calculations (`has_restaurant_rating` / `has_delivery_rating` flags) and excluded from rating denominators.
- **Five-Restaurant Verification:** Independent Python calculations match SQL outputs (`0.00` variance) across `REST_001`, `REST_002`, `REST_004`, `REST_008`, and `REST_011`.
- **Top 10 Restaurants & Delay Causes:** Ranked via SQL `DENSE_RANK()` (minimum 50 orders) and summarized across all delay root causes (`Heavy Traffic`, `Bad Weather`, `Restaurant Prep Delay`, `Rider Unavailability`, `Peak Hour Surge`, `Long Distance`).
- **Automated Tests:** `6/6` tests in `tests/test_food_delivery.py` passing.

---

## 4. Oracle SQL & Power BI Integration
- **Oracle Database:** Execute `sql/oracle/01_ddl_star_schema.sql` through `04_views.sql` in Oracle 19c/21c (after loading `data/raw/food_delivery_orders_raw.csv` into `stg_food_delivery_orders`).
- **Power BI Desktop (`.pbix`):** Follow `powerbi/POWER_BI_BUILD_GUIDE.md` using `data/powerbi/*.csv` and `powerbi/dax_measures.dax` to save `powerbi/food_delivery_dashboard.pbix` (note: Power BI Desktop is not pre-installed in this environment, so the interactive HTML dashboard provides immediate live execution while `.pbix` build artifacts are included).

---

## 5. Demo Video Walkthrough Script (2–3 Minutes)
1. **Problem & Schema (30s):** Open `docs/problem_statement_and_kpis.md` and `docs/er_star_schema.md`.
2. **Live Pipeline & Tests (45s):** Run `python app.py` in terminal showing raw->clean reconciliation and `6/6` tests passing.
3. **Oracle SQL & Verification (30s):** Show `sql/oracle/03_analytical_queries.sql` and `reports/data_quality_report.md` (5-restaurant verification table).
4. **Interactive Dashboard Demo (45s):** Open `dashboard/food_delivery_dashboard.html`, slice by City / Weather / Traffic, highlight Top 10 restaurants & Delay Causes, and click a restaurant row for order-level drill-down.
