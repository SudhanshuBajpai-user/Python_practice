
from collections import Counter

from .validation import is_missing, validate_type


def generate_recommendations(
    rows,
    schema,
    profiling_report,
    duplicate_keys=None
):

    recommendations = []

    def add(issue, message, **details):

        recommendations.append({
            "id": f"REC-{len(recommendations) + 1:03d}",
            "issue": issue,
            "message": message,
            "requires_user_approval": True,
            "status": "pending",
            **details
        })

    for column, rules in schema.items():

        expected_type = rules.get("type", "unknown")

        values = [row.get(column) for row in rows]

        # ---------------------------
        # MISSING VALUE DETECTION
        # ---------------------------

        missing_indices = [
            i for i, value in enumerate(values, start=1)
            if is_missing(value)
        ]

        if missing_indices:

            numeric = expected_type in ["integer", "float"]
            strategy = "median" if numeric else "mode"

            alternatives = [
                {
                    "action": "fill_missing",
                    "parameters": {
                        "column": column,
                        "strategy": strategy,
                        "row_indices": missing_indices
                    }
                },
                {
                    "action": "keep",
                    "parameters": {"column": column}
                }
            ]

            if not numeric:
                alternatives.insert(1, {
                    "action": "fill_missing",
                    "parameters": {
                        "column": column,
                        "strategy": "constant",
                        "value": "UNKNOWN",
                        "row_indices": missing_indices
                    }
                })

            add(
                "missing_values",
                f"{column} contains missing values.",
                column=column,
                row_indices=missing_indices,
                count=len(missing_indices),
                suggested_action="fill_missing",
                parameters={
                    "column": column,
                    "strategy": strategy,
                    "row_indices": missing_indices
                },
                alternatives=alternatives
            )

        # ---------------------------
        # INVALID TYPE DETECTION
        # ---------------------------

        invalid_indices = [
            i for i, value in enumerate(values, start=1)
            if not is_missing(value)
            and not validate_type(value, expected_type)
        ]

        if invalid_indices:

            add(
                "invalid_type",
                f"{column} contains invalid data types.",
                column=column,
                row_indices=invalid_indices,
                count=len(invalid_indices),
                suggested_action="replace_invalid_with_missing",
                parameters={
                    "column": column,
                    "row_indices": invalid_indices
                },
                alternatives=[
                    {
                        "action": "replace_invalid_with_missing",
                        "parameters": {
                            "column": column,
                            "row_indices": invalid_indices
                        }
                    },
                    {
                        "action": "remove_rows",
                        "parameters": {
                            "row_indices": invalid_indices
                        }
                    },
                    {
                        "action": "keep",
                        "parameters": {"column": column}
                    }
                ]
            )

        # ---------------------------
        # DOMAIN RANGE VIOLATIONS
        # ---------------------------

        minimum = rules.get("min")
        maximum = rules.get("max")

        if expected_type in ["integer", "float"] and (
            minimum is not None or maximum is not None
        ):

            violations = []

            for index, value in enumerate(values, start=1):

                if is_missing(value):
                    continue

                if not validate_type(value, expected_type):
                    continue

                number = float(value)

                if (
                    minimum is not None and number < minimum
                ) or (
                    maximum is not None and number > maximum
                ):
                    violations.append(index)

            if violations:

                add(
                    "range_violation",
                    f"{column} contains values outside configured limits.",
                    column=column,
                    row_indices=violations,
                    count=len(violations),
                    suggested_action="review_values",
                    parameters={
                        "column": column,
                        "row_indices": violations
                    },
                    alternatives=[
                        {
                            "action": "set_missing",
                            "parameters": {
                                "column": column,
                                "row_indices": violations
                            }
                        },
                        {
                            "action": "remove_rows",
                            "parameters": {
                                "row_indices": violations
                            }
                        },
                        {
                            "action": "keep",
                            "parameters": {"column": column}
                        }
                    ]
                )

        # ---------------------------
        # STATISTICAL OUTLIERS
        # ---------------------------

        column_profile = profiling_report.get(
            "columns", {}
        ).get(column, {})

        anomaly_map = {}

        for method, result in column_profile.get(
            "anomalies", {}
        ).items():

            for item in result.get("items", []):

                index = item["row_index"]

                if index not in anomaly_map:
                    anomaly_map[index] = {
                        "row_index": index,
                        "value": item["value"],
                        "detectors": []
                    }

                anomaly_map[index]["detectors"].append(method)

        if anomaly_map:

            indices = sorted(anomaly_map)

            iqr = column_profile.get(
                "anomalies", {}
            ).get("iqr", {})

            alternatives = [
                {
                    "action": "keep",
                    "parameters": {"column": column}
                },
                {
                    "action": "remove_rows",
                    "parameters": {"row_indices": indices}
                }
            ]

            if iqr.get("status") == "completed":
                alternatives.append({
                    "action": "cap_values",
                    "parameters": {
                        "column": column,
                        "row_indices": indices,
                        "lower": iqr["lower_bound"],
                        "upper": iqr["upper_bound"]
                    }
                })

            add(
                "statistical_outlier",
                f"{column} contains statistically unusual values.",
                column=column,
                row_indices=indices,
                findings=[
                    anomaly_map[index] for index in indices
                ],
                count=len(indices),
                suggested_action="review_outliers",
                parameters={
                    "column": column,
                    "row_indices": indices
                },
                alternatives=alternatives
            )

    # ---------------------------
    # DUPLICATE DETECTION
    # ---------------------------

    if duplicate_keys:

        seen = set()
        duplicate_indices = []

        for index, row in enumerate(rows, start=1):

            key_values = []

            for column in duplicate_keys:

                value = row.get(column)

                if is_missing(value):
                    key_values = None
                    break

                key_values.append(
                    str(value).strip().casefold()
                )

            if key_values is None:
                continue

            key = tuple(key_values)

            if key in seen:
                duplicate_indices.append(index)
            else:
                seen.add(key)

        if duplicate_indices:

            add(
                "duplicate_records",
                "Duplicate records were detected.",
                row_indices=duplicate_indices,
                count=len(duplicate_indices),
                suggested_action="remove_rows",
                parameters={
                    "row_indices": duplicate_indices
                },
                alternatives=[
                    {
                        "action": "remove_rows",
                        "parameters": {
                            "row_indices": duplicate_indices
                        }
                    },
                    {
                        "action": "keep",
                        "parameters": {
                            "row_indices": duplicate_indices
                        }
                    }
                ]
            )

    return recommendations
