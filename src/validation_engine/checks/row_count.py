from __future__ import annotations

from validation_engine.checks.base import ValidationCheck
from validation_engine.models import PipelineTestCase, ValidationRule
from validation_engine.spark_io import read_asset


class RowCountCheck(ValidationCheck):
    def evaluate(self, test_case: PipelineTestCase, rule: ValidationRule) -> tuple[str, dict]:
        source_count = read_asset(self.spark, test_case.source).count()
        target_count = read_asset(self.spark, test_case.target).count()
        variance = abs(source_count - target_count)
        tolerance = max(1, int(source_count * (rule.tolerance_pct / 100)))
        status = "passed" if variance <= tolerance else "failed"
        return status, {
            "source_count": source_count,
            "target_count": target_count,
            "variance": variance,
            "tolerance": tolerance,
            "tolerance_pct": rule.tolerance_pct,
        }

