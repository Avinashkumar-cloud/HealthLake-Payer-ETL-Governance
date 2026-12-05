from datetime import date, timedelta
import random
from typing import Dict, List

import pandas as pd


PAYER_GLOSSARY: List[Dict[str, str]] = [
    {
        "Term / Facets Table": "CMC_CLCL_CLAIM",
        "Category": "Facets Core Table",
        "Definition": "Facets Claim Header table storing claim ID (CLCL_ID), claim type (M=Medical, H=Hospital, D=Dental), adjudication status (CLCL_CUR_STS), total charges, and paid date.",
    },
    {
        "Term / Facets Table": "CMC_CDML_CL_LINE",
        "Category": "Facets Core Table",
        "Definition": "Facets Medical/Hospital Claim Line detail table storing line-level CPT/HCPCS procedure codes, revenue codes, billed/allowed/paid amounts, deductibles, copays, and CARC denial codes.",
    },
    {
        "Term / Facets Table": "CMC_MEME_MEMBER",
        "Category": "Facets Core Table",
        "Definition": "Facets Member master table keyed by MEME_CK (Member Surrogate Key), linking subscribers (SBSB_CK), group IDs (GRGR_ID), plan/product (CSPD_CAT), and eligibility dates.",
    },
    {
        "Term / Facets Table": "CMC_PRPR_PROVIDER",
        "Category": "Facets Core Table",
        "Definition": "Facets Provider master table keyed by PRPR_ID, containing 10-digit NPI, taxonomy/specialty, network participation status (INN/OON), and Tax ID.",
    },
    {
        "Term / Facets Table": "CMC_GRGR_GROUP",
        "Category": "Facets Core Table",
        "Definition": "Facets Employer Group / Plan Sponsor table storing line of business (Commercial, Medicare Advantage, Medicaid), funding type (ASO vs Fully Insured), and effective dates.",
    },
    {
        "Term / Facets Table": "Adjudication Status (CLCL_CUR_STS)",
        "Category": "Payer Domain",
        "Definition": "Facets status code indicating claim lifecycle: 02=Processed/Paid, 11=Denied, 91=Reversed/Voided, 01=Pended/In-Review.",
    },
    {
        "Term / Facets Table": "MLR (Medical Loss Ratio)",
        "Category": "Payer KPI",
        "Definition": "Ratio of total medical claims paid to total premium revenue earned. ACA/CMS requires >= 80% (Individual/Small Group) or >= 85% (Large Group/Medicare Advantage).",
    },
    {
        "Term / Facets Table": "PMPM (Per Member Per Month)",
        "Category": "Payer KPI",
        "Definition": "Total allowed or paid claim spend divided by total member-months in a reporting period; key actuarial & utilization metric.",
    },
    {
        "Term / Facets Table": "CARC / RARC",
        "Category": "Claims / EDI 835",
        "Definition": "Claim Adjustment Reason Code & Remittance Advice Remark Code explaining claim denials or payment reductions (e.g., CO-45 Contractual Obligation, PR-1 Deductible).",
    },
    {
        "Term / Facets Table": "COB (Coordination of Benefits)",
        "Category": "Payer Domain",
        "Definition": "Process determining primary vs secondary payer responsibility when a member has coverage under multiple health plans.",
    },
]


def generate_facets_payer_dataset(seed: int = 42, n_claims: int = 600) -> Dict[str, pd.DataFrame]:
    """Generate linked synthetic Facets-style healthcare payer tables with realistic DQ & ETL scenarios."""
    rng = random.Random(seed)
    base_date = date(2025, 1, 1)

    # 1. CMC_GRGR_GROUP (Employer Groups / LOBs)
    groups = [
        {"GRGR_ID": "GRP1001", "GRGR_NAME": "Atrium Health Commercial", "LOB": "Commercial", "FUNDING_TYPE": "Fully Insured", "PMPM_PREMIUM": 540.00, "STATE": "NC"},
        {"GRGR_ID": "GRP1002", "GRGR_NAME": "Carolinas Senior Care MA", "LOB": "Medicare Advantage", "FUNDING_TYPE": "CMS Capitated", "PMPM_PREMIUM": 1120.00, "STATE": "NC"},
        {"GRGR_ID": "GRP1003", "GRGR_NAME": "Piedmont State Medicaid", "LOB": "Medicaid", "FUNDING_TYPE": "Managed Care", "PMPM_PREMIUM": 460.00, "STATE": "SC"},
        {"GRGR_ID": "GRP1004", "GRGR_NAME": "FinTech Corp ASO", "LOB": "Commercial", "FUNDING_TYPE": "ASO Self-Funded", "PMPM_PREMIUM": 495.00, "STATE": "VA"},
    ]
    df_grgr = pd.DataFrame(groups)

    # 2. CMC_PRPR_PROVIDER (Providers)
    specialties = ["Internal Medicine", "Cardiology", "Orthopedics", "Radiology", "Oncology", "Emergency Med", "Pediatrics"]
    provider_types = ["PHYS", "HOSP", "LAB", "ASC"]
    providers = []
    for i in range(1, 51):
        prpr_id = f"PR{i:05d}"
        # Inject 2 invalid NPIs for DQ testing
        npi = f"1{rng.randint(10000000, 99999999)}{i % 10}" if i not in (13, 37) else f"BADNPI{i}"
        providers.append(
            {
                "PRPR_ID": prpr_id,
                "PRPR_NAME": f"Provider Clinic {i}",
                "PRPR_NPI": npi,
                "PRPR_MCTR_TYPE": rng.choice(provider_types),
                "SPECIALTY": rng.choice(specialties),
                "NETWORK_STATUS": rng.choices(["INN", "OON"], weights=[0.84, 0.16])[0],
                "PRPR_STATE": rng.choice(["NC", "SC", "VA", "GA"]),
                "EFF_DT": "2023-01-01",
            }
        )
    df_prpr = pd.DataFrame(providers)

    # 3. CMC_MEME_MEMBER (Members)
    plans = ["PPO-GOLD", "HMO-SILVER", "MA-MAPD", "MED-STD"]
    members = []
    for i in range(1, 201):
        meme_ck = 100000 + i
        grp = rng.choice(groups)
        members.append(
            {
                "MEME_CK": meme_ck,
                "SBSB_CK": 50000 + (i // 2),
                "GRGR_ID": grp["GRGR_ID"],
                "LOB": grp["LOB"],
                "MEME_SEX": rng.choice(["F", "M"]),
                "MEME_BIRTH_DT": (date(1945, 1, 1) + timedelta(days=rng.randint(0, 26000))).isoformat(),
                "CSPD_CAT": rng.choice(plans),
                "MEME_ELIG_IND": rng.choices(["Y", "N"], weights=[0.95, 0.05])[0],
                "MEME_ZIP": f"282{rng.randint(10, 99)}",
            }
        )
    df_meme = pd.DataFrame(members)

    # 4. CMC_CLCL_CLAIM & 5. CMC_CDML_CL_LINE
    icd10_codes = ["I10", "E11.9", "J06.9", "M54.5", "Z00.00", "E78.5", "I25.10", "J45.909", "N39.0"]
    cpt_codes = ["99213", "99214", "99284", "71046", "80053", "93000", "27447", "43239", "99396"]
    carc_codes = ["", "", "", "", "CO-45", "PR-1", "CO-16", "CO-97", "CO-50"]

    claims = []
    claim_lines = []

    for idx in range(1, n_claims + 1):
        clcl_id = f"CLM2025{idx:06d}"
        meme_ck = rng.choice(members)["MEME_CK"]
        prpr_id = rng.choice(providers)["PRPR_ID"]
        cl_type = rng.choices(["M", "H", "D"], weights=[0.72, 0.22, 0.06])[0]

        # Inject referential integrity & data scenarios intentionally
        if idx in (25, 140, 310):
            meme_ck = 999999  # Orphan member key
        if idx in (45, 220):
            prpr_id = "PR99999"  # Orphan provider key

        svc_dt = base_date + timedelta(days=rng.randint(0, 330))
        rec_dt = svc_dt + timedelta(days=rng.randint(1, 14))
        paid_dt = rec_dt + timedelta(days=rng.randint(3, 25))

        # Status scenarios: 02=Paid, 11=Denied, 91=Reversed/Voided, 01=Pended
        status = rng.choices(["02", "11", "91", "01"], weights=[0.76, 0.13, 0.06, 0.05])[0]
        primary_dx = rng.choice(icd10_codes) if idx % 33 != 0 else None  # Inject ~3% missing Dx

        # Date anomaly scenario (paid before service date)
        if idx in (88, 275):
            paid_dt = svc_dt - timedelta(days=5)

        n_lines = rng.randint(1, 3)
        tot_chg = 0.0
        tot_paid = 0.0

        for line_no in range(1, n_lines + 1):
            billed = round(rng.uniform(85.0, 2800.0 if cl_type == "H" else 650.0), 2)
            allowed = round(billed * rng.uniform(0.55, 0.88), 2)

            if status == "02":
                deductible = round(min(allowed, rng.choice([0.0, 0.0, 50.0, 150.0])), 2)
                copay = rng.choice([0.0, 20.0, 35.0, 50.0])
                paid = round(max(0.0, allowed - deductible - copay), 2)
                carc = "CO-45" if allowed < billed else ""
            elif status == "11":
                deductible = 0.0
                copay = 0.0
                paid = 0.0
                carc = rng.choice(["CO-16", "CO-97", "CO-50", "PR-1"])
            elif status == "91":
                # Reversal / Adjustment scenario
                billed = -billed
                allowed = -allowed
                deductible = 0.0
                copay = 0.0
                paid = round(allowed * 0.85, 2)
                carc = "CO-45"
            else:  # 01 Pended
                deductible = 0.0
                copay = 0.0
                paid = 0.0
                carc = ""

            # Overpayment anomaly scenario for DQ check
            if idx == 112 and line_no == 1 and status == "02":
                paid = round(billed * 1.25, 2)

            tot_chg += billed
            tot_paid += paid

            line_rec = {
                "CLCL_ID": clcl_id,
                "CDML_SEQ_NO": line_no,
                "CPT_HCPCS_CD": rng.choice(cpt_codes),
                "SVC_FROM_DT": svc_dt.isoformat(),
                "CDML_CHG_AMT": billed,
                "CDML_ALLOW": allowed,
                "CDML_DED_AMT": deductible,
                "CDML_COPAY_AMT": copay,
                "CDML_PAID_AMT": paid,
                "CARC_CD": carc,
                "UNITS": rng.randint(1, 4),
            }
            claim_lines.append(line_rec)

            # Inject duplicate claim line scenario
            if idx in (60, 195, 410) and line_no == 1:
                claim_lines.append(dict(line_rec))

        claims.append(
            {
                "CLCL_ID": clcl_id,
                "MEME_CK": meme_ck,
                "PRPR_ID": prpr_id,
                "CLCL_CL_TYPE": cl_type,
                "CLCL_CUR_STS": status,
                "CLCL_SVC_FROM_DT": svc_dt.isoformat(),
                "CLCL_RECD_DT": rec_dt.isoformat(),
                "CLCL_PAID_DT": paid_dt.isoformat() if status in ("02", "91") else None,
                "PRIMARY_ICD10": primary_dx,
                "DRG_CD": f"DRG{rng.randint(100, 499)}" if cl_type == "H" else None,
                "CLCL_TOT_CHG": round(tot_chg, 2),
                "CLCL_TOT_PAYABLE": round(tot_paid, 2),
                "COB_IND": rng.choices(["N", "Y"], weights=[0.9, 0.1])[0],
            }
        )

    df_clcl = pd.DataFrame(claims)
    df_cdml = pd.DataFrame(claim_lines)

    return {
        "CMC_CLCL_CLAIM": df_clcl,
        "CMC_CDML_CL_LINE": df_cdml,
        "CMC_MEME_MEMBER": df_meme,
        "CMC_PRPR_PROVIDER": df_prpr,
        "CMC_GRGR_GROUP": df_grgr,
    }
