"""Descriptive statistics for tabular records.

Rows are dictionaries and schema has the same shape produced by
engine.schema.merge_schema(), for example:
{"age": {"type": "integer", "required": True}}.
"""
from __future__ import annotations

import json
import math
from collections import Counter
from typing import Any, Iterable

import numpy as np


def is_missing(value: Any) -> bool:
    """Return True for None, blank strings and numeric NaN values."""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    if isinstance(value, (float, np.floating)):
        return math.isnan(float(value))
    return False


def _numeric_value(value: Any, expected_type: str) -> float | None:
    if is_missing(value) or isinstance(value, (bool, np.bool_)):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(number):
        return None
    if expected_type == "integer" and not number.is_integer():
        return None
    return number


def _stable_key(value: Any) -> str:
    """Build a stable key without conflating values of different types."""
    return f"{type(value).__name__}:{json.dumps(value, sort_keys=True, default=str)}"


def calculate_numeric_statistics(values: Iterable[float]) -> dict[str, Any]:
    """Calculate descriptive statistics for already-clean numeric values."""
    numbers = np.asarray(list(values), dtype=float)
    if numbers.size == 0:
        return {"count": 0}

    mean = float(np.mean(numbers))
    median = float(np.median(numbers))
    counts = Counter(numbers.tolist())
    mode, mode_frequency = counts.most_common(1)[0]
    std = float(np.std(numbers, ddof=0))
    variance = float(np.var(numbers, ddof=0))
    q1, q2, q3 = np.percentile(numbers, [25, 50, 75])

    # Population moment skewness and excess kurtosis. Undefined for constant data.
    skewness = None
    kurtosis = None
    if std > 0 and numbers.size >= 3:
        standardized = (numbers - mean) / std
        skewness = float(np.mean(standardized ** 3))
    if std > 0 and numbers.size >= 4:
        standardized = (numbers - mean) / std
        kurtosis = float(np.mean(standardized ** 4) - 3.0)

    return {
        "count": int(numbers.size),
        "mean": mean,
        "median": median,
        "mode": float(mode),
        "mode_frequency": int(mode_frequency),
        "min": float(np.min(numbers)),
        "max": float(np.max(numbers)),
        "range": float(np.max(numbers) - np.min(numbers)),
        "std": std,
        "variance": variance,
        "q1": float(q1),
        "q2": float(q2),
        "q3": float(q3),
        "iqr": float(q3 - q1),
        "skewness": skewness,
        "kurtosis_excess": kurtosis,
    }


def calculate_categorical_statistics(
    values: Iterable[Any], top_n: int = 10
) -> dict[str, Any]:
    """Return frequency statistics for a categorical column."""
    if top_n < 1:
        raise ValueError("top_n must be at least 1")

    valid_values = [value for value in values if not is_missing(value)]
    if not valid_values:
        return {
            "count": 0,
            "unique_count": 0,
            "mode": None,
            "mode_frequency": 0,
            "top_values": [],
        }

    counts = Counter(_stable_key(value) for value in valid_values)
    lookup = {}
    for value in valid_values:
        lookup.setdefault(_stable_key(value), value)

    top_values = [
        {"value": lookup[key], "frequency": int(frequency)}
        for key, frequency in counts.most_common(top_n)
    ]
    mode_key, mode_frequency = counts.most_common(1)[0]

    return {
        "count": len(valid_values),
        "unique_count": len(counts),
        "mode": lookup[mode_key],
        "mode_frequency": int(mode_frequency),
        "top_values": top_values,
    }


def describe_dataset(
    rows: Iterable[dict[str, Any]],
    schema: dict[str, dict[str, Any]],
    top_n: int = 10,
) -> dict[str, Any]:
    """Profile every schema column, including missing and invalid counts.

    Row indices are 1-based data-row indices (the header is not counted).
    """
    records = [dict(row) for row in rows]
    if top_n < 1:
        raise ValueError("top_n must be at least 1")

    report: dict[str, Any] = {
        "total_records": len(records),
        "columns": {},
    }

    for column, rules in schema.items():
        expected_type = rules.get("type", "unknown")
        values = [row.get(column) for row in records]
        missing_indices = [
            index for index, value in enumerate(values, start=1)
            if is_missing(value)
        ]

        if expected_type in {"integer", "float"}:
            numeric_values = []
            invalid_indices = []
            for index, value in enumerate(values, start=1):
                if is_missing(value):
                    continue
                converted = _numeric_value(value, expected_type)
                if converted is None:
                    invalid_indices.append(index)
                else:
                    numeric_values.append(converted)

            report["columns"][column] = {
                "data_type": expected_type,
                "kind": "numeric",
                "missing_count": len(missing_indices),
                "invalid_count": len(invalid_indices),
                "missing_row_indices": missing_indices,
                "invalid_row_indices": invalid_indices,
                "statistics": calculate_numeric_statistics(numeric_values),
            }
        else:
            categorical = calculate_categorical_statistics(values, top_n)
            report["columns"][column] = {
                "data_type": expected_type,
                "kind": "categorical",
                "missing_count": len(missing_indices),
                "missing_row_indices": missing_indices,
                "statistics": categorical,
            }

    return report
