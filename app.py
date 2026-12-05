import html
import io
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.analytics import answer_chat_query, dataset_overview
from core.db import add_analysis, get_etl_runs, init_db
from core.etl_pipeline import run_medallion_etl
from core.facets_generator import PAYER_GLOSSARY, generate_facets_payer_dataset
from core.governance import (
    ETL_DESIGN_CHECKLIST,
    add_initiative,
    add_raid_item,
    get_initiatives_df,
    get_raid_df,
)
from core.llm import answer_with_ollama, answer_with_openai, ollama_status
from core.profiling import (
    analyze_data_scenarios,
    evaluate_payer_dq_rules,
    profile_dataframe,
)
from core.sql_engine import run_sql_query
from core.sttm import (
    add_sttm_mapping,
    generate_technical_spec_markdown,
    get_sttm_df,
)
from core.theme import (
    CERTIVA_LOGO_SVG,
    apply_certiva_plotly,
    build_certiva_css,
    get_palette,
)

st.set_page_config(
    page_title="HealthLake-Payer-ETL-Governance | Healthcare Payer Data Eng & Governance",
    layout="wide",
)


@dataclass
class ChatMessage:
    role: str
    content: str


SQL_TEMPLATES: Dict[str, str] = {
    "1. Payer Financial Summary by LOB": """SELECT
    m.LOB,
    COUNT(DISTINCT c.CLCL_ID) AS total_claims,
    ROUND(SUM(l.CDML_CHG_AMT), 2) AS total_billed,
    ROUND(SUM(l.CDML_ALLOW), 2) AS total_allowed,
    ROUND(SUM(l.CDML_PAID_AMT), 2) AS net_paid
FROM CMC_CDML_CL_LINE l
JOIN CMC_CLCL_CLAIM c ON l.CLCL_ID = c.CLCL_ID
LEFT JOIN CMC_MEME_MEMBER m ON c.MEME_CK = m.MEME_CK
GROUP BY m.LOB
ORDER BY net_paid DESC;""",
    "2. Top Denial CARC Codes": """SELECT
    COALESCE(NULLIF(CARC_CD, ''), 'NO_CARC') AS carc_code,
    COUNT(*) AS denied_lines,
    ROUND(SUM(CDML_CHG_AMT), 2) AS denied_billed_amt
FROM CMC_CDML_CL_LINE l
JOIN CMC_CLCL_CLAIM c ON l.CLCL_ID = c.CLCL_ID
WHERE c.CLCL_CUR_STS = '11'
GROUP BY carc_code
ORDER BY denied_lines DESC;""",
    "3. Orphan Member & Provider Integrity Audit": """SELECT
    'Orphan MEME_CK' AS check_type,
    COUNT(*) AS failed_claims
FROM CMC_CLCL_CLAIM c
LEFT JOIN CMC_MEME_MEMBER m ON c.MEME_CK = m.MEME_CK
WHERE m.MEME_CK IS NULL
UNION ALL
SELECT
    'Orphan PRPR_ID' AS check_type,
    COUNT(*) AS failed_claims
FROM CMC_CLCL_CLAIM c
LEFT JOIN CMC_PRPR_PROVIDER p ON c.PRPR_ID = p.PRPR_ID
WHERE p.PRPR_ID IS NULL;""",
    "4. Duplicate Claim Line Detection": """SELECT
    CLCL_ID,
    CDML_SEQ_NO,
    COUNT(*) AS duplicate_count
FROM CMC_CDML_CL_LINE
GROUP BY CLCL_ID, CDML_SEQ_NO
HAVING COUNT(*) > 1;""",
    "5. Reversal / Voided Claims Impact (Status 91)": """SELECT
    CLCL_CUR_STS,
    COUNT(DISTINCT CLCL_ID) AS claim_count,
    ROUND(SUM(CLCL_TOT_CHG), 2) AS total_charges,
    ROUND(SUM(CLCL_TOT_PAYABLE), 2) AS total_payable
FROM CMC_CLCL_CLAIM
GROUP BY CLCL_CUR_STS
ORDER BY claim_count DESC;""",
    "6. Provider Network (INN vs OON) Spend": """SELECT
    COALESCE(p.NETWORK_STATUS, 'UNKNOWN') AS network_status,
    COALESCE(p.SPECIALTY, 'UNKNOWN') AS specialty,
    COUNT(DISTINCT c.CLCL_ID) AS claim_count,
    ROUND(SUM(c.CLCL_TOT_PAYABLE), 2) AS total_paid
FROM CMC_CLCL_CLAIM c
LEFT JOIN CMC_PRPR_PROVIDER p ON c.PRPR_ID = p.PRPR_ID
GROUP BY network_status, specialty
ORDER BY total_paid DESC
LIMIT 15;""",
}


def init_state() -> None:
    init_db()
    if "messages" not in st.session_state:
        st.session_state.messages: List[ChatMessage] = [
            ChatMessage(
                role="assistant",
                content=(
                    "Welcome to **HealthLake-Payer-ETL-Governance** — Healthcare Payer Data Engineering, Governance & AI Analytics.\n\n"
                    "Try queries on the active dataset:\n"
                    "- `dataset overview`\n"
                    "- `show missing values`\n"
                    "- `sum of CDML_PAID_AMT by CARC_CD`\n"
                    "- `top 10 by CLCL_TOT_PAYABLE`\n"
                    "- `sql: select CLCL_CUR_STS, count(*) as cnt from data group by CLCL_CUR_STS`\n"
                ),
            )
        ]
    if "df" not in st.session_state:
        st.session_state.df = None
    if "file_name" not in st.session_state:
        st.session_state.file_name = ""
    if "facets_tables" not in st.session_state:
        st.session_state.facets_tables = {}
    if "etl_result" not in st.session_state:
        st.session_state.etl_result = None
    if "current_user" not in st.session_state:
        st.session_state.current_user: Optional[Dict] = None
    if "page" not in st.session_state:
        st.session_state.page = "Marketing"
    if "ai_provider" not in st.session_state:
        st.session_state.ai_provider = "Local (Free)"
    if "openai_api_key" not in st.session_state:
        st.session_state.openai_api_key = ""
    if "ollama_model" not in st.session_state:
        st.session_state.ollama_model = "llama3.1:8b"
    if "theme_mode" not in st.session_state:
        st.session_state.theme_mode = "light"


def ensure_facets_loaded(n_claims: int = 600) -> None:
    if not st.session_state.facets_tables:
        tables = generate_facets_payer_dataset(seed=42, n_claims=n_claims)
        st.session_state.facets_tables = tables
        st.session_state.df = tables["CMC_CLCL_CLAIM"]
        st.session_state.file_name = "CMC_CLCL_CLAIM (Facets Synthetic)"


def render_global_styles() -> None:
    st.markdown(build_certiva_css(st.session_state.get("theme_mode", "light")), unsafe_allow_html=True)


def render_top_brand_bar(key_prefix: str) -> None:
    st.markdown(
        """
        <div class="cv-strip">
            <span class="cv-strip-badge"><span class="cv-strip-dot"></span>HEALTHLAKE ENTERPRISE</span>
            <span>Trizetto Facets Medallion ETL &bull; Bronze &rarr; Silver &rarr; Gold &bull; STTM &amp; DuckDB Governance</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    nav_l, nav_r = st.columns([5, 1.3], vertical_alignment="center")
    with nav_l:
        st.markdown(
            f"""
            <div class="cv-navbar">
                <div class="cv-brand-wrap">
                    {CERTIVA_LOGO_SVG}
                    <span class="cv-brand-title">HealthLake</span>
                    <span class="cv-brand-pill">Payer ETL &amp; Governance</span>
                </div>
                <span style="font-size:12.5px;font-weight:600;color:var(--cv-text-muted);">
                    Facets &bull; Medallion &bull; STTM &bull; DQ
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with nav_r:
        is_dark = st.session_state.get("theme_mode", "light") == "dark"
        label = "Light Mode" if is_dark else "Dark Mode"
        if st.button(label, key=f"{key_prefix}_theme_toggle", use_container_width=True):
            st.session_state.theme_mode = "light" if is_dark else "dark"
            st.rerun()


def render_page_banner(breadcrumb: str, badge: str, title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="cv-page-banner">
            <div class="cv-breadcrumb">HealthLake Studio / <span>{breadcrumb}</span></div>
            <div class="cv-banner-badge">{badge}</div>
            <div class="cv-page-title">{title}</div>
            <p class="cv-page-sub">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_feature_card(num: str, pill: str, title: str, desc: str, tags: List[str]) -> None:
    tag_html = "".join(f'<span class="cv-feat-tag">{tag}</span>' for tag in tags)
    st.markdown(
        f"""
        <div class="cv-feat-card">
            <div class="cv-feat-top">
                <span class="cv-feat-num">{num}</span>
                <span class="cv-feat-pill">{pill}</span>
            </div>
            <div class="cv-feat-title">{title}</div>
            <div class="cv-feat-desc">{desc}</div>
            <div class="cv-feat-tags">{tag_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def init_workspace_session() -> Dict:
    user = {
        "id": 0,
        "name": "HealthLake Workspace",
        "email": "workspace@healthlake.local",
        "company": "Healthcare Payer Studio",
        "created_at": datetime.now().strftime("%Y-%m-%d"),
    }
    st.session_state.current_user = user
    ensure_facets_loaded()
    if st.session_state.etl_result is None:
        st.session_state.etl_result = run_medallion_etl(st.session_state.facets_tables)
    return user


def enter_demo_workspace() -> None:
    init_workspace_session()
    st.session_state.page = "App"
    st.rerun()


def marketing_homepage() -> None:
    render_top_brand_bar("mkt")
    st.markdown(
        """
        <div class="cv-hero-banner">
            <div class="cv-hero-eyebrow">Healthcare Payer Data Engineering &amp; Governance</div>
            <h1 class="cv-hero-title">HealthLake-Payer-ETL-Governance</h1>
            <p class="cv-hero-subtitle">
                Enterprise Healthcare Payer Data Engineering, Governance, STTM &amp; ETL Technical Analysis Platform.
                Built for Trizetto Facets Claims, Member &amp; Provider profiling, Medallion (Bronze &rarr; Silver &rarr; Gold)
                ETL pipelines, Source-to-Target Mapping (STTM), Data Quality gates, DuckDB SQL, and AI analytics.
            </p>
            <div class="cv-hero-metrics">
                <span class="cv-hero-chip">Facets 5-Table Model</span>
                <span class="cv-hero-chip">8-Rule Payer DQ Gates</span>
                <span class="cv-hero-chip">Bronze &rarr; Silver &rarr; Gold</span>
                <span class="cv-hero-chip">DuckDB OLAP Workbench</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([1.3, 1])
    with c1:
        if st.button("Open HealthLake Studio (Facets + ETL)", type="primary", use_container_width=True):
            enter_demo_workspace()
    with c2:
        if st.button("Architecture Overview", use_container_width=True):
            st.session_state.page = "Product"
            st.rerun()

    st.markdown(
        """
        <div class="cv-trust-bar">
            <span class="cv-trust-label">Standards &amp; Platforms</span>
            <div class="cv-trust-items">
                <span class="cv-trust-item">Trizetto Facets</span>
                <span class="cv-trust-item">Medallion Lakehouse</span>
                <span class="cv-trust-item">EDI 835 CARC / RARC</span>
                <span class="cv-trust-item">DuckDB SQL</span>
                <span class="cv-trust-item">Informatica &amp; Ab Initio STTM</span>
                <span class="cv-trust-item">NPI &amp; ICD-10 Compliance</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Enterprise Capabilities Aligned to Healthcare Payer Data Leadership")
    col1, col2, col3 = st.columns(3)
    with col1:
        render_feature_card(
            "01",
            "Profiling & DQ",
            "Facets Data Profiling & Scenario Analysis",
            "Automated column profiling, 8-rule Payer DQ Scorecard (NPI, ICD-10, orphan keys), and edge-case "
            "scenario detection (reversals, voids, denials, COB, duplicates) prior to functional specs.",
            ["Column Profiler", "8-Rule DQ", "Scenario Analyzer"],
        )
    with col2:
        render_feature_card(
            "02",
            "Medallion ETL",
            "Medallion ETL & STTM Spec Studio",
            "Live Bronze to Silver to Gold ETL runner with DQ quarantine routing, interactive Sankey lineage, "
            "Informatica/Ab Initio pattern STTM matrix, and 1-click Markdown/CSV spec export.",
            ["Bronze-Silver-Gold", "Sankey Lineage", "STTM Export"],
        )
    with col3:
        render_feature_card(
            "03",
            "Governance & SQL",
            "Governance, Releases & DuckDB SQL",
            "Initiative-to-Feature release breakdown, RAID log, ETL design quality checklist, "
            "Facets glossary, multi-table SQL workbench, and AI natural-language analytics.",
            ["RAID & Releases", "DuckDB SQL", "AI Analytics"],
        )


def product_overview_page() -> None:
    render_top_brand_bar("prod")
    render_page_banner(
        "Architecture Overview",
        "Platform Architecture",
        "Facets OLTP to Medallion Gold Analytical Marts",
        "End-to-end governed payer data pipeline from Trizetto Facets extraction through automated DQ quarantine and Gold BI marts.",
    )
    stages = [
        ("01", "Source Layer", "Source Extraction (Facets OLTP)", "Ingests CMC_CLCL_CLAIM, CMC_CDML_CL_LINE, CMC_MEME_MEMBER, CMC_PRPR_PROVIDER, and CMC_GRGR_GROUP.", ["Facets", "Claims & Lines", "Members & Providers"]),
        ("02", "Bronze Layer", "Immutable Raw Landing", "Captures raw payer extracts with deterministic _batch_id, _ingest_ts, and _source_system audit columns.", ["Audit Lineage", "Batch Tracking", "Immutable Raw"]),
        ("03", "Silver + DQ", "Cleansing & Error Quarantine", "Deduplicates (CLCL_ID, CDML_SEQ_NO), validates dates/NPI/ICD-10, and routes failures to ERR_CLAIM_LINES / ERR_CLAIMS.", ["Deduplication", "DQ Quarantine", "8 Payer Rules"]),
        ("04", "Gold Marts", "Conformed Analytical Marts", "Builds GLD_FCT_CLAIMS_MART and GLD_AGG_PAYER_LOB_KPI powered by DuckDB SQL for payer KPIs and CARC denials.", ["DuckDB OLAP", "LOB Financials", "CARC Analytics"]),
        ("05", "Governance", "STTM, Releases & RAID Control", "Manages Source-to-Target Mapping specs, Release 1.0–2.0 breakdown, RAID tracking, and ETL code review gates.", ["STTM Matrix", "RAID Log", "ETL Checklist"]),
        ("06", "AI Studio", "Natural-Language & SQL Copilot", "Interactive chat and sql: execution across uploaded CSVs and Facets tables via Local, Ollama, or OpenAI.", ["Local Free", "Ollama", "OpenAI"]),
    ]
    row1 = st.columns(3)
    for col, stage in zip(row1, stages[:3]):
        with col:
            render_feature_card(*stage)
    row2 = st.columns(3)
    for col, stage in zip(row2, stages[3:]):
        with col:
            render_feature_card(*stage)

    b1, b2 = st.columns(2)
    with b1:
        if st.button("Open HealthLake Studio", type="primary", use_container_width=True):
            enter_demo_workspace()
    with b2:
        if st.button("Back to Home", use_container_width=True):
            st.session_state.page = "Marketing"
            st.rerun()


def download_csv_button(df: pd.DataFrame, label: str, file_name: str, key: str) -> None:
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    st.download_button(
        label=label,
        data=csv_buffer.getvalue(),
        file_name=file_name,
        mime="text/csv",
        key=key,
    )


def render_executive_dashboard() -> None:
    render_page_banner(
        "Executive Dashboard",
        "Executive Telemetry",
        "Executive Healthcare Payer & Data Health Dashboard",
        "Live claim financial telemetry, EDI 835 CARC denial distribution, and Gold LOB KPI marts.",
    )
    theme_mode = st.session_state.get("theme_mode", "light")
    ensure_facets_loaded()
    if st.session_state.etl_result is None:
        st.session_state.etl_result = run_medallion_etl(st.session_state.facets_tables)

    etl = st.session_state.etl_result
    gold_fct = etl["gold"]["GLD_FCT_CLAIMS_MART"]
    gold_kpi = etl["gold"]["GLD_AGG_PAYER_LOB_KPI"]

    total_claims = int(gold_fct["CLCL_ID"].nunique())
    total_billed = float(gold_fct["BILLED_AMT"].sum())
    net_paid = float(gold_fct["PAID_AMT"].sum())
    denial_rate = round(float((gold_fct["CLAIM_STATUS_CD"] == "11").mean() * 100), 2)
    dq_score = etl["dq_score"]

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Unique Claims", f"{total_claims:,}")
    k2.metric("Total Billed", f"${total_billed:,.0f}")
    k3.metric("Net Paid", f"${net_paid:,.0f}")
    k4.metric("Denial Rate", f"{denial_rate}%")
    k5.metric("DQ Health Score", f"{dq_score}%")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Billed vs Allowed vs Paid by Line of Business")
        lob_agg = gold_kpi.groupby("LOB", as_index=False)[["TOTAL_BILLED", "TOTAL_ALLOWED", "TOTAL_PAID"]].sum()
        fig_lob = px.bar(
            lob_agg,
            x="LOB",
            y=["TOTAL_BILLED", "TOTAL_ALLOWED", "TOTAL_PAID"],
            barmode="group",
        )
        st.plotly_chart(apply_certiva_plotly(fig_lob, theme_mode), use_container_width=True)

    with c2:
        st.markdown("#### Claim Status Distribution (Paid / Denied / Reversed / Pended)")
        sts_df = gold_fct.groupby("CLAIM_STATUS_DESC", as_index=False)["CLCL_ID"].nunique()
        sts_df.columns = ["Status", "Claims"]
        fig_sts = px.pie(sts_df, names="Status", values="Claims", hole=0.45)
        st.plotly_chart(apply_certiva_plotly(fig_sts, theme_mode), use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        st.markdown("#### Top Denial CARC Codes (EDI 835)")
        denied = gold_fct[gold_fct["CLAIM_STATUS_CD"] == "11"]
        carc_df = denied["CARC_CD"].replace("", "UNSPECIFIED").value_counts().reset_index()
        carc_df.columns = ["CARC Code", "Denied Lines"]
        fig_carc = px.bar(carc_df, x="CARC Code", y="Denied Lines")
        st.plotly_chart(apply_certiva_plotly(fig_carc, theme_mode), use_container_width=True)

    with c4:
        st.markdown("#### Gold LOB & Network KPI Mart (`GLD_AGG_PAYER_LOB_KPI`)")
        st.dataframe(gold_kpi, use_container_width=True)


def render_profiler_and_scenarios() -> None:
    render_page_banner(
        "Data Profiler & Scenarios",
        "Data Quality & Profiling",
        "Data Profiler, DQ Scorecard & Scenario Analyzer",
        "Column-level profiling, 8-rule payer referential integrity audit, and pre-spec edge-case scenario discovery.",
    )
    ensure_facets_loaded()

    src_col1, src_col2 = st.columns([2, 1])
    with src_col1:
        table_options = list(st.session_state.facets_tables.keys())
        if st.session_state.etl_result:
            table_options += list(st.session_state.etl_result["gold"].keys())
        if st.session_state.df is not None and st.session_state.file_name.endswith(".csv"):
            table_options.insert(0, f"Uploaded: {st.session_state.file_name}")
        selected_table = st.selectbox("Select Table / Layer to Profile", table_options)

    with src_col2:
        uploaded = st.file_uploader("Or Upload Custom CSV", type=["csv"], key="profiler_upload")
        if uploaded is not None:
            st.session_state.df = pd.read_csv(uploaded)
            st.session_state.file_name = uploaded.name
            st.success(f"Loaded {uploaded.name}")

    if selected_table.startswith("Uploaded: "):
        active_df = st.session_state.df
    elif selected_table in st.session_state.facets_tables:
        active_df = st.session_state.facets_tables[selected_table]
    else:
        active_df = st.session_state.etl_result["gold"][selected_table]

    t1, t2, t3 = st.tabs(["Column Profiling", "Payer DQ Scorecard (8 Rules)", "Data Scenario Analyzer"])
    with t1:
        st.markdown(f"**Table:** `{selected_table}` | **Rows:** `{len(active_df):,}` | **Columns:** `{len(active_df.columns)}`")
        prof_df = profile_dataframe(active_df)
        st.dataframe(prof_df, use_container_width=True)
        download_csv_button(prof_df, "Export Profile CSV", f"profile_{selected_table}.csv", "dl_prof")

    with t2:
        dq_df, overall_score = evaluate_payer_dq_rules(st.session_state.facets_tables)
        st.metric("Overall Facets Payer DQ Score", f"{overall_score}%")
        st.dataframe(dq_df, use_container_width=True)
        download_csv_button(dq_df, "Export DQ Scorecard CSV", "payer_dq_scorecard.csv", "dl_dq")

    with t3:
        st.info(
            "Analyzes business & edge-case data scenarios in source/target layers **before** writing functional ETL requirements."
        )
        scen_df = analyze_data_scenarios(active_df, st.session_state.facets_tables)
        if scen_df.empty:
            st.success("No edge-case anomalies detected in this table.")
        else:
            st.dataframe(scen_df, use_container_width=True)
            download_csv_button(scen_df, "Export Scenario Analysis CSV", "data_scenarios.csv", "dl_scen")


def render_medallion_etl() -> None:
    render_page_banner(
        "Medallion ETL & Lineage",
        "Medallion Pipeline",
        "Medallion ETL Pipeline (Bronze -> Silver -> Gold) & Data Lineage",
        "Run deterministic Facets-to-Gold lakehouse pipelines with DQ quarantine routing and live Sankey lineage.",
    )
    theme_mode = st.session_state.get("theme_mode", "light")
    p = get_palette(theme_mode)
    ensure_facets_loaded()

    c1, c2 = st.columns([1, 3])
    with c1:
        n_claims = st.slider("Synthetic Facets Claims", min_value=200, max_value=2000, value=600, step=100)
        if st.button("Regenerate Facets & Run ETL", type="primary", use_container_width=True):
            st.session_state.facets_tables = generate_facets_payer_dataset(seed=42, n_claims=n_claims)
            st.session_state.etl_result = run_medallion_etl(st.session_state.facets_tables)
            st.success("Medallion ETL Pipeline executed successfully!")

    if st.session_state.etl_result is None:
        st.session_state.etl_result = run_medallion_etl(st.session_state.facets_tables)

    etl = st.session_state.etl_result
    m = etl["metrics"]
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Batch ID", etl["batch_id"][-10:])
    k2.metric("Bronze Rows", f"{m['bronze_rows']:,}")
    k3.metric("Silver Cleansed", f"{m['silver_rows']:,}")
    k4.metric("DQ Quarantine", f"{m['quarantine_rows']:,}")
    k5.metric("Gold Mart Rows", f"{m['gold_rows']:,}")

    # Interactive Sankey Lineage Diagram
    st.markdown("#### Interactive End-to-End Data Lineage (Facets -> Bronze -> Silver/Quarantine -> Gold)")
    fig_sankey = go.Figure(
        data=[
            go.Sankey(
                    node=dict(
                    pad=18,
                    thickness=22,
                    line=dict(color=p["border_strong"], width=0.8),
                    label=[
                        "Facets OLTP Extract",
                        "Bronze Raw Landing",
                        "Silver Cleansed & Conformed",
                        "DQ Quarantine (ERR_*)",
                        "Gold FCT_CLAIMS_MART",
                        "Gold AGG_PAYER_LOB_KPI",
                    ],
                    color=["#0056D2", "#4338CA", "#16834A", "#C62828", "#0284C7", "#B7791F"],
                ),
                link=dict(
                    source=[0, 1, 1, 2, 2],
                    target=[1, 2, 3, 4, 5],
                    color=[
                        "rgba(0, 86, 210, 0.25)",
                        "rgba(22, 131, 74, 0.28)",
                        "rgba(198, 40, 40, 0.30)",
                        "rgba(2, 132, 199, 0.28)",
                        "rgba(183, 121, 31, 0.28)",
                    ],
                    value=[
                        m["bronze_rows"],
                        m["silver_rows"],
                        max(1, m["quarantine_rows"]),
                        len(etl["gold"]["GLD_FCT_CLAIMS_MART"]),
                        len(etl["gold"]["GLD_AGG_PAYER_LOB_KPI"]) * 10,
                    ],
                ),
            )
        ]
    )
    apply_certiva_plotly(fig_sankey, theme_mode, height=320)
    st.plotly_chart(fig_sankey, use_container_width=True)

    t1, t2, t3 = st.tabs(["Gold Analytical Marts", "DQ Quarantine / Error Tables", "ETL Run Audit Log"])
    with t1:
        gold_name = st.selectbox("Select Gold Table", list(etl["gold"].keys()))
        gdf = etl["gold"][gold_name]
        st.dataframe(gdf.head(200), use_container_width=True)
        download_csv_button(gdf, f"Download {gold_name} CSV", f"{gold_name}.csv", "dl_gold")

    with t2:
        q_name = st.selectbox("Select Quarantine Table", list(etl["quarantine"].keys()))
        qdf = etl["quarantine"][q_name]
        if qdf.empty:
            st.success("Zero quarantined records in this table.")
        else:
            st.warning(f"{len(qdf)} records quarantined with explicit `_dq_error_reason`:")
            st.dataframe(qdf, use_container_width=True)

    with t3:
        runs = get_etl_runs(20)
        if runs:
            st.dataframe(pd.DataFrame(runs), use_container_width=True)


def render_sttm_studio() -> None:
    render_page_banner(
        "STTM & Spec Studio",
        "Mapping & Specifications",
        "Source-to-Target Mapping (STTM) & Technical Spec Studio",
        "Author Informatica/Ab Initio transformation rules, SCD types, and export audit-ready Markdown/CSV specifications.",
    )
    subject_filter = st.selectbox("Filter by Subject Area", ["All", "Claims", "Member", "Provider"])
    sttm_df = get_sttm_df(subject_filter)
    st.dataframe(sttm_df, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        download_csv_button(sttm_df, "Export STTM Matrix (CSV)", "facets_sttm_matrix.csv", "dl_sttm_csv")
    with c2:
        spec_md = generate_technical_spec_markdown(sttm_df, subject_filter)
        st.download_button(
            label="Export Functional & Technical Spec (Markdown)",
            data=spec_md,
            file_name=f"ETL_Technical_Spec_{subject_filter}.md",
            mime="text/markdown",
            key="dl_sttm_md",
        )

    with st.expander("Add New Source-to-Target Mapping Row"):
        with st.form("add_sttm_form"):
            r1c1, r1c2, r1c3 = st.columns(3)
            subj = r1c1.selectbox("Subject Area", ["Claims", "Member", "Provider", "Eligibility"])
            src_sys = r1c2.text_input("Source System", value="Facets")
            src_tbl = r1c3.text_input("Source Table", value="CMC_CLCL_CLAIM")

            r2c1, r2c2, r2c3 = st.columns(3)
            src_col = r2c1.text_input("Source Column")
            src_type = r2c2.text_input("Source Type", value="VARCHAR(50)")
            tgt_layer = r2c3.selectbox("Target Layer", ["Silver", "Gold"])

            r3c1, r3c2, r3c3 = st.columns(3)
            tgt_tbl = r3c1.text_input("Target Table", value="GLD_FCT_CLAIMS_MART")
            tgt_col = r3c2.text_input("Target Column")
            tgt_type = r3c3.text_input("Target Type", value="VARCHAR(50)")

            tx_rule = st.text_area("Transformation Logic / Business Rule")
            r4c1, r4c2, r4c3 = st.columns(3)
            scd = r4c1.selectbox("SCD Type", ["Type 1", "Type 2", "N/A"])
            dq = r4c2.text_input("DQ Rule")
            pattern = r4c3.text_input("Informatica / Ab Initio Pattern", value="Informatica Expression / Ab Initio Reformat")

            if st.form_submit_button("Save STTM Mapping"):
                if src_col and tgt_col and tx_rule:
                    add_sttm_mapping(
                        {
                            "subject_area": subj,
                            "source_system": src_sys,
                            "source_table": src_tbl,
                            "source_column": src_col,
                            "source_type": src_type,
                            "transformation_rule": tx_rule,
                            "target_layer": tgt_layer,
                            "target_table": tgt_tbl,
                            "target_column": tgt_col,
                            "target_type": tgt_type,
                            "scd_type": scd,
                            "dq_rule": dq,
                            "etl_pattern": pattern,
                            "status": "Draft",
                        }
                    )
                    st.success("STTM mapping added!")
                    st.rerun()
                else:
                    st.error("Source Column, Target Column, and Transformation Logic are required.")


def render_sql_workbench() -> None:
    render_page_banner(
        "DuckDB SQL Workbench",
        "OLAP Query Engine",
        "Multi-Table DuckDB SQL Workbench (Facets + Gold Marts)",
        "Execute analytical SQL across live Trizetto Facets source tables and conformed Medallion Gold marts.",
    )
    ensure_facets_loaded()
    if st.session_state.etl_result is None:
        st.session_state.etl_result = run_medallion_etl(st.session_state.facets_tables)

    template_name = st.selectbox("Load Healthcare Payer SQL Template", list(SQL_TEMPLATES.keys()))
    sql_query = st.text_area("SQL Query", value=SQL_TEMPLATES[template_name], height=190)

    st.caption(
        "Registered tables: `CMC_CLCL_CLAIM`, `CMC_CDML_CL_LINE`, `CMC_MEME_MEMBER`, `CMC_PRPR_PROVIDER`, "
        "`CMC_GRGR_GROUP`, `GLD_FCT_CLAIMS_MART`, `GLD_AGG_PAYER_LOB_KPI`"
    )

    if st.button("Execute SQL Query", type="primary"):
        try:
            all_tables = {
                **st.session_state.facets_tables,
                **st.session_state.etl_result["gold"],
            }
            res_df = run_sql_query(sql_query, all_tables)
            st.success(f"Query returned {len(res_df):,} rows.")
            st.dataframe(res_df, use_container_width=True)
            download_csv_button(res_df, "Export SQL Result CSV", "sql_result.csv", "dl_sql")
        except Exception as exc:
            st.error(f"SQL Execution Error: {exc}")


def render_governance_hub() -> None:
    render_page_banner(
        "Governance & Facets Glossary",
        "Governance & Compliance",
        "Data Governance, Release Breakdown, RAID & Facets Glossary",
        "Manage initiative-to-feature release backlogs, RAID controls, ETL design quality gates, and Facets definitions.",
    )
    t1, t2, t3, t4 = st.tabs(
        ["Initiatives & Releases", "RAID Log (Risks & Issues)", "ETL Quality Checklist", "Facets & Payer Glossary"]
    )

    with t1:
        st.dataframe(get_initiatives_df(), use_container_width=True)
        with st.expander("Add Initiative / Feature / Release Breakdown"):
            with st.form("add_init_form"):
                c1, c2, c3 = st.columns(3)
                init_name = c1.text_input("Initiative Name")
                feat_name = c2.text_input("Feature Name")
                rel_ver = c3.text_input("Release Version", value="Release 2.1")
                bus_req = st.text_area("Business Requirement")
                data_req = st.text_area("Data & ETL Requirement")
                c4, c5, c6 = st.columns(3)
                subj = c4.selectbox("Subject Area", ["Claims", "Member", "Provider", "Regulatory"])
                prio = c5.selectbox("Priority", ["Critical", "High", "Medium"])
                sts = c6.selectbox("Status", ["Planned", "In Progress", "Completed"])
                if st.form_submit_button("Add Feature Requirement"):
                    if init_name and feat_name and bus_req and data_req:
                        add_initiative(
                            {
                                "initiative_name": init_name,
                                "feature_name": feat_name,
                                "release_version": rel_ver,
                                "subject_area": subj,
                                "business_requirement": bus_req,
                                "data_requirement": data_req,
                                "priority": prio,
                                "status": sts,
                                "owner": "Data Tech Lead",
                            }
                        )
                        st.success("Added to release backlog!")
                        st.rerun()

    with t2:
        st.dataframe(get_raid_df(), use_container_width=True)
        with st.expander("Log New Risk / Issue / Dependency"):
            with st.form("add_raid_form"):
                c1, c2, c3 = st.columns(3)
                r_init = c1.text_input("Initiative", value="Facets Claims Lakehouse Modernization")
                r_type = c2.selectbox("Type", ["Risk", "Issue", "Assumption", "Dependency"])
                r_sev = c3.selectbox("Severity", ["High", "Medium", "Low"])
                r_desc = st.text_area("Description")
                r_mit = st.text_area("Mitigation Plan")
                if st.form_submit_button("Log RAID Item"):
                    if r_desc and r_mit:
                        add_raid_item(
                            {
                                "initiative_name": r_init,
                                "item_type": r_type,
                                "severity": r_sev,
                                "description": r_desc,
                                "mitigation": r_mit,
                                "status": "Open",
                            }
                        )
                        st.success("RAID item logged!")
                        st.rerun()

    with t3:
        st.markdown("#### ETL Code & Design Quality Review Gates")
        st.dataframe(pd.DataFrame(ETL_DESIGN_CHECKLIST), use_container_width=True)

    with t4:
        st.markdown("#### Healthcare Payer & Trizetto Facets Data Dictionary")
        st.dataframe(pd.DataFrame(PAYER_GLOSSARY), use_container_width=True)


def render_ai_assistant() -> None:
    render_page_banner(
        "AI Data Assistant",
        "AI Analyst & Visuals",
        "AI Data Assistant & Visual Explorer",
        "Run natural-language inquiries, sql: commands, and distribution visuals over active Facets or uploaded datasets.",
    )
    theme_mode = st.session_state.get("theme_mode", "light")
    ensure_facets_loaded()
    user = st.session_state.current_user

    uploaded_file = st.file_uploader("Upload Custom CSV (optional)", type=["csv"], key="ai_csv_upload")
    if uploaded_file is not None:
        st.session_state.df = pd.read_csv(uploaded_file)
        st.session_state.file_name = uploaded_file.name
        st.success(f"Loaded {uploaded_file.name}")

    table_choice = st.selectbox(
        "Active Table for AI Chat",
        ["Current Uploaded / Facets Claim", "CMC_CDML_CL_LINE", "CMC_MEME_MEMBER", "CMC_PRPR_PROVIDER"],
    )
    if table_choice == "Current Uploaded / Facets Claim":
        df = st.session_state.df
    else:
        df = st.session_state.facets_tables[table_choice]

    t1, t2 = st.tabs(["AI Chat", "Quick Visuals"])
    with t1:
        for msg in st.session_state.messages:
            with st.chat_message(msg.role):
                st.markdown(msg.content)

        prompt = st.chat_input("Ask a question or run `sql: select ... from data`...")
        if prompt:
            st.session_state.messages.append(ChatMessage(role="user", content=prompt))
            with st.chat_message("user"):
                st.markdown(prompt)

            provider = st.session_state.ai_provider
            if provider == "OpenAI" and st.session_state.openai_api_key.strip():
                response = answer_with_openai(st.session_state.openai_api_key, prompt, df)
            elif provider == "Ollama (Free Local)":
                response = answer_with_ollama(prompt, df, model=st.session_state.ollama_model)
            else:
                response = None

            if not response or response.startswith("OpenAI request failed:") or response.startswith("Ollama request failed:") or "Could not connect to Ollama" in response:
                _, response = answer_chat_query(prompt, df)

            st.session_state.messages.append(ChatMessage(role="assistant", content=response))
            with st.chat_message("assistant"):
                st.markdown(response)
            if user and user.get("id", 0) > 0:
                add_analysis(user["id"], st.session_state.file_name or table_choice, prompt, response)

    with t2:
        st.markdown(dataset_overview(df))
        num_cols = df.select_dtypes(include="number").columns.tolist()
        if num_cols:
            col_x = st.selectbox("Distribution Column", num_cols)
            fig_hist = px.histogram(df, x=col_x)
            st.plotly_chart(apply_certiva_plotly(fig_hist, theme_mode), use_container_width=True)


def app_dashboard() -> None:
    user = st.session_state.current_user
    if not user:
        user = init_workspace_session()

    safe_name = html.escape(str(user["name"]))
    safe_company = html.escape(str(user.get("company") or "Healthcare Payer Studio"))
    initials = "".join(part[0].upper() for part in str(user["name"]).split()[:2]) or "HL"
    with st.sidebar:
        st.markdown(
            f"""
            <div class="cv-sidebar-brand">
                {CERTIVA_LOGO_SVG}
                <div>
                    <div style="font-family:var(--cv-font-heading);font-size:17px;font-weight:800;line-height:1.1;color:var(--cv-text-primary);">HealthLake</div>
                    <div style="font-size:10.5px;font-weight:700;letter-spacing:0.06em;text-transform:uppercase;color:var(--cv-primary);">Payer ETL Studio</div>
                </div>
            </div>
            <div class="cv-user-card">
                <div class="cv-user-avatar">{html.escape(initials)}</div>
                <div>
                    <div class="cv-user-name">{safe_name}</div>
                    <div class="cv-user-role">{safe_company}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        nav = st.radio(
            "Studio Navigation",
            [
                "Executive Dashboard",
                "Data Profiler & Scenarios",
                "Medallion ETL & Lineage",
                "STTM & Spec Studio",
                "DuckDB SQL Workbench",
                "Governance & Facets Glossary",
                "AI Data Assistant",
            ],
        )
        st.divider()
        st.markdown("### Appearance")
        is_dark = st.session_state.get("theme_mode", "light") == "dark"
        dark_enabled = st.toggle("Certivva Dark Mode", value=is_dark, key="sidebar_theme_toggle")
        next_mode = "dark" if dark_enabled else "light"
        if next_mode != st.session_state.theme_mode:
            st.session_state.theme_mode = next_mode
            st.rerun()

        st.divider()
        st.markdown("### AI Engine")
        st.session_state.ai_provider = st.selectbox(
            "AI Provider",
            ["Local (Free)", "Ollama (Free Local)", "OpenAI"],
            index=["Local (Free)", "Ollama (Free Local)", "OpenAI"].index(st.session_state.ai_provider),
        )
        if st.session_state.ai_provider == "OpenAI":
            st.session_state.openai_api_key = st.text_input("OpenAI API Key", value=st.session_state.openai_api_key, type="password")
        elif st.session_state.ai_provider == "Ollama (Free Local)":
            st.session_state.ollama_model = st.text_input("Ollama Model", value=st.session_state.ollama_model)
            ok, msg = ollama_status()
            if ok:
                st.success(msg)
            else:
                st.warning("Ollama offline — auto-fallback to Local (Free).")

        if st.button("Back to Overview", use_container_width=True):
            st.session_state.page = "Marketing"
            st.rerun()

    if nav == "Executive Dashboard":
        render_executive_dashboard()
    elif nav == "Data Profiler & Scenarios":
        render_profiler_and_scenarios()
    elif nav == "Medallion ETL & Lineage":
        render_medallion_etl()
    elif nav == "STTM & Spec Studio":
        render_sttm_studio()
    elif nav == "DuckDB SQL Workbench":
        render_sql_workbench()
    elif nav == "Governance & Facets Glossary":
        render_governance_hub()
    else:
        render_ai_assistant()


def main() -> None:
    init_state()
    render_global_styles()
    page = st.session_state.page
    if page == "Marketing":
        marketing_homepage()
    elif page == "Product":
        product_overview_page()
    else:
        app_dashboard()


if __name__ == "__main__":
    main()
