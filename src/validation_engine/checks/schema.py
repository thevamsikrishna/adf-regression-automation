from __future__ import annotations

from validation_engine.checks.base import ValidationCheck
from validation_engine.models import PipelineTestCase, ValidationRule
from validation_engine.spark_io import read_asset


class SchemaCheck(ValidationCheck):
    def evaluate(self, test_case: PipelineTestCase, rule: ValidationRule) -> tuple[str, dict]:
        target_df = read_asset(self.spark, test_case.target)
        actual_schema = {field.name: field.dataType.simpleString() for field in target_df.schema.fields}
        mismatches = {
            column: {"expected": expected, "actual": actual_schema.get(column)}
            for column, expected in rule.expected_schema.items()
            if actual_schema.get(column) != expected
        }
        extra_columns = sorted(set(actual_schema) - set(rule.expected_schema))
        missing_columns = sorted(set(rule.expected_schema) - set(actual_schema))
        status = "passed" if not mismatches and not missing_columns else "failed"
        return status, {
            "mismatches": mismatches,
            "extra_columns": extra_columns,
            "missing_columns": missing_columns,
            "actual_column_count": len(actual_schema),
        }

