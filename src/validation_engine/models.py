from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Severity(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"


class CheckType(str, Enum):
    row_count = "row_count"
    schema = "schema"
    null_check = "null_check"
    duplicate_check = "duplicate_check"
    reconciliation = "reconciliation"
    sql_assertion = "sql_assertion"


class DataAsset(BaseModel):
    name: str
    format: str = "delta"
    path: str | None = None
    database: str | None = None
    table: str | None = None
    query: str | None = None
    key_columns: list[str] = Field(default_factory=list)


class ValidationRule(BaseModel):
    name: str
    type: CheckType
    severity: Severity = Severity.high
    enabled: bool = True
    tolerance_pct: float = 0.0
    columns: list[str] = Field(default_factory=list)
    expected_schema: dict[str, str] = Field(default_factory=dict)
    sql: str | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)


class PipelineTestCase(BaseModel):
    test_case_id: str
    pipeline_name: str
    business_domain: str
    adf_pipeline: str
    databricks_job_id: str | None = None
    environment: str = "dev"
    concurrency_group: str = "default"
    timeout_minutes: int = 45
    max_retries: int = 2
    parameters: dict[str, Any] = Field(default_factory=dict)
    source: DataAsset
    target: DataAsset
    validations: list[ValidationRule]


class ValidationResult(BaseModel):
    test_case_id: str
    pipeline_name: str
    validation_name: str
    check_type: CheckType
    status: str
    severity: Severity
    details: dict[str, Any] = Field(default_factory=dict)
    duration_ms: int = 0

