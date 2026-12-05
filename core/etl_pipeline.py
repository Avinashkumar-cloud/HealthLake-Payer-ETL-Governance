from datetime import datetime
from typing import Any, Dict, Tuple
import uuid

import pandas as pd

from core.db import log_etl_run
from core.profiling import evaluate_payer_dq_rules
from core.sql_engine import run_sql_query


def run_medallion_etl(tables: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
    """
    Execute an end-to-end Bronze -> Silver -> Gold ETL pipeline over Facets healthcare payer tables:
      - Bronze: Raw landing with ingestion audit columns (_batch_id, _ingest_ts, _source_system)
      - Silver: Deduplicated, type-standardized, null-handled, DQ-validated + Quarantine table
      - Gold: Conformed FCT_CLAIMS_MART and AGG_PAYER_LOB_KPI analytical marts via DuckDB SQL
    """
    batch_id = f"BATCH-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
    ingest_ts = datetime.utcnow().isoformat(timespec="seconds")

    required = {"CMC_CLCL_CLAIM", "CMC_CDML_CL_LINE", "CMC_MEME_MEMBER", "CMC_PRPR_PROVIDER", "CMC_GRGR_GROUP"}
    if not required.issubset(tables.keys()):
        missing = sorted(required - set(tables.keys()))
        raise ValueError(f"Missing required Facets tables for ETL: {', '.join(missing)}")

    # ---------------- BRONZE LAYER ----------------
    bronze: Dict[str, pd.DataFrame] = {}
    for name, df in tables.items():
        b_df = df.copy()
        b_df["_batch_id"] = batch_id
        b_df["_ingest_ts"] = ingest_ts
        b_df["_source_system"] = "FACETS_PROD"
        bronze[f"BRZ_{name}"] = b_df

    bronze_total_rows = sum(len(df) for df in bronze.values())

    # ---------------- SILVER LAYER ----------------
    # 1. Deduplicate claim lines on (CLCL_ID, CDML_SEQ_NO)
    raw_lines = bronze["BRZ_CMC_CDML_CL_LINE"].copy()
    dup_mask = raw_lines.duplicated(subset=["CLCL_ID", "CDML_SEQ_NO"], keep="first")

    # 2. Identify DQ failures on claim lines (overpayment on positive claims)
    overpay_mask = (raw_lines["CDML_CHG_AMT"] > 0) & (raw_lines["CDML_PAID_AMT"] > raw_lines["CDML_CHG_AMT"])

    quarantine_lines = raw_lines[dup_mask | overpay_mask].copy()
    quarantine_lines["_dq_error_reason"] = ""
    quarantine_lines.loc[dup_mask[quarantine_lines.index], "_dq_error_reason"] += "DUPLICATE_CLAIM_LINE; "
    quarantine_lines.loc[overpay_mask[quarantine_lines.index], "_dq_error_reason"] += "PAID_EXCEEDS_BILLED; "

    silver_lines = raw_lines[~(dup_mask | overpay_mask)].copy()

    # 3. Cleanse & standardize Claims Header
    raw_claims = bronze["BRZ_CMC_CLCL_CLAIM"].copy().drop_duplicates(subset=["CLCL_ID"], keep="first")
    date_err_mask = raw_claims["CLCL_PAID_DT"].notna() & (
        pd.to_datetime(raw_claims["CLCL_PAID_DT"], errors="coerce")
        < pd.to_datetime(raw_claims["CLCL_SVC_FROM_DT"], errors="coerce")
    )
    quarantine_claims = raw_claims[date_err_mask].copy()
    quarantine_claims["_dq_error_reason"] = "PAID_DATE_BEFORE_SVC_DATE"

    silver_claims = raw_claims[~date_err_mask].copy()
    silver_claims["PRIMARY_ICD10"] = silver_claims["PRIMARY_ICD10"].fillna("UNKNOWN")
    silver_claims["IS_REVERSAL"] = silver_claims["CLCL_CUR_STS"].astype(str).eq("91").map({True: "Y", False: "N"})
    silver_claims["CLAIM_STATUS_DESC"] = silver_claims["CLCL_CUR_STS"].astype(str).map(
        {"02": "Paid", "11": "Denied", "91": "Reversed/Voided", "01": "Pended"}
    ).fillna("Other")

    # 4. Cleanse Providers (flag invalid NPI)
    silver_prov = bronze["BRZ_CMC_PRPR_PROVIDER"].copy()
    silver_prov["IS_VALID_NPI"] = silver_prov["PRPR_NPI"].astype(str).str.match(r"^\d{10}$")

    silver_mem = bronze["BRZ_CMC_MEME_MEMBER"].copy()
    silver_grp = bronze["BRZ_CMC_GRGR_GROUP"].copy()

    silver_total_rows = (
        len(silver_claims) + len(silver_lines) + len(silver_mem) + len(silver_prov) + len(silver_grp)
    )
    quarantine_total_rows = len(quarantine_lines) + len(quarantine_claims)

    # ---------------- GOLD LAYER (SQL Engine) ----------------
    silver_reg = {
        "slv_claims": silver_claims,
        "slv_lines": silver_lines,
        "slv_member": silver_mem,
        "slv_provider": silver_prov,
        "slv_group": silver_grp,
    }

    gold_fct_claims = run_sql_query(
        """
        SELECT
            c.CLCL_ID,
            l.CDML_SEQ_NO,
            COALESCE(CAST(m.MEME_CK AS TEXT), '-1') AS MEMBER_KEY,
            COALESCE(m.LOB, 'Unknown') AS LOB,
            COALESCE(g.GRGR_NAME, 'Unmapped Group') AS GROUP_NAME,
            COALESCE(p.PRPR_ID, 'UNKNOWN') AS PROVIDER_KEY,
            COALESCE(p.SPECIALTY, 'Unknown') AS PROVIDER_SPECIALTY,
            COALESCE(p.NETWORK_STATUS, 'OON') AS NETWORK_STATUS,
            c.CLCL_CL_TYPE AS CLAIM_TYPE,
            c.CLCL_CUR_STS AS CLAIM_STATUS_CD,
            c.CLAIM_STATUS_DESC,
            c.IS_REVERSAL,
            c.COB_IND,
            c.PRIMARY_ICD10,
            l.CPT_HCPCS_CD,
            l.SVC_FROM_DT,
            c.CLCL_PAID_DT AS PAID_DT,
            l.CDML_CHG_AMT AS BILLED_AMT,
            l.CDML_ALLOW AS ALLOWED_AMT,
            l.CDML_DED_AMT AS DEDUCTIBLE_AMT,
            l.CDML_COPAY_AMT AS COPAY_AMT,
            l.CDML_PAID_AMT AS PAID_AMT,
            l.CARC_CD,
            l.UNITS
        FROM slv_lines l
        INNER JOIN slv_claims c ON l.CLCL_ID = c.CLCL_ID
        LEFT JOIN slv_member m ON c.MEME_CK = m.MEME_CK
        LEFT JOIN slv_group g ON m.GRGR_ID = g.GRGR_ID
        LEFT JOIN slv_provider p ON c.PRPR_ID = p.PRPR_ID
        """,
        silver_reg,
    )

    gold_agg_lob = run_sql_query(
        """
        SELECT
            LOB,
            NETWORK_STATUS,
            COUNT(DISTINCT CLCL_ID) AS TOTAL_CLAIMS,
            COUNT(*) AS TOTAL_LINES,
            ROUND(SUM(BILLED_AMT), 2) AS TOTAL_BILLED,
            ROUND(SUM(ALLOWED_AMT), 2) AS TOTAL_ALLOWED,
            ROUND(SUM(PAID_AMT), 2) AS TOTAL_PAID,
            ROUND(SUM(CASE WHEN CLAIM_STATUS_CD = '11' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS DENIAL_RATE_PCT,
            ROUND(AVG(PAID_AMT), 2) AS AVG_LINE_PAID
        FROM gold_fct_claims
        GROUP BY LOB, NETWORK_STATUS
        ORDER BY TOTAL_PAID DESC
        """,
        {"gold_fct_claims": gold_fct_claims},
    )

    _, dq_score = evaluate_payer_dq_rules(tables)
    gold_total_rows = len(gold_fct_claims) + len(gold_agg_lob)

    log_etl_run(
        batch_id=batch_id,
        pipeline_name="FACETS_CLAIMS_MEDALLION_ETL",
        bronze_rows=bronze_total_rows,
        silver_rows=silver_total_rows,
        quarantine_rows=quarantine_total_rows,
        gold_rows=gold_total_rows,
        dq_score=dq_score,
        status="SUCCESS",
        notes="Automated Bronze -> Silver (DQ + Dedup) -> Gold (FCT_CLAIMS_MART & AGG_PAYER_LOB_KPI)",
    )

    return {
        "batch_id": batch_id,
        "dq_score": dq_score,
        "bronze": bronze,
        "silver": {
            "SLV_CLAIMS": silver_claims,
            "SLV_CLAIM_LINES": silver_lines,
            "SLV_MEMBER": silver_mem,
            "SLV_PROVIDER": silver_prov,
            "SLV_GROUP": silver_grp,
        },
        "quarantine": {
            "ERR_CLAIM_LINES": quarantine_lines,
            "ERR_CLAIMS": quarantine_claims,
        },
        "gold": {
            "GLD_FCT_CLAIMS_MART": gold_fct_claims,
            "GLD_AGG_PAYER_LOB_KPI": gold_agg_lob,
        },
        "metrics": {
            "bronze_rows": bronze_total_rows,
            "silver_rows": silver_total_rows,
            "quarantine_rows": quarantine_total_rows,
            "gold_rows": gold_total_rows,
        },
    }
