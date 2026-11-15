
import os
import numpy as np
import pandas as pd
import pytest

from eda.statistics import (
    calculate_numeric_statistics,
    calculate_categorical_statistics,
    describe_dataset,
)

from eda.correlations import calculate_correlations

from eda.visualizations import (
    recommend_charts,
    build_eda_figures,
    save_figures_html,
)


@pytest.fixture
def sample_data():
    return [
        {"name": "Rahul", "age": 20, "marks": 85},
        {"name": "Priya", "age": 21, "marks": 92},
        {"name": "Aman", "age": 22, "marks": 76},
        {"name": "Neha", "age": 21, "marks": 90},
        {"name": "Karan", "age": 23, "marks": 68},
        {"name": "Meera", "age": 24, "marks": 88},
    ]


@pytest.fixture
def sample_schema():
    return {
        "name": {"type": "string"},
        "age": {"type": "integer"},
        "marks": {"type": "float"},
    }


def test_numeric_statistics():
    values = [10, 20, 30, 40, 50]

    result = calculate_numeric_statistics(values)

    assert result["mean"] == 30
    assert result["median"] == 30
    assert result["min"] == 10
    assert result["max"] == 50
    assert result["count"] == 5


def test_categorical_statistics():
    values = ["A", "B", "A", "C", "A"]

    result = calculate_categorical_statistics(values)

    assert result["count"] == 5
    assert result["unique_count"] == 3
    assert result["mode"] == "A"


def test_dataset_description(sample_data, sample_schema):
    result = describe_dataset(sample_data, sample_schema)

    assert isinstance(result, dict)
    assert result["total_records"] == 6
    assert "columns" in result

    assert "age" in result["columns"]
    assert "marks" in result["columns"]
    assert "name" in result["columns"]

    assert result["columns"]["age"]["kind"] == "numeric"
    assert result["columns"]["name"]["kind"] == "categorical"


def test_correlation_calculation(sample_data, sample_schema):
    result = calculate_correlations(sample_data, sample_schema)

    assert result is not None
    assert isinstance(result, dict)


def test_chart_recommendations(sample_data, sample_schema):
    result = recommend_charts(sample_data, sample_schema)

    assert result is not None
    assert isinstance(result, (list, dict))


def test_chart_generation(sample_data, sample_schema):
    correlations = calculate_correlations(sample_data, sample_schema)

    figures = build_eda_figures(
        sample_data,
        sample_schema,
        correlations
    )

    assert isinstance(figures, (list, dict))
    assert len(figures) > 0


def test_html_export(sample_data, sample_schema, tmp_path):
    correlations = calculate_correlations(sample_data, sample_schema)

    figures = build_eda_figures(
        sample_data,
        sample_schema,
        correlations
    )

    output_file = tmp_path / "eda_report.html"

    save_figures_html(figures, str(output_file))

    assert output_file.exists()
    assert output_file.stat().st_size > 0
