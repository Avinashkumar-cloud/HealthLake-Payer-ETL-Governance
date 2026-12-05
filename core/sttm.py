from typing import Any, Dict, List

import pandas as pd

from core.db import get_connection


DEFAULT_STTM_MAPPINGS: List[Dict[str, str]] = [
    {
        "subject_area": "Claims",
        "source_system": "Facets",
        "source_table": "CMC_CLCL_CLAIM",
        "source_column": "CLCL_ID",
        "source_type": "VARCHAR(12)",
        "transformation_rule": "TRIM(UPPER(CLCL_ID)); Primary Business Key",
        "target_layer": "Gold",
        "target_table": "GLD_FCT_CLAIMS_MART",
        "target_column": "CLCL_ID",
        "target_type": "VARCHAR(12)",
        "nullable": "N",
        "scd_type": "Type 1",
        "dq_rule": "NOT NULL & UNIQUE with CDML_SEQ_NO",
        "etl_pattern": "Informatica Expression / Ab Initio Reformat",
        "status": "Approved",
    },
    {
        "subject_area": "Claims",
        "source_system": "Facets",
        "source_table": "CMC_CLCL_CLAIM",
        "source_column": "CLCL_CUR_STS",
        "source_type": "CHAR(2)",
        "transformation_rule": "Map 02->Paid, 11->Denied, 91->Reversed/Voided, 01->Pended; derive IS_REVERSAL='Y' when '91'",
        "target_layer": "Gold",
        "target_table": "GLD_FCT_CLAIMS_MART",
        "target_column": "CLAIM_STATUS_DESC",
        "target_type": "VARCHAR(30)",
        "nullable": "N",
        "scd_type": "Type 1",
        "dq_rule": "Domain check IN ('01','02','11','91')",
        "etl_pattern": "Informatica Decode / Ab Initio Lookup",
        "status": "Approved",
    },
    {
        "subject_area": "Claims",
        "source_system": "Facets",
        "source_table": "CMC_CLCL_CLAIM",
        "source_column": "PRIMARY_ICD10",
        "source_type": "VARCHAR(10)",
        "transformation_rule": "COALESCE(UPPER(TRIM(PRIMARY_ICD10)), 'UNKNOWN')",
        "target_layer": "Gold",
        "target_table": "GLD_FCT_CLAIMS_MART",
        "target_column": "PRIMARY_ICD10",
        "target_type": "VARCHAR(10)",
        "nullable": "N",
        "scd_type": "Type 1",
        "dq_rule": "Regex ^[A-TV-Z]\\d{2}(\\.\\d{1,4})?$ or UNKNOWN",
        "etl_pattern": "Informatica Expression / Ab Initio Reformat",
        "status": "Approved",
    },
    {
        "subject_area": "Claims",
        "source_system": "Facets",
        "source_table": "CMC_CDML_CL_LINE",
        "source_column": "CDML_PAID_AMT",
        "source_type": "DECIMAL(12,2)",
        "transformation_rule": "Preserve negative sign for Status='91' reversals; quarantine if positive claim & PAID > BILLED",
        "target_layer": "Gold",
        "target_table": "GLD_FCT_CLAIMS_MART",
        "target_column": "PAID_AMT",
        "target_type": "DECIMAL(12,2)",
        "nullable": "N",
        "scd_type": "Type 1",
        "dq_rule": "PAID_AMT <= BILLED_AMT when BILLED_AMT > 0",
        "etl_pattern": "Informatica Router + Filter / Ab Initio Filter by Expression",
        "status": "Approved",
    },
    {
        "subject_area": "Member",
        "source_system": "Facets",
        "source_table": "CMC_MEME_MEMBER",
        "source_column": "MEME_CK",
        "source_type": "INTEGER",
        "transformation_rule": "LEFT JOIN on MEME_CK; COALESCE missing key to '-1' (Late-Arriving Dimension Stub)",
        "target_layer": "Gold",
        "target_table": "GLD_FCT_CLAIMS_MART",
        "target_column": "MEMBER_KEY",
        "target_type": "VARCHAR(20)",
        "nullable": "N",
        "scd_type": "Type 2",
        "dq_rule": "Referential Integrity check against CMC_MEME_MEMBER",
        "etl_pattern": "Informatica Lookup (Dynamic) / Ab Initio Join",
        "status": "Approved",
    },
    {
        "subject_area": "Provider",
        "source_system": "Facets",
        "source_table": "CMC_PRPR_PROVIDER",
        "source_column": "PRPR_NPI",
        "source_type": "VARCHAR(10)",
        "transformation_rule": "Validate 10-digit numeric NPI; set IS_VALID_NPI boolean flag in Silver",
        "target_layer": "Silver",
        "target_table": "SLV_PROVIDER",
        "target_column": "IS_VALID_NPI",
        "target_type": "BOOLEAN",
        "nullable": "N",
        "scd_type": "Type 1",
        "dq_rule": "Regex ^\\d{10}$",
        "etl_pattern": "Informatica Data Quality / Ab Initio Validate",
        "status": "Approved",
    },
]


def seed_default_sttm() -> None:
    with get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM sttm_mappings").fetchone()[0]
        if count == 0:
            for m in DEFAULT_STTM_MAPPINGS:
                conn.execute(
                    """
                    INSERT INTO sttm_mappings (
                        subject_area, source_system, source_table, source_column, source_type,
                        transformation_rule, target_layer, target_table, target_column, target_type,
                        nullable, scd_type, dq_rule, etl_pattern, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        m["subject_area"], m["source_system"], m["source_table"], m["source_column"], m["source_type"],
                        m["transformation_rule"], m["target_layer"], m["target_table"], m["target_column"], m["target_type"],
                        m["nullable"], m["scd_type"], m["dq_rule"], m["etl_pattern"], m["status"],
                    ),
                )
            conn.commit()


def get_sttm_df(subject_area: str = "All") -> pd.DataFrame:
    seed_default_sttm()
    with get_connection() as conn:
        if subject_area == "All":
            rows = conn.execute("SELECT * FROM sttm_mappings ORDER BY subject_area, id").fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM sttm_mappings WHERE subject_area = ? ORDER BY id",
                (subject_area,),
            ).fetchall()
        return pd.DataFrame([dict(r) for r in rows])


def add_sttm_mapping(mapping: Dict[str, Any]) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO sttm_mappings (
                subject_area, source_system, source_table, source_column, source_type,
                transformation_rule, target_layer, target_table, target_column, target_type,
                nullable, scd_type, dq_rule, etl_pattern, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                mapping["subject_area"], mapping["source_system"], mapping["source_table"],
                mapping["source_column"], mapping["source_type"], mapping["transformation_rule"],
                mapping["target_layer"], mapping["target_table"], mapping["target_column"],
                mapping["target_type"], mapping.get("nullable", "Y"), mapping.get("scd_type", "Type 1"),
                mapping.get("dq_rule", ""), mapping.get("etl_pattern", "Informatica / Ab Initio"),
                mapping.get("status", "Draft"),
            ),
        )
        conn.commit()


def generate_technical_spec_markdown(sttm_df: pd.DataFrame, subject_area: str = "All") -> str:
    """Generate a ready-to-share ETL Functional & Technical Specification document."""
    lines = [
        f"# ETL Functional & Technical Specification — {subject_area} Subject Area",
        "",
        "## 1. Overview & Architecture",
        "- **Source System**: Trizetto Facets (OLTP Payer Core)",
        "- **Architecture**: Medallion Lakehouse (`Bronze` Raw -> `Silver` Cleansed/DQ -> `Gold` Analytical Marts)",
        "- **ETL Tooling Patterns**: Informatica PowerCenter / Ab Initio Co>Operating System / DuckDB SQL",
        "",
        "## 2. Source-to-Target Mapping (STTM) Matrix",
        "",
    ]
    if sttm_df.empty:
        lines.append("_No mappings defined._")
    else:
        cols = [
            "subject_area", "source_table", "source_column", "source_type",
            "transformation_rule", "target_layer", "target_table", "target_column",
            "target_type", "scd_type", "dq_rule", "status",
        ]
        subset = sttm_df[[c for c in cols if c in sttm_df.columns]]
        lines.append(subset.to_markdown(index=False))

    lines.extend(
        [
            "",
            "## 3. Data Quality & Exception Handling",
            "- Duplicate `(CLCL_ID, CDML_SEQ_NO)` claim lines are quarantined to `ERR_CLAIM_LINES`.",
            "- Positive claims where `CDML_PAID_AMT > CDML_CHG_AMT` are quarantined for financial audit.",
            "- Reversal claims (`CLCL_CUR_STS = '91'`) retain negative signs for accurate net financial reporting.",
            "- Late-arriving/orphan `MEME_CK` keys resolve to `-1` (`Unknown Member`) in Gold.",
        ]
    )
    return "\n".join(lines)
