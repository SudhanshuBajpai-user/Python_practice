
from engine.ingestion import read_rows
from engine.batching import batched
from engine.schema import (
    infer_schema,
    merge_schema,
    load_schema_config
)
from engine.validation import validate_row
from engine.duplicate import DuplicateDetector

from engine.profiling import NumericProfiler
from engine.recommendation import generate_recommendations
from engine.transformation import apply_transformations

from engine.reporting import (
    build_quality_report,
    export_results
)


def main():

    path = "data/students.csv"

    # 1. Schema
    config = load_schema_config("config/schema.json")

    inferred_schema = infer_schema(read_rows(path))

    final_schema = merge_schema(
        inferred_schema,
        config["columns"]
    )

    # 2. Read records for this initial prototype
    rows = list(read_rows(path))

    # 3. Profiling
    profiler = NumericProfiler(final_schema)

    for batch in batched(iter(rows), 3):
        profiler.update(batch)

    profile_report = profiler.report()

    # 4. Validation
    valid_count = 0
    invalid_count = 0

    for row in rows:

        errors = validate_row(row, final_schema)

        if errors:
            invalid_count += 1
        else:
            valid_count += 1

    # 5. Duplicates
    detector = DuplicateDetector(
        config.get("duplicate_keys", [])
    )

    for batch in batched(iter(rows), 3):

        for row in batch:
            detector.check(row)

    duplicate_statistics = detector.get_statistics()

    # 6. Recommendations
    recommendations = generate_recommendations(
        rows,
        final_schema,
        profile_report,
        config.get("duplicate_keys", [])
    )

    print("\nRECOMMENDATIONS")

    for recommendation in recommendations:
        print(recommendation)

    # 7. Transformations
    # No operations are applied until a user approves them.
    approved_actions = []

    result = apply_transformations(
        rows,
        approved_actions,
        final_schema
    )

    # 8. Final report
    report = build_quality_report(
        total_records=len(rows),
        valid_records=valid_count,
        invalid_records=invalid_count,
        duplicate_statistics=duplicate_statistics,
        profiling_report=profile_report,
        recommendations=recommendations,
        transformation_log=result["transformation_log"]
    )

    # 9. Export
    paths = export_results(
        result["rows"],
        report,
        output_dir="exports",
        dataset_format="csv"
    )

    print("\nEXPORT RESULTS")
    print(paths)


if __name__ == "__main__":
    main()
