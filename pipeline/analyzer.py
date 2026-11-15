
from pathlib import Path

from pipeline.stages import (
    ingestion_stage,
    schema_stage,
    validation_stage,
    profiling_stage,
    duplicate_stage,
    eda_stage,
    recommendation_stage,
)

from engine.schema import load_schema_config
from engine.reporting import build_quality_report


class DataAnalyzer:

    def __init__(self, config_path=None, batch_size=1000):
        self.config_path = config_path
        self.batch_size = batch_size

        self.config = (
            load_schema_config(config_path)
            if config_path else {}
        )

    def analyze(self, file_path, sheet_name=None):

        # Stage 1: Ingestion
        rows = ingestion_stage(file_path, sheet_name)

        # Stage 2: Schema inference and merging
        custom_schema = self.config.get("columns")

        from engine.schema import infer_schema, merge_schema

        inferred_schema = infer_schema(iter(rows))

        schema = merge_schema(
            inferred_schema,
            custom_schema
        )

        # Stage 3: Validation
        validation = validation_stage(rows, schema)

        # Stage 4: Numeric profiling
        profiling = profiling_stage(
            rows,
            schema,
            self.batch_size
        )

        # Stage 5: Duplicate detection
        duplicate_keys = self.config.get("duplicate_keys", [])

        duplicates = duplicate_stage(
            rows,
            duplicate_keys
        )

        # Stage 6: EDA
        eda = eda_stage(rows, schema)

        # Stage 7: Recommendations
        recommendations = recommendation_stage(
            rows,
            schema,
            profiling,
            duplicate_keys
        )

        # Stage 8: Unified quality report
        quality_report = build_quality_report(
            total_records=len(rows),
            valid_records=validation["valid_count"],
            invalid_records=validation["invalid_count"],
            duplicate_statistics=duplicates,
            profiling_report=profiling,
            recommendations=recommendations
        )

        return {
            "dataset": {
                "filename": Path(file_path).name,
                "total_records": len(rows),
                "columns": list(schema.keys())
            },
            "schema": schema,
            "validation": validation,
            "profiling": profiling,
            "duplicates": duplicates,
            "eda": eda,
            "recommendations": recommendations,
            "quality_report": quality_report
        }
