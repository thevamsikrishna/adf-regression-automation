from __future__ import annotations

from abc import ABC, abstractmethod
from time import perf_counter

from validation_engine.models import PipelineTestCase, ValidationResult, ValidationRule


class ValidationCheck(ABC):
    def __init__(self, spark) -> None:
        self.spark = spark

    def run(self, test_case: PipelineTestCase, rule: ValidationRule) -> ValidationResult:
        started = perf_counter()
        status, details = self.evaluate(test_case, rule)
        return ValidationResult(
            test_case_id=test_case.test_case_id,
            pipeline_name=test_case.pipeline_name,
            validation_name=rule.name,
            check_type=rule.type,
            status=status,
            severity=rule.severity,
            details=details,
            duration_ms=int((perf_counter() - started) * 1000),
        )

    @abstractmethod
    def evaluate(self, test_case: PipelineTestCase, rule: ValidationRule) -> tuple[str, dict]:
        raise NotImplementedError

