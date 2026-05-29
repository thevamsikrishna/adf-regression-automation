# Databricks notebook source
# MAGIC %md
# MAGIC # ADF Regression Validation Engine
# MAGIC Executes config-driven validation after ADF pipeline completion.

# COMMAND ----------

dbutils.widgets.text("config_path", "configs/pipelines")
dbutils.widgets.text("environment", "prod")
dbutils.widgets.text("run_id", "")
dbutils.widgets.text("max_workers", "32")

config_path = dbutils.widgets.get("config_path")
environment = dbutils.widgets.get("environment")
run_id = dbutils.widgets.get("run_id")
max_workers = int(dbutils.widgets.get("max_workers"))

# COMMAND ----------

from validation_engine.config_loader import load_test_cases
from validation_engine.logging_config import configure_logging
from validation_engine.reporting.html_report import render_html_report
from validation_engine.runner import RegressionRunner

configure_logging()

test_cases = [
    case for case in load_test_cases([config_path])
    if case.environment in {environment, "all"}
]

results = RegressionRunner(spark, max_workers=max_workers).execute(test_cases, run_id=run_id)
report_path = f"/dbfs/mnt/regression-reports/{environment}/{run_id}/regression_report.html"
render_html_report(run_id, results, report_path)

failed = [result for result in results if result.status != "passed"]
if failed:
    raise Exception(f"ADF regression failed: {len(failed)} validations failed. Report: {report_path}")

