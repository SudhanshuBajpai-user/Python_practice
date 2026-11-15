
import json
import math


# --------------------------------
# 1. MISSING VALUE CHECK
# --------------------------------

def is_missing(value):

    if value is None:
        return True

    if isinstance(value, str) and value.strip() == "":
        return True

    return False


# --------------------------------
# 2. COLUMN TYPE INFERENCE
# --------------------------------

def infer_column_type(values):

    values = [
        value for value in values
        if not is_missing(value)
    ]

    if not values:
        return "unknown"

    # Boolean detection
    def is_boolean(value):
        if isinstance(value, bool):
            return True

        if isinstance(value, str):
            return value.strip().lower() in ["true", "false"]

        return False

    if all(is_boolean(value) for value in values):
        return "boolean"

    # Integer detection
    def is_integer(value):
        if isinstance(value, bool):
            return False

        try:
            if isinstance(value, float):
                return math.isfinite(value) and value.is_integer()

            int(str(value).strip())
            return True

        except (ValueError, TypeError, OverflowError):
            return False

    if all(is_integer(value) for value in values):
        return "integer"

    # Float detection
    def is_float(value):
        try:
            return math.isfinite(float(value))

        except (ValueError, TypeError, OverflowError):
            return False

    if all(is_float(value) for value in values):
        return "float"

    return "string"


# --------------------------------
# 3. COMPLETE DATASET SCHEMA
# --------------------------------

def infer_schema(rows, sample_size=1000):

    if sample_size < 1:
        raise ValueError("Sample size must be positive")

    column_values = {}

    for index, row in enumerate(rows):

        if index >= sample_size:
            break

        if not isinstance(row, dict):
            raise TypeError("Each record must be a dictionary")

        for column, value in row.items():
            column_values.setdefault(column, [])
            column_values[column].append(value)

    inferred_schema = {}

    for column, values in column_values.items():

        inferred_schema[column] = infer_column_type(values)

    return inferred_schema


# --------------------------------
# 4. SCHEMA MERGING
# --------------------------------

def merge_schema(inferred_schema, custom_schema=None):

    custom_schema = custom_schema or {}

    final_schema = {}

    # First, process inferred columns
    for column, inferred_type in inferred_schema.items():

        final_schema[column] = {
            "type": inferred_type,
            "required": False
        }

        # Apply user-defined overrides
        if column in custom_schema:
            final_schema[column].update(
                custom_schema[column]
            )

    # Include custom-only columns too
    for column, rules in custom_schema.items():

        if column not in final_schema:

            final_schema[column] = {
                "type": rules.get("type", "unknown"),
                "required": False
            }

            final_schema[column].update(rules)

    return final_schema


# --------------------------------
# 5. LOAD CUSTOM SCHEMA CONFIG
# --------------------------------

def load_schema_config(path):

    with open(path, "r", encoding="utf-8") as file:
        config = json.load(file)

    if not isinstance(config, dict):
        raise ValueError("Schema configuration must be an object")

    columns = config.get("columns")

    if not isinstance(columns, dict):
        raise ValueError("Schema must contain a columns object")

    return config
