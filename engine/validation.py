
import math


# --------------------------------
# 1. TYPE VALIDATION
# --------------------------------

def validate_type(value, expected_type):

    if value is None:
        return False

    try:

        if expected_type == "string":
            return isinstance(value, str)

        elif expected_type == "integer":

            if isinstance(value, bool):
                return False

            if isinstance(value, int):
                return True

            if isinstance(value, float):
                return math.isfinite(value) and value.is_integer()

            int(str(value).strip())
            return True

        elif expected_type == "float":

            if isinstance(value, bool):
                return False

            return math.isfinite(float(value))

        elif expected_type == "boolean":

            if isinstance(value, bool):
                return True

            if isinstance(value, str):
                return value.strip().lower() in ["true", "false"]

            return False

        else:
            return False

    except (ValueError, TypeError, OverflowError):
        return False


# --------------------------------
# 2. CHECK MISSING VALUES
# --------------------------------

def is_missing(value):

    if value is None:
        return True

    if isinstance(value, str) and value.strip() == "":
        return True

    return False


# --------------------------------
# 3. ROW VALIDATION
# --------------------------------

def validate_row(row, schema):

    errors = []

    # Detect unexpected columns
    unexpected_columns = set(row.keys()) - set(schema.keys())

    for column in sorted(unexpected_columns):
        errors.append(
            f"Unexpected column: {column}"
        )

    # Validate expected columns
    for column, rules in schema.items():

        value = row.get(column)

        # Check missing values
        if is_missing(value):

            if rules.get("required", False):
                errors.append(
                    f"Missing required field: {column}"
                )

            continue

        expected_type = rules.get("type")

        # Check data type
        if not validate_type(value, expected_type):

            errors.append(
                f"Invalid type for {column}: expected {expected_type}"
            )

            continue

        # Check numeric constraints
        if expected_type in ["integer", "float"]:

            numeric_value = float(value)

            minimum = rules.get("min")
            maximum = rules.get("max")

            if minimum is not None and numeric_value < minimum:

                errors.append(
                    f"{column} is below minimum: {minimum}"
                )

            if maximum is not None and numeric_value > maximum:

                errors.append(
                    f"{column} exceeds maximum: {maximum}"
                )

    return errors
