"""Pairwise Pearson and Spearman correlation analysis."""
from __future__ import annotations

import math
from typing import Any, Iterable

import numpy as np


def _as_number(value: Any, expected_type: str) -> float | None:
    if value is None or isinstance(value, (bool, np.bool_)):
        return None
    if isinstance(value, str) and not value.strip():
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


def _rankdata(values: np.ndarray) -> np.ndarray:
    """Return average ranks for ties (1-based ranks)."""
    order = np.argsort(values, kind="mergesort")
    sorted_values = values[order]
    ranks_sorted = np.empty(len(values), dtype=float)
    start = 0
    while start < len(values):
        end = start + 1
        while end < len(values) and sorted_values[end] == sorted_values[start]:
            end += 1
        average_rank = ((start + 1) + end) / 2.0
        ranks_sorted[start:end] = average_rank
        start = end
    ranks = np.empty(len(values), dtype=float)
    ranks[order] = ranks_sorted
    return ranks


def _pearson(x: np.ndarray, y: np.ndarray) -> float | None:
    if len(x) < 2:
        return None
    if np.std(x) == 0 or np.std(y) == 0:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def _correlation_result(
    rows: list[dict[str, Any]],
    left: str,
    right: str,
    left_type: str,
    right_type: str,
    method: str,
) -> dict[str, Any]:
    paired_x, paired_y = [], []
    for row in rows:
        x = _as_number(row.get(left), left_type)
        y = _as_number(row.get(right), right_type)
        if x is not None and y is not None:
            paired_x.append(x)
            paired_y.append(y)

    x = np.asarray(paired_x, dtype=float)
    y = np.asarray(paired_y, dtype=float)
    if len(x) < 2:
        return {"columns": [left, right], "count": len(x), "coefficient": None,
                "status": "insufficient_data"}

    if method == "spearman":
        coefficient = _pearson(_rankdata(x), _rankdata(y))
    else:
        coefficient = _pearson(x, y)

    status = "completed" if coefficient is not None else "constant_column"
    return {
        "columns": [left, right],
        "count": len(x),
        "coefficient": coefficient,
        "status": status,
    }


def calculate_correlations(
    rows: Iterable[dict[str, Any]],
    schema: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Calculate pairwise Pearson and Spearman correlation for numeric columns.

    Each pair uses pairwise-complete observations; missing or invalid values
    are excluded only for that pair. Correlation does not imply causation.
    """
    records = [dict(row) for row in rows]
    numeric = {
        column: rules.get("type")
        for column, rules in schema.items()
        if rules.get("type") in {"integer", "float"}
    }
    columns = list(numeric)

    def calculate(method: str) -> dict[str, Any]:
        matrix: list[list[float | None]] = [
            [None for _ in columns] for _ in columns
        ]
        pairs = []

        for i, left in enumerate(columns):
            for j in range(i, len(columns)):
                right = columns[j]
                result = _correlation_result(
                    records, left, right,
                    numeric[left], numeric[right], method
                )
                matrix[i][j] = result["coefficient"]
                matrix[j][i] = result["coefficient"]
                if i != j:
                    pairs.append(result)

        return {"columns": columns, "matrix": matrix, "pairs": pairs}

    return {
        "total_records": len(records),
        "pearson": calculate("pearson"),
        "spearman": calculate("spearman"),
        "note": "Correlation describes association, not causation.",
    }
