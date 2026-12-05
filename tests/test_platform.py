import unittest

from core.db import init_db
from core.etl_pipeline import run_medallion_etl
from core.facets_generator import generate_facets_payer_dataset
from core.governance import get_initiatives_df, get_raid_df
from core.profiling import analyze_data_scenarios, evaluate_payer_dq_rules, profile_dataframe
from core.sttm import generate_technical_spec_markdown, get_sttm_df


class TestHealthLakePlatform(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        init_db()
        cls.tables = generate_facets_payer_dataset(seed=42, n_claims=300)

    def test_facets_generation(self) -> None:
        self.assertEqual(len(self.tables["CMC_CLCL_CLAIM"]), 300)
        self.assertGreater(len(self.tables["CMC_CDML_CL_LINE"]), 300)
        self.assertIn("MEME_CK", self.tables["CMC_MEME_MEMBER"].columns)
        self.assertIn("PRPR_NPI", self.tables["CMC_PRPR_PROVIDER"].columns)

    def test_profiling_and_dq_rules(self) -> None:
        prof = profile_dataframe(self.tables["CMC_CLCL_CLAIM"])
        self.assertIn("Column", prof.columns)
        self.assertIn("Null %", prof.columns)

        dq_df, score = evaluate_payer_dq_rules(self.tables)
        self.assertFalse(dq_df.empty)
        self.assertGreater(score, 0.0)
        self.assertLessEqual(score, 100.0)

    def test_scenario_analyzer(self) -> None:
        scen = analyze_data_scenarios(self.tables["CMC_CLCL_CLAIM"], self.tables)
        self.assertFalse(scen.empty)
        self.assertIn("ETL / Functional Requirement Impact", scen.columns)

    def test_medallion_etl_pipeline(self) -> None:
        result = run_medallion_etl(self.tables)
        self.assertIn("GLD_FCT_CLAIMS_MART", result["gold"])
        self.assertIn("GLD_AGG_PAYER_LOB_KPI", result["gold"])
        self.assertGreater(result["metrics"]["bronze_rows"], 0)
        self.assertGreater(result["metrics"]["silver_rows"], 0)
        self.assertGreater(result["metrics"]["quarantine_rows"], 0)
        self.assertFalse(result["gold"]["GLD_FCT_CLAIMS_MART"].empty)

    def test_sttm_and_governance(self) -> None:
        sttm_df = get_sttm_df("All")
        self.assertFalse(sttm_df.empty)
        md = generate_technical_spec_markdown(sttm_df, "All")
        self.assertIn("Source-to-Target Mapping (STTM)", md)

        init_df = get_initiatives_df()
        raid_df = get_raid_df()
        self.assertFalse(init_df.empty)
        self.assertFalse(raid_df.empty)


if __name__ == "__main__":
    unittest.main()
