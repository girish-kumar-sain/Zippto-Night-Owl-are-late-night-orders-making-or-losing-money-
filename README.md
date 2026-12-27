# Zippto Night Owl: Midnight Delivery Analytics

India AI Open — Round 2, Data Analyst (Build).  
End-to-end analysis settling the **CFO vs. Growth** debate over Zippto's midnight-to-4 AM delivery pilot (4 cities, 16 weeks, 340,249 raw order rows).

**Live Links**
- **Interactive Dashboard (Streamlit):** https://8nj4czvbyzyfcmykxjz55q.streamlit.app/
- **1-Page CFO Memo (PDF):** [reports/Zippto_Night_Owl_CFO_Memo.pdf](https://github.com/girish-kumar-sain/Zippto-Night-Owl-are-late-night-orders-making-or-losing-money-/blob/main/reports/Zippto_Night_Owl_CFO_Memo.pdf)
- **Full Report (PDF):** [reports/Zippto_Night_Owl_Full_Report.pdf](https://github.com/girish-kumar-sain/Zippto-Night-Owl-are-late-night-orders-making-or-losing-money-/blob/main/reports/Zippto_Night_Owl_Full_Report.pdf)
- **Repository:** https://github.com/girish-kumar-sain/Zippto-Night-Owl-are-late-night-orders-making-or-losing-money-

## Executive Verdict

**Conditional Keep — End Free Delivery & Consolidate Low-Density Hubs.**
- **Night delivery is variable-margin positive** (`+₹48.71/order` blended; `+₹61.99/order` at ₹25 fee) but **net-margin negative** (`−₹21.52/order`, `−₹6.32L` total over 8 weeks) due to fixed store overhead (`₹2,300/store-night`, `₹20.61L` across 896 operating store-nights).
- **83.8% of losses come from Hyderabad (`−₹52.14/ord`) and Gurugram (`−₹50.65/ord`)**, which run at ~23 ord/store-night vs ~37 breakeven at ₹25 fee. **Bengaluru (`SBEN01`: `+₹0.25/ord`) and Mumbai** are already near/above breakeven at ₹25 fee.
- **Free delivery (₹0) destroyed margin and suffered severe novelty decay:** +14.85% overall lift hides a collapse from **+36.6% (W9) → +7.5% (W15, NS) → −0.03% (W16, p = 0.994)** (`−4.26 pp/wk`, `p = 0.0022`). Variable CM fell **−₹12.48/user (−31.0%)**.
- **No daytime habit spillover:** Neither observational DiD (`−0.053 ord`, `p = 0.089`) nor causal experiment ITT (`+0.033 ord`, `p = 0.275`; CUPED `p = 0.112`) shows night orders lifting daytime orders.

## Key Deliverables

| Artifact | Path |
| :--- | :--- |
| **1-Page CFO Decision Memo (PDF & MD)** | [reports/Zippto_Night_Owl_CFO_Memo.pdf](reports/Zippto_Night_Owl_CFO_Memo.pdf) · [reports/CFO_MEMO.md](reports/CFO_MEMO.md) |
| **Full Analysis Report (PDF)** | [reports/Zippto_Night_Owl_Full_Report.pdf](reports/Zippto_Night_Owl_Full_Report.pdf) |
| **Interactive Dashboard (+ Ask the Data chat)** | [Live App (Streamlit)](https://8nj4czvbyzyfcmykxjz55q.streamlit.app/) · [app.py](app.py) |
| **Reproducible DuckDB SQL** | [sql/01_cleaning_and_schema.sql](sql/01_cleaning_and_schema.sql) · [sql/02_twelve_questions.sql](sql/02_twelve_questions.sql) · [sql/03_unit_economics.sql](sql/03_unit_economics.sql) · [sql/04_experiment_analysis.sql](sql/04_experiment_analysis.sql) · [sql/05_bonus_spillover.sql](sql/05_bonus_spillover.sql) |
| **ETL, Analytics & Report Scripts** | [src/pipeline.py](src/pipeline.py) · [src/analyze.py](src/analyze.py) · [src/ask_data.py](src/ask_data.py) · [src/generate_reports.py](src/generate_reports.py) |
| **Generated Tables & Charts** | `outputs/tables/` · `outputs/charts/` |

## The 12 Business Questions — Summary Table

| # | Question | Verified Answer |
| :---: | :--- | :--- |
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** |
| 2 | Net GMV by city since launch, ranked | 1. Bengaluru **₹32,123,771.74** · 2. Mumbai **₹29,164,027.49** · 3. Gurugram **₹17,017,372.66** · 4. Hyderabad **₹16,815,852.52** |
| 3 | Night share of orders since launch (%) | **16.8904%** (29,343 / 173,726) |
| 4 | AOV (GMV) night vs day since launch | Night **₹475.08** · Day **₹575.30** |
| 5 | On-time % night vs day since launch | Night **80.3122%** (15m SLA) · Day **66.5840%** (10m SLA) |
| 6 | Contribution margin / order night vs day | Night **−₹21.52** (pre-store +₹48.71) · Day **+₹97.17** (896 store-nights, 0 empty) |
| 7 | Most negative city (CM / night order) | **Hyderabad (−₹52.14)** (Gurugram −₹50.65, Mumbai −₹9.41, Bengaluru −₹1.77) |
| 8 | Night repeat rate (≥2 orders since launch) | **85.7159%** (7,687 / 8,968 customers) |
| 9 | Refund rate (refunded GMV / GMV) night vs day | Night **2.7188%** · Day **1.8104%** (parent-linked via `order_id`) |
| 10 | Duplicate order rows removed | **3,702** (1,133 exact + 2,569 cross-source / city-variant) |
| 11 | Raw rows with timestamps in UTC | **102,224** (30.0439%) |
| 12 | Experiment: night orders/user & % lift | Free Delivery **0.7467** vs Control **0.6501** · Lift **+14.855%** (`p = 1.66e−10`) |

*Full SQL queries for every question are in [`sql/02_twelve_questions.sql`](sql/02_twelve_questions.sql).*

## Reproduce Locally

```bash
python -m venv .venv
.venv/Scripts/activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python src/pipeline.py         # Cleans data/raw -> data/processed/zippto.duckdb + Parquet + M1 audit
python src/analyze.py          # Computes Q1-Q12, M2, M4, Bonus analyses + 8 PNG charts
python src/generate_reports.py # Generates 1-page CFO Memo PDF & Full Report PDF
streamlit run app.py           # Launches interactive dashboard + Ask the Data chat
```

## Deploy Live Dashboard (Streamlit Community Cloud)

1. Push this repository to a **public** GitHub repo (ensure `data/processed/*.parquet` and `data/processed/zippto.duckdb` or `data/raw/` are included so Streamlit Cloud runs standalone).
2. Visit [share.streamlit.io](https://share.streamlit.io) → **New app** → select your repo, branch `main`, main file `app.py` → **Deploy**.
3. Copy the live URL and PDF report links into your submission form.
