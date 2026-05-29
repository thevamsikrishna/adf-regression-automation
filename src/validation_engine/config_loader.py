from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

import yaml

from validation_engine.models import PipelineTestCase


def load_test_cases(config_paths: Iterable[str | Path]) -> list[PipelineTestCase]:
    cases: list[PipelineTestCase] = []
    for config_path in config_paths:
        path = Path(config_path)
        if path.is_dir():
            files = sorted([*path.glob("*.json"), *path.glob("*.yaml"), *path.glob("*.yml")])
        else:
            files = [path]

        for file_path in files:
            payload = _read_config(file_path)
            entries = payload.get("test_cases", payload if isinstance(payload, list) else [payload])
            cases.extend(PipelineTestCase.model_validate(entry) for entry in entries)
    return cases


def _read_config(path: Path) -> dict | list:
    with path.open("r", encoding="utf-8") as handle:
        if path.suffix.lower() in {".yaml", ".yml"}:
            return yaml.safe_load(handle)
        return json.load(handle)

