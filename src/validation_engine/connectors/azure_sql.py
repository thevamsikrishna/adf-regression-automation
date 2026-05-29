from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import pyodbc
from tenacity import retry, stop_after_attempt, wait_exponential

from validation_engine.models import ValidationResult


@dataclass(frozen=True)
class AzureSqlConfig:
    server: str
    database: str
    username: str
    password: str
    driver: str = "ODBC Driver 18 for SQL Server"

    @property
    def connection_string(self) -> str:
        return (
            f"DRIVER={{{self.driver}}};SERVER={self.server};DATABASE={self.database};"
            f"UID={self.username};PWD={self.password};Encrypt=yes;TrustServerCertificate=no;"
        )


class AzureSqlAuditWriter:
    def __init__(self, config: AzureSqlConfig) -> None:
        self.config = config

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=30))
    def write_results(self, run_id: str, results: Iterable[ValidationResult]) -> None:
        with pyodbc.connect(self.config.connection_string) as connection:
            cursor = connection.cursor()
            for result in results:
                cursor.execute(
                    """
                    INSERT INTO audit.ValidationResult
                    (RunId, TestCaseId, PipelineName, ValidationName, CheckType, Status, Severity,
                     DurationMs, DetailsJson, CreatedAtUtc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, SYSUTCDATETIME())
                    """,
                    run_id,
                    result.test_case_id,
                    result.pipeline_name,
                    result.validation_name,
                    result.check_type.value,
                    result.status,
                    result.severity.value,
                    result.duration_ms,
                    result.model_dump_json(),
                )
            connection.commit()

