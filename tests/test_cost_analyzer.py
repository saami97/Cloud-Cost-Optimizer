from __future__ import annotations

import io
import importlib
from datetime import date, timedelta
from pathlib import Path
import sys
import unittest
from types import ModuleType, SimpleNamespace

from cost_analyzer.core import analyze_cost_rows, build_chart_rows, is_partial_analysis, load_cost_rows


ROOT = Path(__file__).resolve().parents[1]
SAMPLE_CSV = ROOT / "sample_data" / "sample_costs.csv"


class CostAnalyzerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rows = load_cost_rows(SAMPLE_CSV)
        cls.analysis = analyze_cost_rows(cls.rows)

    def test_sample_data_loads(self) -> None:
        self.assertEqual(len(self.rows), 32)

    def test_spike_is_detected(self) -> None:
        self.assertTrue(self.analysis.anomaly_flag)
        self.assertGreater(self.analysis.delta_percent, 25.0)
        self.assertLess(self.analysis.delta_percent, 35.0)
        self.assertIn("Amazon EC2", self.analysis.spike_summary)
        self.assertIn("prod-platform", self.analysis.spike_summary)

    def test_ec2_is_the_primary_driver(self) -> None:
        service = self.analysis.top_breakdowns["service"][0]
        account = self.analysis.top_breakdowns["account"][0]
        self.assertEqual(service.value, "Amazon EC2")
        self.assertEqual(account.value, "prod-platform")
        self.assertGreater(service.delta_cost, 50.0)

    def test_recommendations_are_ranked(self) -> None:
        self.assertEqual(self.analysis.recommendations[0].rank, 1)
        self.assertTrue(self.analysis.recommendations[0].title.startswith("Right-size Amazon EC2"))
        self.assertGreater(
            self.analysis.recommendations[0].estimated_savings,
            self.analysis.recommendations[1].estimated_savings,
        )

    def test_email_has_subject_and_body(self) -> None:
        self.assertIn("AWS spend up", self.analysis.email_subject)
        self.assertIn("Recommended next steps", self.analysis.email_body)

    def test_chart_rows_cover_every_day(self) -> None:
        chart_rows = build_chart_rows(self.rows)
        self.assertEqual(len(chart_rows), 16)
        self.assertEqual(chart_rows[-1]["series"], "7-day baseline avg")

    def test_calendar_gap_days_are_counted_in_baseline(self) -> None:
        rows = load_cost_rows(
            io.StringIO(
                """date,linked_account_id,linked_account_name,service,region,usage_type,operation,tag_env,tag_owner,unblended_cost,amortized_cost,usage_amount,usage_unit
2026-01-01,1,alpha,Amazon EC2,us-east-1,BoxUsage,RunInstances,prod,team,10,10,1,Hours
2026-01-03,1,alpha,Amazon EC2,us-east-1,BoxUsage,RunInstances,prod,team,10,10,1,Hours
2026-01-04,1,alpha,Amazon EC2,us-east-1,BoxUsage,RunInstances,prod,team,20,20,1,Hours
"""
            )
        )
        analysis = analyze_cost_rows(rows, lookback_days=2)
        self.assertEqual(analysis.baseline_average, 5.0)
        self.assertEqual(len(build_chart_rows(rows, lookback_days=2)), 8)

    def test_no_spike_uses_generic_summary(self) -> None:
        rows = load_cost_rows(
            io.StringIO(
                """date,linked_account_id,linked_account_name,service,region,usage_type,operation,tag_env,tag_owner,unblended_cost,amortized_cost,usage_amount,usage_unit
2026-02-01,1,alpha,Amazon EC2,us-east-1,BoxUsage,RunInstances,prod,team,10,10,1,Hours
2026-02-02,1,alpha,Amazon EC2,us-east-1,BoxUsage,RunInstances,prod,team,10,10,1,Hours
2026-02-03,1,alpha,Amazon EC2,us-east-1,BoxUsage,RunInstances,prod,team,10,10,1,Hours
2026-02-04,1,alpha,Amazon EC2,us-east-1,BoxUsage,RunInstances,prod,team,10,10,1,Hours
2026-02-05,1,alpha,Amazon EC2,us-east-1,BoxUsage,RunInstances,prod,team,10,10,1,Hours
2026-02-06,1,alpha,Amazon EC2,us-east-1,BoxUsage,RunInstances,prod,team,10,10,1,Hours
2026-02-07,1,alpha,Amazon EC2,us-east-1,BoxUsage,RunInstances,prod,team,10,10,1,Hours
2026-02-08,1,alpha,Amazon EC2,us-east-1,BoxUsage,RunInstances,prod,team,10,10,1,Hours
"""
            )
        )
        analysis = analyze_cost_rows(rows)
        self.assertFalse(analysis.anomaly_flag)
        self.assertIn("roughly in line", analysis.spike_summary)
        self.assertIn("Amazon EC2", analysis.spike_summary)
        self.assertEqual(analysis.email_subject, "AWS spend summary for Feb 08, 2026")

    def test_current_day_is_marked_partial(self) -> None:
        today = date.today()
        rows_csv = [
            "date,linked_account_id,linked_account_name,service,region,usage_type,operation,tag_env,tag_owner,unblended_cost,amortized_cost,usage_amount,usage_unit"
        ]
        for offset in range(7, -1, -1):
            day = today - timedelta(days=offset)
            rows_csv.append(
                f"{day.isoformat()},1,alpha,Amazon EC2,us-east-1,BoxUsage,RunInstances,prod,team,10,10,1,Hours"
            )
        rows = load_cost_rows(io.StringIO("\n".join(rows_csv)))
        analysis = analyze_cost_rows(rows)
        self.assertTrue(analysis.data_is_partial)
        self.assertIn("incomplete", analysis.spike_summary)

    def test_partial_analysis_helper_handles_old_result_shape(self) -> None:
        stale = SimpleNamespace(latest_date=date.today())
        fresh = SimpleNamespace(latest_date=date.today() - timedelta(days=1))
        explicit = SimpleNamespace(latest_date=date.today() - timedelta(days=1), data_is_partial=True)
        self.assertTrue(is_partial_analysis(stale))
        self.assertFalse(is_partial_analysis(fresh))
        self.assertTrue(is_partial_analysis(explicit))

    def test_app_imports_when_core_helper_is_missing(self) -> None:
        saved_modules = {
            name: sys.modules.get(name)
            for name in ("app", "streamlit", "cost_analyzer", "cost_analyzer.core")
        }
        fake_streamlit = ModuleType("streamlit")
        fake_core = ModuleType("cost_analyzer.core")
        for name in [
            "AnalysisResult",
            "CostRow",
            "DriverBreakdown",
            "Recommendation",
        ]:
            setattr(fake_core, name, object)
        fake_core.analyze_cost_rows = lambda *args, **kwargs: None
        fake_core.build_chart_rows = lambda *args, **kwargs: []
        fake_core.format_currency = lambda value: str(value)
        fake_core.format_date = lambda value: str(value)
        fake_core.format_percent = lambda value: str(value)
        fake_core.load_cost_rows = lambda source: []
        fake_core.markdown_table = lambda headers, rows: ""

        try:
            sys.modules["streamlit"] = fake_streamlit
            sys.modules["cost_analyzer.core"] = fake_core
            sys.modules.pop("cost_analyzer", None)
            sys.modules.pop("app", None)
            app = importlib.import_module("app")
            self.assertTrue(app._is_partial_analysis(SimpleNamespace(latest_date=date.today())))
        finally:
            for name, module in saved_modules.items():
                if module is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = module

    def test_parser_errors_are_explicit(self) -> None:
        with self.assertRaisesRegex(ValueError, "Missing required column: service"):
            load_cost_rows(io.StringIO("date,unblended_cost\n2026-01-01,10\n"))
        with self.assertRaisesRegex(ValueError, "Invalid date for date on row 2"):
            load_cost_rows(
                io.StringIO(
                    "date,service,unblended_cost\nnot-a-date,Amazon EC2,10\n"
                )
            )
        with self.assertRaisesRegex(ValueError, "Invalid numeric value for unblended_cost"):
            load_cost_rows(
                io.StringIO(
                    "date,service,unblended_cost\n2026-01-01,Amazon EC2,not-a-number\n"
                )
            )


if __name__ == "__main__":
    unittest.main()
