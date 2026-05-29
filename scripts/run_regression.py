from __future__ import annotations

import argparse
from pathlib import Path

from pyspark.sql import SparkSession

from validation_engine.config_loader import load_test_cases
from validation_engine.logging_config import configure_logging
from validation_engine.reporting.html_report import render_html_report
from validation_engine.runner import RegressionRunner


def main() -> int:
    parser = argparse.ArgumentParser(description="Run ADF regression validation suite.")
    parser.add_argument("--config-path", action="append", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--max-workers", type=int, default=16)
    parser.add_argument("--report-path", default="reports/output/regression_report.html")
    args = parser.parse_args()

    configure_logging()
    spark = SparkSession.builder.appName("adf-regression-automation").getOrCreate()
    test_cases = load_test_cases(args.config_path)
    results = RegressionRunner(spark, max_workers=args.max_workers).execute(test_cases, args.run_id)
    render_html_report(args.run_id, results, Path(args.report_path))
    return 1 if any(result.status != "passed" for result in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())

