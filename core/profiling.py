import re
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


def _detect_pattern(series: pd.Series, col_name: str) -> str:
    sample = series.dropna().astype(str).head(50)
    if sample.empty:
        return "Empty"
    upper_name = col_name.upper()
    if "NPI" in upper_name:
        valid = sample.str.match(r"^\d{10}$").mean()
        return f"10-digit NPI ({valid:.0%} match)"
    if "ICD" in upper_name:
        valid = sample.str.match(r"^[A-TV-Z]\d{2}(\.\d{1,4})?$").mean()
        return f"ICD-10 Code ({valid:.0%} match)"
    if "DT" in upper_name or "DATE" in upper_name:
        valid = sample.str.match(r"^\d{4}-\d{2}-\d{2}").mean()
        return f"ISO Date ({valid:.0%} match)"
    if sample.str.match(r"^[A-Z0-9_-]+$").mean() > 0.85:
        return "Alphanumeric Code/ID"
    return "Free Text / Mixed"


def profile_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Return comprehensive column-level data profiling metrics."""
    rows: List[Dict[str, Any]] = []
    total_rows = len(df)

    for col in df.columns:
        s = df[col]
        null_cnt = int(s.isna().sum())
        non_null = s.dropna()
        distinct_cnt = int(non_null.nunique())
        null_pct = round((null_cnt / total_rows) * 100, 2) if total_rows else 0.0
        card_pct = round((distinct_cnt / total_rows) * 100, 2) if total_rows else 0.0

        rec: Dict[str, Any] = {
            "Column": col,
            "Dtype": str(s.dtype),
            "Rows": total_rows,
            "Nulls": null_cnt,
            "Null %": null_pct,
            "Distinct": distinct_cnt,
            "Cardinality %": card_pct,
            "Sample": str(non_null.iloc[0]) if not non_null.empty else "NULL",
        }

        if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            rec["Min"] = round(float(non_null.min()), 2) if not non_null.empty else None
            rec["Max"] = round(float(non_null.max()), 2) if not non_null.empty else None
            rec["Mean"] = round(float(non_null.mean()), 2) if not non_null.empty else None
            rec["Median"] = round(float(non_null.median()), 2) if not non_null.empty else None
            rec["Negatives"] = int((non_null < 0).sum())
            rec["Zeros"] = int((non_null == 0).sum())
            rec["Pattern"] = "Numeric"
        else:
            str_s = non_null.astype(str)
            rec["Min"] = str_s.min() if not str_s.empty else None
            rec["Max"] = str_s.max() if not str_s.empty else None
            rec["Mean"] = None
            rec["Median"] = None
            rec["Negatives"] = 0
            rec["Zeros"] = 0
            rec["Pattern"] = _detect_pattern(s, col)

        rows.append(rec)

    return pd.DataFrame(rows)


def evaluate_payer_dq_rules(
    tables: Dict[str, pd.DataFrame],
) -> Tuple[pd.DataFrame, float]:
    """Run healthcare payer Data Quality & Referential Integrity rules across Facets tables."""
    rules: List[Dict[str, Any]] = []

    df_clcl = tables.get("CMC_CLCL_CLAIM")
    df_cdml = tables.get("CMC_CDML_CL_LINE")
    df_meme = tables.get("CMC_MEME_MEMBER")
    df_prpr = tables.get("CMC_PRPR_PROVIDER")

    if df_clcl is not None and not df_clcl.empty:
        total = len(df_clcl)
        # 1. Primary Key Uniqueness
        dup_claims = int(df_clcl["CLCL_ID"].duplicated().sum()) if "CLCL_ID" in df_clcl.columns else 0
        rules.append(_dq_row("DQ-001", "CMC_CLCL_CLAIM", "Uniqueness", "CLCL_ID must be unique", total, dup_claims))

        # 2. Primary Diagnosis Completeness
        if "PRIMARY_ICD10" in df_clcl.columns:
            missing_dx = int(df_clcl["PRIMARY_ICD10"].isna().sum())
            rules.append(_dq_row("DQ-002", "CMC_CLCL_CLAIM", "Completeness", "PRIMARY_ICD10 should not be NULL", total, missing_dx))

        # 3. Date Consistency (Paid Date >= Service Date)
        if {"CLCL_SVC_FROM_DT", "CLCL_PAID_DT"}.issubset(df_clcl.columns):
            paid_mask = df_clcl["CLCL_PAID_DT"].notna() & (
                pd.to_datetime(df_clcl["CLCL_PAID_DT"], errors="coerce")
                < pd.to_datetime(df_clcl["CLCL_SVC_FROM_DT"], errors="coerce")
            )
            rules.append(_dq_row("DQ-003", "CMC_CLCL_CLAIM", "Consistency", "CLCL_PAID_DT >= CLCL_SVC_FROM_DT", int(df_clcl["CLCL_PAID_DT"].notna().sum()), int(paid_mask.sum())))

        # 4. Referential Integrity: Claim -> Member
        if df_meme is not None and "MEME_CK" in df_clcl.columns and "MEME_CK" in df_meme.columns:
            orphan_mem = int((~df_clcl["MEME_CK"].isin(set(df_meme["MEME_CK"]))).sum())
            rules.append(_dq_row("DQ-004", "CMC_CLCL_CLAIM", "Referential Integrity", "MEME_CK exists in CMC_MEME_MEMBER", total, orphan_mem))

        # 5. Referential Integrity: Claim -> Provider
        if df_prpr is not None and "PRPR_ID" in df_clcl.columns and "PRPR_ID" in df_prpr.columns:
            orphan_prov = int((~df_clcl["PRPR_ID"].isin(set(df_prpr["PRPR_ID"]))).sum())
            rules.append(_dq_row("DQ-005", "CMC_CLCL_CLAIM", "Referential Integrity", "PRPR_ID exists in CMC_PRPR_PROVIDER", total, orphan_prov))

    if df_cdml is not None and not df_cdml.empty:
        total_lines = len(df_cdml)
        # 6. Duplicate Claim Lines
        if {"CLCL_ID", "CDML_SEQ_NO"}.issubset(df_cdml.columns):
            dup_lines = int(df_cdml.duplicated(subset=["CLCL_ID", "CDML_SEQ_NO"]).sum())
            rules.append(_dq_row("DQ-006", "CMC_CDML_CL_LINE", "Uniqueness", "(CLCL_ID, CDML_SEQ_NO) composite key unique", total_lines, dup_lines))

        # 7. Overpayment Check (Paid <= Billed for non-reversal positive claims)
        if {"CDML_PAID_AMT", "CDML_CHG_AMT"}.issubset(df_cdml.columns):
            overpaid = int(((df_cdml["CDML_CHG_AMT"] > 0) & (df_cdml["CDML_PAID_AMT"] > df_cdml["CDML_CHG_AMT"])).sum())
            rules.append(_dq_row("DQ-007", "CMC_CDML_CL_LINE", "Validity", "CDML_PAID_AMT <= CDML_CHG_AMT on positive claims", total_lines, overpaid))

    if df_prpr is not None and not df_prpr.empty and "PRPR_NPI" in df_prpr.columns:
        total_prov = len(df_prpr)
        bad_npi = int((~df_prpr["PRPR_NPI"].astype(str).str.match(r"^\d{10}$")).sum())
        rules.append(_dq_row("DQ-008", "CMC_PRPR_PROVIDER", "Validity", "PRPR_NPI must be 10-digit numeric", total_prov, bad_npi))

    df_dq = pd.DataFrame(rules)
    overall_score = round(float(df_dq["Pass Rate %"].mean()), 2) if not df_dq.empty else 100.0
    return df_dq, overall_score


def _dq_row(rule_id: str, table: str, dimension: str, rule_desc: str, checked: int, failed: int) -> Dict[str, Any]:
    passed = max(0, checked - failed)
    pass_rate = round((passed / checked) * 100, 2) if checked else 100.0
    status = "PASS" if failed == 0 else ("WARN" if pass_rate >= 95.0 else "FAIL")
    return {
        "Rule ID": rule_id,
        "Table": table,
        "Dimension": dimension,
        "Rule Description": rule_desc,
        "Records Checked": checked,
        "Failed": failed,
        "Pass Rate %": pass_rate,
        "Status": status,
    }


def analyze_data_scenarios(
    df: pd.DataFrame,
    tables: Optional[Dict[str, pd.DataFrame]] = None,
) -> pd.DataFrame:
    """
    Analyze edge-case & business data scenarios in target/source layers before writing
    functional ETL requirements (e.g., reversals, voids, denials, COB, duplicates, orphans).
    """
    scenarios: List[Dict[str, Any]] = []
    total = len(df)
    if total == 0:
        return pd.DataFrame(scenarios)

    # Generic numeric negative/zero scenarios
    for col in df.select_dtypes(include="number").columns:
        neg_cnt = int((df[col] < 0).sum())
        if neg_cnt > 0:
            scenarios.append(
                {
                    "Scenario": f"Negative Values in {col}",
                    "Category": "Financial / Reversal",
                    "Affected Rows": neg_cnt,
                    "% of Dataset": round((neg_cnt / total) * 100, 2),
                    "ETL / Functional Requirement Impact": "Do NOT filter out; route as Reversal/Adjustment records and preserve sign in Gold Fact aggregations.",
                }
            )

    # Generic duplicate row check
    dup_cnt = int(df.duplicated().sum())
    if dup_cnt > 0:
        scenarios.append(
            {
                "Scenario": "Exact Duplicate Records",
                "Category": "Deduplication",
                "Affected Rows": dup_cnt,
                "% of Dataset": round((dup_cnt / total) * 100, 2),
                "ETL / Functional Requirement Impact": "Apply deterministic ROW_NUMBER() OVER (PARTITION BY business_key ORDER BY _ingest_ts DESC) in Silver layer.",
            }
        )

    # Healthcare Payer Facets-specific scenarios
    if "CLCL_CUR_STS" in df.columns:
        for sts, label, impact in [
            ("11", "Denied Claims (Status = 11)", "Exclude from Paid Spend KPIs; map CARC_CD to Denial Analytics Mart."),
            ("91", "Voided / Reversed Claims (Status = 91)", "Net against original claim ID in Gold Fact table; flag IS_REVERSAL = 'Y'."),
            ("01", "Pended / Open Claims (Status = 01)", "Separate from Adjudicated Paid Claims; track in Aging/Inventory SLA view."),
        ]:
            cnt = int((df["CLCL_CUR_STS"].astype(str) == sts).sum())
            if cnt > 0:
                scenarios.append(
                    {
                        "Scenario": label,
                        "Category": "Claim Lifecycle",
                        "Affected Rows": cnt,
                        "% of Dataset": round((cnt / total) * 100, 2),
                        "ETL / Functional Requirement Impact": impact,
                    }
                )

    if "COB_IND" in df.columns:
        cob_cnt = int((df["COB_IND"].astype(str) == "Y").sum())
        if cob_cnt > 0:
            scenarios.append(
                {
                    "Scenario": "Coordination of Benefits (COB = Y)",
                    "Category": "Payer Liability",
                    "Affected Rows": cob_cnt,
                    "% of Dataset": round((cob_cnt / total) * 100, 2),
                    "ETL / Functional Requirement Impact": "Include secondary payer liability logic so Net Paid reflects post-COB responsibility.",
                }
            )

    if "PRIMARY_ICD10" in df.columns:
        null_dx = int(df["PRIMARY_ICD10"].isna().sum())
        if null_dx > 0:
            scenarios.append(
                {
                    "Scenario": "Missing Primary Diagnosis (PRIMARY_ICD10 IS NULL)",
                    "Category": "Clinical Completeness",
                    "Affected Rows": null_dx,
                    "% of Dataset": round((null_dx / total) * 100, 2),
                    "ETL / Functional Requirement Impact": "Quarantine or default to 'UNKNOWN' in Silver; alert Clinical Coding governance team.",
                }
            )

    if tables and "CMC_CLCL_CLAIM" in tables and "CMC_MEME_MEMBER" in tables:
        clcl = tables["CMC_CLCL_CLAIM"]
        meme = tables["CMC_MEME_MEMBER"]
        if "MEME_CK" in clcl.columns and "MEME_CK" in meme.columns:
            orphans = int((~clcl["MEME_CK"].isin(set(meme["MEME_CK"]))).sum())
            if orphans > 0:
                scenarios.append(
                    {
                        "Scenario": "Orphan Member Foreign Key (Late-Arriving Dimension)",
                        "Category": "Referential Integrity",
                        "Affected Rows": orphans,
                        "% of Dataset": round((orphans / len(clcl)) * 100, 2),
                        "ETL / Functional Requirement Impact": "Implement late-arriving dimension stub (-1 'Unknown Member') in Silver/Gold instead of dropping financial claim.",
                    }
                )

    return pd.DataFrame(scenarios)
