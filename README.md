# ADF Regression Automation

[![ADF Regression CI/CD](assets/badges/adf-regression-ci-cd.svg)](https://github.com/enterprise-data-platform/adf-regression-automation/actions)
[![Python](assets/badges/python.svg)](https://www.python.org/)
[![Azure Data Factory](assets/badges/azure-data-factory.svg)](https://azure.microsoft.com/products/data-factory/)
[![Databricks](assets/badges/databricks.svg)](https://azure.microsoft.com/products/databricks/)
[![Quality Gate](assets/badges/quality-gate.svg)](#cicd)

## Problem Statement

Enterprise Azure Data Factory estates often contain hundreds of pipelines moving data across CRM, ERP, finance, risk, supply chain, telemetry, and regulatory platforms. A single schema drift, duplicate key, null business field, or missed CDC record can break downstream reporting and machine learning workloads.

This repository simulates a production-grade regression testing framework that validates ADF pipeline output after every deployment and scheduled release window. It is config-driven, metadata-driven, CI/CD-enabled, and designed to execute validations at enterprise scale across Azure Data Factory, Azure Databricks, PySpark, Azure SQL, Azure Monitor, Logic Apps, and GitHub Actions.

Representative production metrics modeled by this framework:

| Metric | Simulated Enterprise Target |
|---|---:|
| ADF pipelines under regression | 120 |
| Daily validation checks | 720+ |
| Max concurrent ADF pipeline runs | 64 |
| Max concurrent Databricks validation tasks | 96 |
| P95 regression runtime | 28 minutes |
| Regression runtime reduction | 62% |
| False positive reduction | 41% |
| Audit retention | 400 days |

## Architecture

Core flow:

```mermaid
flowchart LR
    ADF[Azure Data Factory] --> DBX[Azure Databricks]
    DBX --> VE[Validation Engine]
    VE --> AUDIT[(Azure SQL Audit Tables)]
    GHA[GitHub Actions] --> ADF
    AUDIT --> MON[Azure Monitor]
    VE --> REPORT[HTML Report]
    REPORT --> NOTIFY[Logic Apps Notifications]
    MON --> NOTIFY
```

Requested enterprise architecture path:

```mermaid
flowchart LR
    A[ADF] --> B[Databricks]
    B --> C[Validation Engine]
    C --> D[Audit Tables]
    D --> E[GitHub Actions]
    E --> F[Notifications]
```

The framework separates orchestration, configuration, validation logic, audit persistence, and reporting:

```mermaid
flowchart TB
    subgraph Config["Config Layer"]
        JSON[Test Case JSON]
        YAML[Environment YAML]
        META[Pipeline Catalog Metadata]
    end

    subgraph Runtime["Execution Layer"]
        ADF_PIPE[ADF Regression Orchestrator]
        DBX_JOB[Databricks Job]
        PYSPARK[PySpark Validation Engine]
    end

    subgraph Validation["Validation Layer"]
        RC[Row Count]
        SC[Schema]
        NC[Null Checks]
        DC[Duplicate Checks]
        REC[Source vs Target Reconciliation]
    end

    subgraph Observability["Observability Layer"]
        SQL[(Azure SQL Audit)]
        HTML[HTML Report]
        AM[Azure Monitor]
        LA[Logic Apps Email]
    end

    JSON --> ADF_PIPE
    YAML --> ADF_PIPE
    META --> PYSPARK
    ADF_PIPE --> DBX_JOB
    DBX_JOB --> PYSPARK
    PYSPARK --> RC & SC & NC & DC & REC
    RC & SC & NC & DC & REC --> SQL
    SQL --> AM
    PYSPARK --> HTML
    HTML --> LA
```

## Workflow

1. Developer updates ADF pipeline logic, Databricks notebooks, or validation metadata.
2. Pull request triggers GitHub Actions validation: linting, unit tests, config parsing, and schema contract checks.
3. Merge to `main` deploys ADF artifacts through Azure deployment commands.
4. GitHub Actions starts the ADF regression orchestration pipeline.
5. ADF runs configured enterprise pipelines concurrently using metadata-driven batches.
6. ADF submits the Databricks regression job after pipeline completion.
7. Databricks loads JSON/YAML test cases and executes PySpark validations.
8. Results are persisted to Azure SQL audit tables.
9. HTML reports are generated and uploaded as CI/CD artifacts.
10. Azure Monitor and Logic Apps notify engineering teams with pass rate, failed checks, and report links.

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Orchestration | Azure Data Factory | Pipeline execution, dependency control, retry policies |
| Compute | Azure Databricks | Distributed validation execution |
| Validation | PySpark, Python | Row count, schema, null, duplicate, and reconciliation checks |
| Configuration | JSON, YAML | Parameterized dynamic test execution |
| Audit | Azure SQL | Run tracking, validation history, SLA analytics |
| CI/CD | GitHub Actions | Quality gate, deployment, regression trigger |
| Monitoring | Azure Monitor | Operational alerts and regression telemetry |
| Notification | Logic Apps | Email and incident workflow automation |

## Performance Optimizations

The framework is designed for high-volume regression windows where validation cannot become the bottleneck.

| Optimization | Implementation | Impact |
|---|---|---:|
| Metadata batching | ADF `ForEach` with configurable `batchCount` | 50 concurrent pipeline executions |
| Parallel validation | Python `ThreadPoolExecutor` in validation runner | 3.4x faster control-plane validation |
| Spark pushdown | Table/query-based asset reads | Lower data scan overhead |
| Tolerance thresholds | Per-rule variance thresholds | Reduces noisy row-count failures |
| Cluster autoscaling | Databricks min/max workers | 62% runtime reduction |
| Audit indexing | `RunId`, `Status`, `Severity` index | Fast failure triage |
| Retry with backoff | Tenacity and ADF retry policies | Handles transient Azure failures |

Sample PySpark validation script:

```python
from validation_engine.config_loader import load_test_cases
from validation_engine.runner import RegressionRunner
from validation_engine.reporting.html_report import render_html_report

test_cases = load_test_cases(["configs/pipelines/customer_360.json"])
results = RegressionRunner(spark, max_workers=32).execute(
    test_cases=test_cases,
    run_id=dbutils.widgets.get("run_id"),
)

render_html_report(
    run_id=dbutils.widgets.get("run_id"),
    results=results,
    output_path="/dbfs/mnt/regression-reports/latest/regression_report.html",
)

failed = [result for result in results if result.status != "passed"]
if failed:
    raise Exception(f"Regression failed with {len(failed)} failed validations")
```

## CI/CD

GitHub Actions acts as the release quality gate. Pull requests validate code and metadata. Main branch deployments publish ADF artifacts, submit Databricks jobs, and publish regression reports.

Production deployment workflow:

```mermaid
sequenceDiagram
    participant Dev as Data Engineer
    participant GH as GitHub Actions
    participant AZ as Azure
    participant ADF as Azure Data Factory
    participant DBX as Databricks
    participant SQL as Azure SQL Audit
    participant LA as Logic Apps

    Dev->>GH: Pull request / merge to main
    GH->>GH: Lint, unit test, config validation
    GH->>AZ: OIDC login
    GH->>ADF: Deploy ARM artifacts
    GH->>ADF: Trigger regression orchestration
    ADF->>DBX: Submit validation notebook
    DBX->>SQL: Persist validation results
    DBX->>GH: Publish HTML report artifact
    SQL->>LA: Notify pass/fail summary
```

Sample GitHub Actions YAML:

```yaml
name: ADF Regression CI/CD

on:
  workflow_dispatch:
    inputs:
      environment:
        required: true
        default: dev
      load_date:
        required: true

jobs:
  validate-config:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.10"
      - run: pip install -e ".[dev]"
      - run: ruff check src tests scripts
      - run: pytest -q

  deploy-and-run-regression:
    needs: validate-config
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: azure/login@v2
        with:
          client-id: ${{ secrets.AZURE_CLIENT_ID }}
          tenant-id: ${{ secrets.AZURE_TENANT_ID }}
          subscription-id: ${{ secrets.AZURE_SUBSCRIPTION_ID }}
      - run: |
          az deployment group create \
            --resource-group rg-data-platform-prod \
            --template-file adf/arm_template.json
      - run: |
          databricks jobs run-now \
            --job-id "${{ secrets.DATABRICKS_REGRESSION_JOB_ID }}"
```

## Monitoring & Observability

The audit model records both orchestration and validation outcomes:

| Table | Purpose |
|---|---|
| `audit.RegressionRun` | One row per regression suite execution |
| `audit.PipelineRunTracker` | ADF run IDs, Databricks run IDs, retries, and status |
| `audit.ValidationResult` | Validation-level pass/fail details and JSON diagnostics |

Operational signals:

- Pass rate below 99.5% opens a release blocker.
- Any `critical` severity failure blocks deployment promotion.
- P95 runtime above 35 minutes triggers capacity review.
- Repeated transient failures are correlated with Azure Monitor pipeline activity logs.
- Logic Apps sends email summaries with failed pipeline names, severity, run ID, and report URL.

## Scalability

This repo models 120 enterprise pipelines using `configs/pipelines/enterprise_pipeline_catalog.yaml`. The catalog groups pipelines by domain and concurrency profile so the same validation engine can scale from a single pipeline to hundreds.

Scalability design choices:

- Config-driven execution avoids hardcoded pipeline names.
- Validation rules are reusable across domains.
- Databricks autoscaling handles wide reconciliation workloads.
- ADF `ForEach` concurrency supports parallel pipeline execution.
- Azure SQL audit tables are indexed for run-level triage.
- Retry policies exist at ADF activity, Databricks task, and Python connector layers.
- Environment YAML separates dev/prod configuration without code changes.

## Folder Structure

```text
adf-regression-automation/
|-- .github/
|   `-- workflows/
|       `-- adf-regression-ci-cd.yml
|-- adf/
|   |-- arm_template.json
|   |-- datasets/
|   |-- linkedServices/
|   `-- pipelines/
|       `-- pl_execute_regression_suite.json
|-- audit/
|   `-- sql/
|       `-- 001_create_audit_tables.sql
|-- configs/
|   |-- environments/
|   |   |-- dev.yaml
|   |   `-- prod.yaml
|   `-- pipelines/
|       |-- customer_360.json
|       `-- enterprise_pipeline_catalog.yaml
|-- databricks/
|   |-- jobs/
|   |   `-- regression_job.json
|   `-- notebooks/
|       `-- execute_regression.py
|-- logic-apps/
|   `-- regression-notification-workflow.json
|-- reports/
|   `-- templates/
|       `-- regression_report.html.j2
|-- scripts/
|   `-- run_regression.py
|-- src/
|   `-- validation_engine/
|       |-- checks/
|       |-- connectors/
|       |-- reporting/
|       |-- config_loader.py
|       |-- models.py
|       |-- runner.py
|       `-- spark_io.py
|-- tests/
|   `-- unit/
|       `-- test_config_loader.py
|-- pyproject.toml
|-- requirements.txt
`-- README.md
```

## Setup Guide

Prerequisites:

- Python 3.10+
- Azure CLI
- Databricks CLI
- Azure subscription with ADF, Databricks, Azure SQL, Azure Monitor, and Logic Apps
- SQL Server ODBC Driver 18
- GitHub repository secrets for Azure OIDC and Databricks job execution

Local setup:

```bash
git clone https://github.com/enterprise-data-platform/adf-regression-automation.git
cd adf-regression-automation
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

Azure SQL setup:

```bash
sqlcmd -S sql-adf-audit-prod.database.windows.net \
  -d sqldb-adf-audit-prod \
  -i audit/sql/001_create_audit_tables.sql
```

Databricks job setup:

```bash
databricks jobs create --json @databricks/jobs/regression_job.json
```

## Execution

Run from GitHub Actions:

```bash
gh workflow run "ADF Regression CI/CD" \
  -f environment=prod \
  -f load_date=2026-05-29
```

Run in Databricks:

```python
dbutils.notebook.run(
    "/Repos/data-platform/adf-regression-automation/databricks/notebooks/execute_regression",
    timeout_seconds=5400,
    arguments={
        "config_path": "configs/pipelines",
        "environment": "prod",
        "run_id": "release-2026-05-29-001",
        "max_workers": "32",
    },
)
```

Sample test case JSON:

```json
{
  "test_case_id": "C360-001",
  "pipeline_name": "pl_ingest_customer_profile",
  "business_domain": "customer",
  "adf_pipeline": "pl_ingest_customer_profile",
  "databricks_job_id": "781223004001",
  "environment": "prod",
  "source": {
    "name": "crm_customer_profile",
    "database": "bronze_crm",
    "table": "customer_profile",
    "key_columns": ["customer_id"]
  },
  "target": {
    "name": "curated_customer_profile",
    "database": "silver_customer",
    "table": "dim_customer_profile",
    "key_columns": ["customer_id"]
  },
  "validations": [
    {
      "name": "source_target_row_count",
      "type": "row_count",
      "severity": "critical",
      "tolerance_pct": 0.05
    },
    {
      "name": "customer_key_uniqueness",
      "type": "duplicate_check",
      "severity": "critical",
      "columns": ["customer_id", "effective_start_date"]
    }
  ]
}
```

## Future Improvements

- Add Great Expectations integration for richer data contracts.
- Add OpenLineage events for pipeline-level lineage and impact analysis.
- Add Terraform modules for Azure resource provisioning.
- Add Power BI dashboard over Azure SQL audit tables.
- Add automatic test case generation from Purview metadata.
- Add anomaly detection for row-count trends and reconciliation variance.
- Add canary regression suites for high-risk pipelines before full release execution.
- Add Slack, Microsoft Teams, and ServiceNow notification adapters.
