
from engine.ingestion import read_rows
from engine.schema import infer_schema, merge_schema, load_schema_config
from engine.validation import validate_row
from engine.duplicate import DuplicateDetector
from engine.profiling import NumericProfiler
from engine.recommendation import generate_recommendations

from eda.statistics import describe_dataset
from eda.correlations import calculate_correlations
from eda.visualizations import (
    recommend_charts,
    build_eda_figures,
)


def ingestion_stage(file_path, sheet_name=None):
    rows = list(read_rows(file_path, sheet_name=sheet_name))

    if not rows:
        raise ValueError("Dataset is empty.")

    return rows


def schema_stage(rows, config_path=None):
    inferred_schema = infer_schema(iter(rows))

    custom_schema = (
        load_schema_config(config_path)
        if config_path else None
    )

    return merge_schema(inferred_schema, custom_schema)


def validation_stage(rows, schema):
    valid_records = []
    invalid_records = []

    for index, row in enumerate(rows, start=1):
        errors = validate_row(row, schema)

        if errors:
            invalid_records.append({
                "row_index": index,
                "record": row,
                "errors": errors
            })
        else:
            valid_records.append(row)

    return {
        "valid_records": valid_records,
        "invalid_records": invalid_records,
        "valid_count": len(valid_records),
        "invalid_count": len(invalid_records)
    }


def profiling_stage(rows, schema, batch_size=1000):
    profiler = NumericProfiler(schema)

    for start in range(0, len(rows), batch_size):
        profiler.update(rows[start:start + batch_size])

    return profiler.report()


def duplicate_stage(rows, duplicate_keys):
    if not duplicate_keys:
        return {
            "duplicate_count": 0,
            "unique_records": 0,
            "skipped_records": 0,
            "status": "not_configured"
        }

    detector = DuplicateDetector(duplicate_keys)

    duplicate_rows = []

    for index, row in enumerate(rows, start=1):
        if detector.check(row):
            duplicate_rows.append(index)

    result = detector.get_statistics()
    result["duplicate_row_indices"] = duplicate_rows
    result["status"] = "completed"

    return result


def eda_stage(rows, schema):
    statistics = describe_dataset(rows, schema)

    correlations = calculate_correlations(rows, schema)

    chart_recommendations = recommend_charts(rows, schema)

    figures = build_eda_figures(
        rows,
        schema,
        correlations
    )

    return {
        "statistics": statistics,
        "correlations": correlations,
        "chart_recommendations": chart_recommendations,
        "figures": figures
    }


def recommendation_stage(
    rows,
    schema,
    profiling_report,
    duplicate_keys=None
):
    return generate_recommendations(
        rows,
        schema,
        profiling_report,
        duplicate_keys
    )
