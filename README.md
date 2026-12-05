# HealthLake-Payer-ETL-Governance

**HealthLake-Payer-ETL-Governance** is an enterprise Healthcare Payer Data Engineering, Data Governance, STTM, and AI Analytics platform built with **Python, Streamlit, DuckDB, Pandas, Plotly, and SQLite**.

It models real-world **Trizetto Facets** healthcare payer data workflows (`CMC_CLCL_CLAIM`, `CMC_CDML_CL_LINE`, `CMC_MEME_MEMBER`, `CMC_PRPR_PROVIDER`, `CMC_GRGR_GROUP`) from raw extraction through **Bronze → Silver (DQ & Quarantine) → Gold Analytical Marts**, complete with Source-to-Target Mapping (STTM), Data Scenario Analysis, Release/Feature Breakdown, and a multi-table DuckDB SQL Workbench.

---

## Key Capabilities

1. **Executive Healthcare Payer Dashboard**
   - Tracks Unique Claims, Total Billed, Net Paid, Denial Rate %, and overall Data Quality Health Score.
   - Interactive Plotly visualizations for Billed vs. Allowed vs. Paid by Line of Business (Commercial, Medicare Advantage, Medicaid), Claim Status distribution, and EDI 835 CARC Denial analysis.
2. **Data Profiler, 8-Rule Payer DQ Scorecard & Scenario Analyzer**
   - Automated column-level profiling (nulls, cardinality, min/max/mean/median, regex pattern detection for 10-digit NPI, ICD-10, ISO dates).
   - Cross-table **Referential Integrity & Data Quality** checks (orphan `MEME_CK` / `PRPR_ID`, duplicate `(CLCL_ID, CDML_SEQ_NO)` lines, paid > billed anomalies, date-order inversions).
   - **Data Scenario Analyzer**: Automatically detects reversals (`CLCL_CUR_STS = '91'`), denials (`11`), pended (`01`), COB (`COB_IND = 'Y'`), missing diagnoses, and late-arriving dimensions *before* functional requirements are finalized.
3. **Medallion ETL Pipeline (`Bronze → Silver → Gold`) & Interactive Sankey Lineage**
   - **Bronze**: Immutable raw landing with `_batch_id`, `_ingest_ts`, `_source_system`.
   - **Silver + DQ Quarantine**: Deduplication, type standardization, and routing of invalid records to `ERR_CLAIM_LINES` / `ERR_CLAIMS` with explicit `_dq_error_reason`.
   - **Gold**: Conformed `GLD_FCT_CLAIMS_MART` and `GLD_AGG_PAYER_LOB_KPI` marts built via DuckDB SQL.
4. **Source-to-Target Mapping (STTM) & Technical Spec Studio**
   - Interactive STTM matrix mapped to **Informatica PowerCenter / Ab Initio** patterns and SCD types.
   - One-click export of **Functional & Technical Specification** in Markdown and CSV.
5. **Multi-Table DuckDB SQL Workbench**
   - Query across all Facets source tables and Gold marts with built-in Healthcare Payer SQL templates (LOB Financials, Top CARC Denials, Orphan Key Audit, Duplicate Line Detection, Reversal Impact, Network INN vs. OON Spend).
6. **Data Governance, Initiatives, Releases, RAID & Facets Glossary**
   - Break initiatives into features and releases (`Release 1.0`, `1.1`, `2.0`), track **RAID** items (Risks, Assumptions, Issues, Dependencies), enforce an **ETL Design & Code Quality Checklist**, and reference the built-in **Facets & Healthcare Payer Glossary**.
7. **AI Data Assistant**
   - Natural-language chat and `sql:` queries powered by `Local (Free)`, `Ollama`, or `OpenAI`.

---

## Project Structure

```text
.
├── app.py                        # Streamlit HealthLake-Payer-ETL-Governance UI
├── core/
│   ├── __init__.py
│   ├── analytics.py              # Local NL/SQL CSV analytics engine
│   ├── auth.py                   # Password-hashed user authentication
│   ├── db.py                     # SQLite persistence (users, analyses, sttm, initiatives, raid, etl_runs)
│   ├── etl_pipeline.py           # Bronze -> Silver -> Gold Medallion ETL + DQ Quarantine
│   ├── facets_generator.py       # Synthetic Trizetto Facets payer data + Payer Glossary
│   ├── governance.py             # Initiatives/Releases, RAID log, ETL Quality Checklist
│   ├── llm.py                    # OpenAI & Ollama LLM connectors
│   ├── profiling.py              # Column profiling, 8-rule DQ scorecard, Scenario Analyzer
│   └── sttm.py                   # STTM matrix manager & Markdown/CSV Spec generator
├── tests/
│   └── test_platform.py          # Automated end-to-end unit & integration tests
├── requirements.txt
└── README.md
```

---

## Quick Start

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests
.\venv\Scripts\python.exe -m streamlit run app.py
```

Click **"Open HealthLake Studio (Facets + ETL)"** on the landing page to enter the full Healthcare Payer Studio directly.
