from typing import Any, Dict, List

import pandas as pd

from core.db import get_connection


DEFAULT_INITIATIVES: List[Dict[str, str]] = [
    {
        "initiative_name": "Facets Claims Lakehouse Modernization",
        "feature_name": "F1: Bronze/Silver Claims & Line Ingestion",
        "release_version": "Release 1.0 (MVP)",
        "subject_area": "Claims",
        "business_requirement": "Ingest daily Facets CMC_CLCL_CLAIM & CMC_CDML_CL_LINE extracts with zero data loss and auditability.",
        "data_requirement": "Partition by SVC_FROM_DT; enforce composite key (CLCL_ID, CDML_SEQ_NO) deduplication and quarantine ERR_CLAIM_LINES.",
        "priority": "Critical",
        "status": "Completed",
        "owner": "Data Tech Lead",
    },
    {
        "initiative_name": "Facets Claims Lakehouse Modernization",
        "feature_name": "F2: Gold Financial & Denial Analytics Mart",
        "release_version": "Release 1.1",
        "subject_area": "Claims",
        "business_requirement": "Enable Finance & Utilization Mgmt to track Net Paid, MLR, PMPM, and CARC Denial Trends by LOB.",
        "data_requirement": "Build GLD_FCT_CLAIMS_MART & GLD_AGG_PAYER_LOB_KPI; preserve Status='91' negative reversals and map COB_IND.",
        "priority": "High",
        "status": "In Progress",
        "owner": "Data Tech Lead",
    },
    {
        "initiative_name": "CMS Medicare Advantage Encounter Compliance",
        "feature_name": "F3: Provider NPI & ICD-10 Validation Gate",
        "release_version": "Release 2.0",
        "subject_area": "Provider & Clinical",
        "business_requirement": "Prevent CMS encounter rejections caused by invalid 10-digit NPIs or missing primary ICD-10 codes.",
        "data_requirement": "Add Silver regex DQ gate on PRPR_NPI (^\\d{10}$) and flag null PRIMARY_ICD10 to Clinical Governance queue.",
        "priority": "High",
        "status": "Planned",
        "owner": "Product Owner / Data Eng",
    },
]

DEFAULT_RAID: List[Dict[str, str]] = [
    {
        "initiative_name": "Facets Claims Lakehouse Modernization",
        "item_type": "Risk",
        "severity": "High",
        "description": "Late-arriving CMC_MEME_MEMBER updates cause orphan MEME_CK joins in daily claim loads.",
        "mitigation": "Implement '-1 Unknown Member' stub in Gold Fact and re-process on next Silver-to-Gold incremental run.",
        "status": "Mitigated",
    },
    {
        "initiative_name": "Facets Claims Lakehouse Modernization",
        "item_type": "Issue",
        "severity": "Medium",
        "description": "2% of Facets claim lines arrive with duplicate (CLCL_ID, CDML_SEQ_NO) during batch retries.",
        "mitigation": "Deterministic deduplication in Silver layer + route duplicates to ERR_CLAIM_LINES for source team review.",
        "status": "Open",
    },
    {
        "initiative_name": "CMS Medicare Advantage Encounter Compliance",
        "item_type": "Dependency",
        "severity": "High",
        "description": "Requires updated Facets 5.80 CARC/RARC reference table from EDI 835 team before Release 2.0.",
        "mitigation": "Scheduled bi-weekly sync with EDI & Product Owner; fallback to static CMS CARC lookup.",
        "status": "Open",
    },
]

ETL_DESIGN_CHECKLIST: List[Dict[str, str]] = [
    {"Gate": "STTM & Spec Sign-off", "Check": "All source-to-target mappings approved by Product Owner & Data Architect", "Layer": "Governance"},
    {"Gate": "Idempotency & Restartability", "Check": "Pipeline can re-run for same _batch_id without duplicating Gold rows", "Layer": "Bronze/Silver"},
    {"Gate": "Data Scenario Coverage", "Check": "Reversals (91), Denials (11), Pended (01), COB, and Null Dx handled explicitly", "Layer": "Silver"},
    {"Gate": "Referential Integrity", "Check": "Orphan MEME_CK / PRPR_ID handled via late-arriving dimension stub (-1)", "Layer": "Gold"},
    {"Gate": "DQ Quarantine Routing", "Check": "Failed records routed to ERR_* tables with _dq_error_reason instead of silent drop", "Layer": "Silver"},
    {"Gate": "Query & Partition Tuning", "Check": "DuckDB/SQL joins use indexed keys; Gold aggregations avoid SELECT * scans", "Layer": "Gold"},
]


def seed_governance_data() -> None:
    with get_connection() as conn:
        if conn.execute("SELECT COUNT(*) FROM initiatives").fetchone()[0] == 0:
            for item in DEFAULT_INITIATIVES:
                conn.execute(
                    """
                    INSERT INTO initiatives (
                        initiative_name, feature_name, release_version, subject_area,
                        business_requirement, data_requirement, priority, status, owner
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["initiative_name"], item["feature_name"], item["release_version"],
                        item["subject_area"], item["business_requirement"], item["data_requirement"],
                        item["priority"], item["status"], item["owner"],
                    ),
                )
        if conn.execute("SELECT COUNT(*) FROM raid_items").fetchone()[0] == 0:
            for r in DEFAULT_RAID:
                conn.execute(
                    """
                    INSERT INTO raid_items (
                        initiative_name, item_type, severity, description, mitigation, status
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        r["initiative_name"], r["item_type"], r["severity"],
                        r["description"], r["mitigation"], r["status"],
                    ),
                )
        conn.commit()


def get_initiatives_df() -> pd.DataFrame:
    seed_governance_data()
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM initiatives ORDER BY release_version, id").fetchall()
        return pd.DataFrame([dict(r) for r in rows])


def add_initiative(item: Dict[str, Any]) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO initiatives (
                initiative_name, feature_name, release_version, subject_area,
                business_requirement, data_requirement, priority, status, owner
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["initiative_name"], item["feature_name"], item["release_version"],
                item["subject_area"], item["business_requirement"], item["data_requirement"],
                item["priority"], item["status"], item["owner"],
            ),
        )
        conn.commit()


def get_raid_df() -> pd.DataFrame:
    seed_governance_data()
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM raid_items ORDER BY id DESC").fetchall()
        return pd.DataFrame([dict(r) for r in rows])


def add_raid_item(item: Dict[str, Any]) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO raid_items (
                initiative_name, item_type, severity, description, mitigation, status
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                item["initiative_name"], item["item_type"], item["severity"],
                item["description"], item["mitigation"], item["status"],
            ),
        )
        conn.commit()
