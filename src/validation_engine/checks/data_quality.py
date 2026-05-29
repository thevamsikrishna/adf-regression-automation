from __future__ import annotations

from functools import reduce

from pyspark.sql import functions as F

from validation_engine.checks.base import ValidationCheck
from validation_engine.models import PipelineTestCase, ValidationRule
from validation_engine.spark_io import read_asset


class NullCheck(ValidationCheck):
    def evaluate(self, test_case: PipelineTestCase, rule: ValidationRule) -> tuple[str, dict]:
        df = read_asset(self.spark, test_case.target)
        null_counts = {
            column: df.filter(F.col(column).isNull()).count()
            for column in rule.columns
        }
        failed_columns = {column: count for column, count in null_counts.items() if count > 0}
        return ("passed" if not failed_columns else "failed"), {"null_counts": null_counts}


class DuplicateCheck(ValidationCheck):
    def evaluate(self, test_case: PipelineTestCase, rule: ValidationRule) -> tuple[str, dict]:
        df = read_asset(self.spark, test_case.target)
        key_columns = rule.columns or test_case.target.key_columns
        duplicates = (
            df.groupBy(*key_columns)
            .count()
            .filter(F.col("count") > 1)
            .count()
        )
        return ("passed" if duplicates == 0 else "failed"), {
            "duplicate_key_count": duplicates,
            "key_columns": key_columns,
        }


class ReconciliationCheck(ValidationCheck):
    def evaluate(self, test_case: PipelineTestCase, rule: ValidationRule) -> tuple[str, dict]:
        source_df = read_asset(self.spark, test_case.source)
        target_df = read_asset(self.spark, test_case.target)
        keys = rule.columns or test_case.source.key_columns
        compare_columns = rule.parameters.get("compare_columns", [])

        joined = source_df.alias("s").join(target_df.alias("t"), keys, "full_outer")
        mismatch_condition = reduce(
            lambda left, right: left | right,
            [F.col(f"s.{c}") != F.col(f"t.{c}") for c in compare_columns],
        )
        mismatch_count = joined.filter(mismatch_condition).count() if compare_columns else 0
        source_only = joined.filter(F.col(f"t.{keys[0]}").isNull()).count()
        target_only = joined.filter(F.col(f"s.{keys[0]}").isNull()).count()
        status = "passed" if mismatch_count == 0 and source_only == 0 and target_only == 0 else "failed"
        return status, {
            "mismatch_count": mismatch_count,
            "source_only_count": source_only,
            "target_only_count": target_only,
            "key_columns": keys,
            "compare_columns": compare_columns,
        }

