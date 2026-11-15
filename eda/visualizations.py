"""Interactive Plotly visualizations and automatic chart suggestions."""
from __future__ import annotations

from itertools import combinations
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
import plotly.express as px


_NUMERIC_TYPES = {"integer", "float"}


def _records(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def _require_column(frame: pd.DataFrame, column: str) -> None:
    if column not in frame.columns:
        raise ValueError(f"Column '{column}' was not found in the dataset")


def _numeric_series(frame: pd.DataFrame, column: str) -> pd.Series:
    _require_column(frame, column)
    values = pd.to_numeric(frame[column], errors="coerce")
    return values.where(np.isfinite(values))


def recommend_charts(
    rows: Iterable[dict[str, Any]],
    schema: dict[str, dict[str, Any]],
    max_categories_for_pie: int = 8,
) -> list[dict[str, Any]]:
    """Suggest charts based on column types and observed cardinality."""
    records = _records(rows)
    frame = pd.DataFrame(records)
    numeric = [
        column for column, rules in schema.items()
        if rules.get("type") in _NUMERIC_TYPES and column in frame.columns
    ]
    categorical = [
        column for column, rules in schema.items()
        if rules.get("type") not in _NUMERIC_TYPES and column in frame.columns
    ]

    suggestions = []
    for column in numeric:
        suggestions.append({"chart": "histogram", "columns": [column],
                            "reason": "Inspect the numeric distribution."})
        suggestions.append({"chart": "box", "columns": [column],
                            "reason": "Inspect spread and potential outliers."})

    for column in categorical:
        suggestions.append({"chart": "bar", "columns": [column],
                            "reason": "Compare category frequencies."})
        count = frame[column].dropna().nunique()
        if 1 < count <= max_categories_for_pie:
            suggestions.append({"chart": "pie", "columns": [column],
                                "reason": "Show proportions for a small number of categories."})

    for left, right in list(combinations(numeric, 2))[:10]:
        suggestions.append({"chart": "scatter", "columns": [left, right],
                            "reason": "Explore the relationship between two numeric columns."})

    if len(numeric) >= 2:
        suggestions.append({"chart": "correlation_heatmap", "columns": numeric,
                            "reason": "Compare pairwise numeric correlations."})

    return suggestions


def create_histogram(
    rows: Iterable[dict[str, Any]], column: str, bins: int = 30
):
    if bins < 1:
        raise ValueError("bins must be at least 1")
    frame = pd.DataFrame(_records(rows))
    values = _numeric_series(frame, column).dropna()
    if values.empty:
        raise ValueError(f"Column '{column}' has no valid numeric values")
    plot_frame = pd.DataFrame({column: values})
    return px.histogram(plot_frame, x=column, nbins=bins,
                        title=f"Distribution of {column}",
                        labels={column: column, "count": "Frequency"})


def create_box_plot(rows: Iterable[dict[str, Any]], column: str):
    frame = pd.DataFrame(_records(rows))
    values = _numeric_series(frame, column).dropna()
    if values.empty:
        raise ValueError(f"Column '{column}' has no valid numeric values")
    plot_frame = pd.DataFrame({column: values})
    return px.box(plot_frame, y=column, points="outliers",
                  title=f"Box plot of {column}")


def create_scatter_plot(
    rows: Iterable[dict[str, Any]], x_column: str, y_column: str,
    color_column: str | None = None,
):
    frame = pd.DataFrame(_records(rows))
    x = _numeric_series(frame, x_column)
    y = _numeric_series(frame, y_column)
    plot_frame = pd.DataFrame({x_column: x, y_column: y})
    if color_column is not None:
        _require_column(frame, color_column)
        plot_frame[color_column] = frame[color_column]
    plot_frame = plot_frame.dropna(subset=[x_column, y_column])
    if plot_frame.empty:
        raise ValueError("No complete numeric pairs are available for this scatter plot")
    return px.scatter(plot_frame, x=x_column, y=y_column,
                      color=color_column,
                      title=f"{y_column} vs {x_column}")


def create_bar_chart(
    rows: Iterable[dict[str, Any]], column: str, top_n: int = 20
):
    if top_n < 1:
        raise ValueError("top_n must be at least 1")
    frame = pd.DataFrame(_records(rows))
    _require_column(frame, column)
    labels = frame[column].map(
        lambda value: "(Missing)" if pd.isna(value) else str(value)
    )
    counts = labels.value_counts().head(top_n).rename_axis("category").reset_index(name="count")
    if counts.empty:
        raise ValueError(f"Column '{column}' has no values to plot")
    return px.bar(counts, x="category", y="count",
                  title=f"Frequency of {column}",
                  labels={"category": column, "count": "Frequency"})


def create_pie_chart(
    rows: Iterable[dict[str, Any]], column: str, top_n: int = 8
):
    if top_n < 2:
        raise ValueError("top_n must be at least 2")
    frame = pd.DataFrame(_records(rows))
    _require_column(frame, column)
    labels = frame[column].map(
        lambda value: "(Missing)" if pd.isna(value) else str(value)
    )
    counts = labels.value_counts()
    if counts.empty:
        raise ValueError(f"Column '{column}' has no values to plot")
    if len(counts) > top_n:
        head = counts.head(top_n - 1)
        counts = pd.concat([head, pd.Series({"Other": counts.iloc[top_n - 1:].sum()})])
    plot_frame = counts.rename_axis("category").reset_index(name="count")
    return px.pie(plot_frame, names="category", values="count",
                  title=f"Composition of {column}")


def create_correlation_heatmap(
    correlation_report: dict[str, Any], method: str = "pearson"
):
    if method not in {"pearson", "spearman"}:
        raise ValueError("method must be 'pearson' or 'spearman'")
    result = correlation_report.get(method, {})
    columns = result.get("columns", [])
    matrix = result.get("matrix", [])
    if not columns or not matrix:
        raise ValueError("No correlation matrix is available")
    return px.imshow(
        matrix, x=columns, y=columns, zmin=-1, zmax=1,
        color_continuous_scale="RdBu_r", origin="lower",
        aspect="auto", title=f"{method.title()} correlation matrix",
        labels={"x": "Variable", "y": "Variable", "color": "Correlation"},
    )


def build_eda_figures(
    rows: Iterable[dict[str, Any]],
    schema: dict[str, dict[str, Any]],
    correlation_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a practical starter set of automatically suggested figures."""
    records = _records(rows)
    suggestions = recommend_charts(records, schema)
    figures = {}
    scatter_count = 0

    for suggestion in suggestions:
        chart = suggestion["chart"]
        columns = suggestion["columns"]
        key = f"{chart}__{'__'.join(columns)}"
        try:
            if chart == "histogram":
                figures[key] = create_histogram(records, columns[0])
            elif chart == "box":
                figures[key] = create_box_plot(records, columns[0])
            elif chart == "bar":
                figures[key] = create_bar_chart(records, columns[0])
            elif chart == "pie":
                figures[key] = create_pie_chart(records, columns[0])
            elif chart == "scatter" and scatter_count < 5:
                figures[key] = create_scatter_plot(records, columns[0], columns[1])
                scatter_count += 1
            elif chart == "correlation_heatmap" and correlation_report:
                figures[key] = create_correlation_heatmap(correlation_report)
        except ValueError:
            # A column can be empty or unsuitable for a chart; skip that chart.
            continue

    return figures


def save_figures_html(
    figures: dict[str, Any], output_dir: str | Path = "exports/plots"
) -> list[str]:
    """Save Plotly figures as standalone interactive HTML files."""
    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, figure in figures.items():
        safe_name = "".join(
            character if character.isalnum() or character in "-_" else "_"
            for character in name
        )
        path = folder / f"{safe_name}.html"
        figure.write_html(path, include_plotlyjs="cdn")
        paths.append(str(path))
    return paths
