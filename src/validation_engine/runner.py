from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from uuid import uuid4

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from validation_engine.checks.data_quality import DuplicateCheck, NullCheck, ReconciliationCheck
from validation_engine.checks.row_count import RowCountCheck
from validation_engine.checks.schema import SchemaCheck
from validation_engine.models import CheckType, PipelineTestCase, ValidationResult, ValidationRule

LOGGER = structlog.get_logger(__name__)


class RegressionRunner:
    def __init__(self, spark, max_workers: int = 16) -> None:
        self.spark = spark
        self.max_workers = max_workers
        self.checks = {
            CheckType.row_count: RowCountCheck(spark),
            CheckType.schema: SchemaCheck(spark),
            CheckType.null_check: NullCheck(spark),
            CheckType.duplicate_check: DuplicateCheck(spark),
            CheckType.reconciliation: ReconciliationCheck(spark),
        }

    def execute(self, test_cases: list[PipelineTestCase], run_id: str | None = None) -> list[ValidationResult]:
        execution_id = run_id or str(uuid4())
        LOGGER.info("regression_run_started", run_id=execution_id, test_case_count=len(test_cases))
        results: list[ValidationResult] = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {
                executor.submit(self._execute_case, test_case, rule): (test_case, rule)
                for test_case in test_cases
                for rule in test_case.validations
                if rule.enabled
            }
            for future in as_completed(futures):
                test_case, rule = futures[future]
                try:
                    result = future.result()
                    results.append(result)
                    LOGGER.info("validation_completed", **result.model_dump())
                except Exception as exc:
                    LOGGER.exception(
                        "validation_failed_unhandled",
                        test_case_id=test_case.test_case_id,
                        rule=rule.name,
                        error=str(exc),
                    )
                    results.append(_failure_result(test_case, rule, exc))
        LOGGER.info("regression_run_completed", run_id=execution_id, result_count=len(results))
        return results

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=15))
    def _execute_case(self, test_case: PipelineTestCase, rule: ValidationRule) -> ValidationResult:
        check = self.checks.get(rule.type)
        if check is None:
            raise ValueError(f"Unsupported validation rule type: {rule.type}")
        return check.run(test_case, rule)


def _failure_result(test_case: PipelineTestCase, rule: ValidationRule, exc: Exception) -> ValidationResult:
    return ValidationResult(
        test_case_id=test_case.test_case_id,
        pipeline_name=test_case.pipeline_name,
        validation_name=rule.name,
        check_type=rule.type,
        status="error",
        severity=rule.severity,
        details={"error": str(exc)},
    )

