import csv
import json
import math
from pathlib import Path

import numpy as np


# --------------------------------------------------
# 1. CSV INGESTION
# --------------------------------------------------

def read_csv_rows(path):
    """Yield CSV records one at a time as dictionaries."""
    with open(path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError(f"CSV file has no header: {path}")

        for row in reader:
            yield row


# --------------------------------------------------
# 2. BATCH PROCESSING
# --------------------------------------------------

def batched(rows, size):
    """Yield lists containing at most 'size' records."""
    if size < 1:
        raise ValueError("Batch size must be at least 1")

    batch = []

    for row in rows:
        batch.append(row)

        if len(batch) == size:
            yield batch
            batch = []

    # Yield the final partial batch, if one remains.
    if batch:
        yield batch


# --------------------------------------------------
# 3. AUTOMATIC SCHEMA INFERENCE
# --------------------------------------------------

def infer_column_type(values):
    """Infer integer, float, or string from a collection of CSV values."""
    cleaned_values = [
        str(value).strip()
        for value in values
        if value is not None and str(value).strip() != ""
    ]

    if not cleaned_values:
        return "unknown"

    # Check integer first because integer strings can also be converted to float.
    try:
        for value in cleaned_values:
            int(value)
        return "integer"
    except (ValueError, TypeError):
        pass

    # If not all integers, check whether all values are finite floats.
    try:
        for value in cleaned_values:
            number = float(value)
            if not math.isfinite(number):
                return "string"
        return "float"
    except (ValueError, TypeError):
        return "string"


def infer_schema(path):
    """Infer a basic schema by inspecting every column in a CSV file."""
    with open(path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError(f"CSV file has no header: {path}")

        column_values = {column: [] for column in reader.fieldnames}

        for row in reader:
            for column in reader.fieldnames:
                column_values[column].append(row.get(column))

    return {
        column: infer_column_type(values)
        for column, values in column_values.items()
    }


# --------------------------------------------------
# 4. LOAD CUSTOM CONFIGURATION AND MERGE SCHEMAS
# --------------------------------------------------

def load_custom_config(path):
    """Load optional custom column rules and duplicate keys from JSON."""
    config_path = Path(path)

    if not config_path.exists():
        return {}, []

    with config_path.open("r", encoding="utf-8") as file:
        config = json.load(file)

    custom_schema = config.get("columns", {})
    duplicate_keys = config.get("duplicate_keys", [])

    if not isinstance(custom_schema, dict):
        raise ValueError("The 'columns' entry in the schema config must be an object")

    if not isinstance(duplicate_keys, list):
        raise ValueError("The 'duplicate_keys' entry must be a list")

    return custom_schema, duplicate_keys


def merge_schema(inferred_schema, custom_schema=None):
    """Create a final schema; custom rules override inferred defaults."""
    custom_schema = custom_schema or {}
    final_schema = {}

    # Start with every column discovered in the input data.
    for column, inferred_type in inferred_schema.items():
        final_type = inferred_type if inferred_type != "unknown" else "string"
        final_schema[column] = {
            "type": final_type,
            "required": False
        }

    # Also retain custom-only columns so required missing columns can be detected.
    for column, custom_rules in custom_schema.items():
        if column not in final_schema:
            final_schema[column] = {
                "type": "string",
                "required": False
            }

        if not isinstance(custom_rules, dict):
            raise ValueError(f"Rules for column '{column}' must be a JSON object")

        final_schema[column].update(custom_rules)

    # Validate the final schema configuration.
    allowed_types = {"string", "integer", "float", "boolean"}
    for column, rules in final_schema.items():
        expected_type = rules.get("type")
        if expected_type not in allowed_types:
            raise ValueError(
                f"Unsupported or missing type for column '{column}': {expected_type}"
            )

        if not isinstance(rules.get("required", False), bool):
            raise ValueError(f"'required' must be true or false for column '{column}'")

    return final_schema


# --------------------------------------------------
# 5. TYPE AND ROW VALIDATION
# --------------------------------------------------

def is_missing(value):
    return value is None or str(value).strip() == ""


def validate_type(value, expected_type):
    """Return True if a value can be interpreted as the requested type."""
    if value is None:
        return False

    text_value = str(value).strip()

    try:
        if expected_type == "string":
            return True

        if expected_type == "integer":
            int(text_value)
            return True

        if expected_type == "float":
            number = float(text_value)
            return math.isfinite(number)

        if expected_type == "boolean":
            return text_value.casefold() in {"true", "false"}

        return False

    except (ValueError, TypeError, OverflowError):
        return False


def validate_row(row, schema):
    """Return all schema validation errors found in one record."""
    errors = []

    unexpected_columns = set(row.keys()) - set(schema.keys())
    for column in sorted(unexpected_columns, key=lambda item: str(item)):
        errors.append(f"Unexpected column: {column}")

    for column, rules in schema.items():
        value = row.get(column)

        if is_missing(value):
            if rules.get("required", False):
                errors.append(f"Missing required field: {column}")
            continue

        expected_type = rules.get("type")
        if not validate_type(value, expected_type):
            errors.append(
                f"Invalid type for {column}: expected {expected_type}"
            )

    return errors


# --------------------------------------------------
# 6. DUPLICATE DETECTION
# --------------------------------------------------

def get_duplicate_key(row, duplicate_keys):
    """Build a hashable, case-insensitive key; return None if a key is missing."""
    values = []

    for column in duplicate_keys:
        value = row.get(column)

        if is_missing(value):
            return None

        values.append(str(value).strip().casefold())

    if not values:
        return None

    return tuple(values)


# --------------------------------------------------
# 7. NUMERIC PROFILING
# --------------------------------------------------

def update_profile(batch, profile_state, final_schema):
    """Collect finite numeric values for each numeric column."""
    for row in batch:
        for column in profile_state:
            value = row.get(column)

            if is_missing(value):
                continue

            expected_type = final_schema[column]["type"]
            if not validate_type(value, expected_type):
                continue

            try:
                if expected_type == "integer":
                    numeric_value = int(str(value).strip())
                elif expected_type == "float":
                    numeric_value = float(str(value).strip())
                else:
                    continue
            except (ValueError, TypeError, OverflowError):
                continue

            if math.isfinite(float(numeric_value)):
                profile_state[column].append(numeric_value)

    return profile_state


# --------------------------------------------------
# 8. IQR OUTLIER DETECTION
# --------------------------------------------------

def calculate_outliers(profile_state):
    """Calculate IQR bounds and report values outside those bounds."""
    outlier_report = {}

    for column, values in profile_state.items():
        if len(values) < 2:
            outlier_report[column] = {
                "count": 0,
                "values": [],
                "message": "Insufficient data for IQR analysis"
            }
            continue

        q1 = float(np.percentile(values, 25))
        q3 = float(np.percentile(values, 75))
        iqr = q3 - q1

        lower_bound = q1 - (1.5 * iqr)
        upper_bound = q3 + (1.5 * iqr)

        outliers = [
            value for value in values
            if value < lower_bound or value > upper_bound
        ]

        outlier_report[column] = {
            "q1": q1,
            "q3": q3,
            "iqr": float(iqr),
            "lower_bound": float(lower_bound),
            "upper_bound": float(upper_bound),
            "count": len(outliers),
            "values": outliers
        }

    return outlier_report


# --------------------------------------------------
# 9. MAIN ETL PIPELINE
# --------------------------------------------------

def run_pipeline(path, final_schema, duplicate_keys=None, batch_size=100):
    """Run batch validation, duplicate detection, profiling, and outlier analysis."""
    total_records = 0
    valid_records = 0
    invalid_records = 0
    duplicate_records = 0

    seen_records = set()

    if duplicate_keys is None:
        duplicate_keys = list(final_schema.keys())

    numeric_columns = [
        column
        for column, rules in final_schema.items()
        if rules.get("type") in {"integer", "float"}
    ]

    profile_state = {
        column: [] for column in numeric_columns
    }

    for batch_number, batch in enumerate(
        batched(read_csv_rows(path), batch_size), start=1
    ):
        print(f"\nProcessing batch {batch_number} ({len(batch)} records)")

        # Profile individually valid numeric values in this batch.
        # This includes numeric values from duplicate rows and rows that
        # may have an error in a different column.
        update_profile(batch, profile_state, final_schema)

        for row in batch:
            total_records += 1

            errors = validate_row(row, final_schema)
            if errors:
                invalid_records += 1
                print("Invalid:", row, errors)
            else:
                valid_records += 1

            duplicate_key = get_duplicate_key(row, duplicate_keys)
            if duplicate_key is not None:
                if duplicate_key in seen_records:
                    duplicate_records += 1
                    print("Duplicate:", row)
                else:
                    seen_records.add(duplicate_key)

    outlier_report = calculate_outliers(profile_state)

    return {
        "total_records": total_records,
        "valid_records": valid_records,
        "invalid_records": invalid_records,
        "duplicate_records": duplicate_records,
        "numeric_profile": {
            column: {
                "count": len(values),
                "values_used": values
            }
            for column, values in profile_state.items()
        },
        "outlier_report": outlier_report
    }


# --------------------------------------------------
# 10. SAVE THE QUALITY REPORT
# --------------------------------------------------

def save_report(report, output_path="reports/quality_report.json"):
    report_path = Path(output_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print(f"\nReport saved to: {report_path}")


# --------------------------------------------------
# 11. PROGRAM ENTRY POINT
# --------------------------------------------------

def main():
    dataset_path = Path("data/students.csv")
    config_path = Path("config/schema.json")

    if not dataset_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {dataset_path}. Put students.csv in the data/ folder."
        )

    # Infer the schema from the input dataset.
    inferred_schema = infer_schema(dataset_path)

    # Apply optional user-defined overrides.
    custom_schema, duplicate_keys = load_custom_config(config_path)
    final_schema = merge_schema(inferred_schema, custom_schema)

    print("INFERRED SCHEMA")
    print(json.dumps(inferred_schema, indent=4))

    print("\nFINAL SCHEMA")
    print(json.dumps(final_schema, indent=4))

    if not custom_schema:
        print(
            "\nNo custom schema found. Running with inferred types only. "
            "Add config/schema.json to enforce known data types and required fields."
        )

    report = run_pipeline(
        dataset_path,
        final_schema,
        duplicate_keys=duplicate_keys if duplicate_keys else None,
        batch_size=3
    )

    print("\nFINAL DATA QUALITY REPORT")
    print(json.dumps(report, indent=4))

    save_report(report)


if __name__ == "__main__":
    main()
