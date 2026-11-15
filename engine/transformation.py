
import copy
import math
import statistics

from collections import Counter

from .validation import is_missing, validate_type


def numeric_values(rows, column):

    values = []

    for row in rows:

        value = row.get(column)

        if is_missing(value) or isinstance(value, bool):
            continue

        try:
            number = float(value)

            if math.isfinite(number):
                values.append(number)

        except (ValueError, TypeError, OverflowError):
            continue

    return values


def calculate_fill_value(
    rows,
    column,
    strategy,
    schema,
    constant=None
):

    if strategy == "constant":

        if constant is None:
            raise ValueError("Provide a constant replacement value")

        return constant

    expected_type = schema.get(
        column, {}
    ).get("type")

    if strategy in ["mean", "median"]:

        values = numeric_values(rows, column)

        if not values:
            raise ValueError(
                f"No numeric values available in {column}"
            )

        if strategy == "mean":
            result = statistics.mean(values)

        else:
            result = statistics.median(values)

        if expected_type == "integer":
            return int(round(result))

        return float(result)

    elif strategy == "mode":

        values = [
            row.get(column)
            for row in rows
            if not is_missing(row.get(column))
        ]

        if not values:
            raise ValueError(
                f"No values available in {column}"
            )

        counts = Counter(str(value) for value in values)
        winner = counts.most_common(1)[0][0]

        result = next(
            value for value in values
            if str(value) == winner
        )

        if expected_type == "integer":
            return int(result)

        if expected_type == "float":
            return float(result)

        return result

    raise ValueError(f"Unsupported strategy: {strategy}")


def cast_value(value, expected_type):

    if expected_type == "integer":

        number = float(value)

        if not math.isfinite(number) or not number.is_integer():
            raise ValueError("Expected a finite integer")

        return int(number)

    elif expected_type == "float":

        number = float(value)

        if not math.isfinite(number):
            raise ValueError("Expected a finite number")

        return number

    elif expected_type == "string":
        return str(value)

    elif expected_type == "boolean":

        if isinstance(value, bool):
            return value

        if isinstance(value, str) and value.strip().lower() in [
            "true", "false"
        ]:
            return value.strip().lower() == "true"

        raise ValueError("Invalid boolean replacement")

    return value


def apply_transformations(
    rows,
    approved_actions,
    schema=None
):

    schema = schema or {}

    # Never modify the original uploaded records
    working = [
        copy.deepcopy(dict(row))
        for row in rows
    ]

    original_count = len(working)

    removed_indices = set()
    transformation_log = []

    for specification in approved_actions:

        action = specification.get("action")

        # Support both flat actions and recommendation alternatives
        params = dict(
            specification.get("parameters", {})
        )

        for key, value in specification.items():

            if key not in [
                "action", "parameters", "id", "issue",
                "message", "status", "alternatives",
                "requires_user_approval"
            ]:
                params.setdefault(key, value)

        column = params.get("column")

        target_indices = params.get("row_indices")

        if target_indices is not None:
            target_indices = set(
                int(index) for index in target_indices
            )

        affected = []

        if action == "keep":

            transformation_log.append({
                "action": "keep",
                "affected_count": 0
            })

            continue

        if action == "remove_rows":

            if target_indices is None:
                raise ValueError("row_indices required")

            removed_indices.update(
                index for index in target_indices
                if 1 <= index <= original_count
            )

            transformation_log.append({
                "action": action,
                "row_indices": sorted(removed_indices),
                "affected_count": len(removed_indices)
            })

            continue

        if not column:
            raise ValueError(
                f"Column required for action {action}"
            )

        if action == "fill_missing":

            strategy = params.get("strategy", "median")

            fill_value = calculate_fill_value(
                working,
                column,
                strategy,
                schema,
                params.get("value")
            )

            fill_value = cast_value(
                fill_value,
                schema.get(column, {}).get("type")
            )

            for index, row in enumerate(working, start=1):

                if (
                    target_indices is None
                    or index in target_indices
                ) and is_missing(row.get(column)):

                    row[column] = fill_value
                    affected.append(index)

            transformation_log.append({
                "action": action,
                "column": column,
                "strategy": strategy,
                "replacement": fill_value,
                "row_indices": affected,
                "affected_count": len(affected)
            })

        elif action in [
            "set_missing",
            "replace_invalid_with_missing"
        ]:

            for index, row in enumerate(working, start=1):

                if target_indices is not None and index not in target_indices:
                    continue

                value = row.get(column)

                should_change = not is_missing(value)

                if action == "replace_invalid_with_missing":

                    expected = schema.get(
                        column, {}
                    ).get("type")

                    should_change = (
                        should_change
                        and not validate_type(value, expected)
                    )

                if should_change:
                    row[column] = None
                    affected.append(index)

            transformation_log.append({
                "action": action,
                "column": column,
                "row_indices": affected,
                "affected_count": len(affected)
            })

        elif action == "replace_value":

            if target_indices is None or "value" not in params:
                raise ValueError(
                    "replace_value needs row_indices and value"
                )

            replacement = cast_value(
                params["value"],
                schema.get(column, {}).get("type")
            )

            for index, row in enumerate(working, start=1):

                if index in target_indices:
                    row[column] = replacement
                    affected.append(index)

            transformation_log.append({
                "action": action,
                "column": column,
                "replacement": replacement,
                "row_indices": affected,
                "affected_count": len(affected)
            })

        elif action == "cap_values":

            if target_indices is None:
                raise ValueError("row_indices required")

            lower = params.get("lower")
            upper = params.get("upper")

            if lower is not None and upper is not None and lower > upper:
                raise ValueError("lower cannot exceed upper")

            for index, row in enumerate(working, start=1):

                if index not in target_indices:
                    continue

                if is_missing(row.get(column)):
                    continue

                try:
                    value = float(row[column])
                except (ValueError, TypeError, OverflowError):
                    continue

                if not math.isfinite(value):
                    continue

                capped = value

                if lower is not None:
                    capped = max(capped, float(lower))

                if upper is not None:
                    capped = min(capped, float(upper))

                if capped != value:

                    row[column] = cast_value(
                        capped,
                        schema.get(column, {}).get("type")
                    )

                    affected.append(index)

            transformation_log.append({
                "action": action,
                "column": column,
                "lower": lower,
                "upper": upper,
                "row_indices": affected,
                "affected_count": len(affected)
            })

        else:

            raise ValueError(
                f"Unsupported transformation: {action}"
            )

    # Delete rows at the end so original row numbers stay stable
    cleaned_rows = [
        row for index, row in enumerate(working, start=1)
        if index not in removed_indices
    ]

    return {
        "rows": cleaned_rows,
        "transformation_log": transformation_log,
        "removed_row_indices": sorted(removed_indices),
        "original_record_count": original_count,
        "cleaned_record_count": len(cleaned_rows)
    }
