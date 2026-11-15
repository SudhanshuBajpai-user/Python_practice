
import math
import numpy as np


class NumericProfiler:

    def __init__(
        self,
        schema,
        iqr_multiplier=1.5,
        zscore_threshold=3.0,
        modified_zscore_threshold=3.5
    ):

        self.numeric_columns = {
            column: rules["type"]
            for column, rules in schema.items()
            if rules.get("type") in ["integer", "float"]
        }

        self.iqr_multiplier = iqr_multiplier
        self.zscore_threshold = zscore_threshold
        self.modified_zscore_threshold = modified_zscore_threshold

        self.total_records = 0

        self.columns = {
            column: {
                "values": [],
                "missing": [],
                "invalid": []
            }
            for column in self.numeric_columns
        }

    def update(self, batch):

        for row in batch:

            self.total_records += 1
            row_index = self.total_records

            for column, expected_type in self.numeric_columns.items():

                value = row.get(column)

                if value is None or (
                    isinstance(value, str) and value.strip() == ""
                ):
                    self.columns[column]["missing"].append(row_index)
                    continue

                if isinstance(value, bool):
                    self.columns[column]["invalid"].append(row_index)
                    continue

                try:
                    number = float(value)

                    if not math.isfinite(number):
                        raise ValueError

                    if expected_type == "integer" and not number.is_integer():
                        raise ValueError

                except (ValueError, TypeError, OverflowError):
                    self.columns[column]["invalid"].append(row_index)
                    continue

                self.columns[column]["values"].append({
                    "row_index": row_index,
                    "value": number
                })

    
    def _iqr(self, observations):

        # Extract numerical values from observations
        numbers = np.array(
            [item["value"] for item in observations],
            dtype=float
        )

        if len(numbers) < 4:
            return {
                "status": "insufficient_data",
                "count": 0,
                "items": []
            }

        # Calculate quartiles
        q1, q3 = np.percentile(numbers, [25, 75])

        iqr = q3 - q1

        lower = q1 - self.iqr_multiplier * iqr
        upper = q3 + self.iqr_multiplier * iqr

        # Identify outliers
        items = []

        for index, item in enumerate(observations):

            value = item["value"]

            if value < lower or value > upper:

                items.append({
                    "row_index": item["row_index"],
                    "value": value
                })

        return {
            "status": "completed",
            "q1": float(q1),
            "q3": float(q3),
            "iqr": float(iqr),
            "lower_bound": float(lower),
            "upper_bound": float(upper),
            "count": len(items),
            "items": items
        }


    def _zscore(self, values):

        numbers = np.array(
            [item["value"] for item in values],
            dtype=float
        )

        if len(numbers) < 3:
            return {
                "status": "insufficient_data",
                "count": 0,
                "items": []
            }

        mean = np.mean(numbers)
        std = np.std(numbers)

        if std == 0:
            return {
                "status": "zero_variance",
                "count": 0,
                "items": []
            }

        scores = np.abs((numbers - mean) / std)

        items = []

        for index, score in enumerate(scores):

            if score > self.zscore_threshold:
                items.append({
                    "row_index": values[index]["row_index"],
                    "value": float(numbers[index]),
                    "score": float(score)
                })

        return {
            "status": "completed",
            "mean": float(mean),
            "std": float(std),
            "threshold": self.zscore_threshold,
            "count": len(items),
            "items": items
        }

    def _modified_zscore(self, values):

        numbers = np.array(
            [item["value"] for item in values],
            dtype=float
        )

        if len(numbers) < 3:
            return {
                "status": "insufficient_data",
                "count": 0,
                "items": []
            }

        median = np.median(numbers)
        mad = np.median(np.abs(numbers - median))

        if mad == 0:
            return {
                "status": "zero_mad",
                "count": 0,
                "items": []
            }

        scores = 0.6745 * np.abs(numbers - median) / mad

        items = []

        for index, score in enumerate(scores):

            if score > self.modified_zscore_threshold:
                items.append({
                    "row_index": values[index]["row_index"],
                    "value": float(numbers[index]),
                    "score": float(score)
                })

        return {
            "status": "completed",
            "median": float(median),
            "mad": float(mad),
            "threshold": self.modified_zscore_threshold,
            "count": len(items),
            "items": items
        }

    def report(self):

        report = {
            "total_records": self.total_records,
            "columns": {}
        }

        for column, state in self.columns.items():

            observations = state["values"]

            numbers = np.array(
                [item["value"] for item in observations],
                dtype=float
            )

            statistics = {}

            if len(numbers):

                q1, q3 = np.percentile(numbers, [25, 75])

                statistics = {
                    "mean": float(np.mean(numbers)),
                    "median": float(np.median(numbers)),
                    "std": float(np.std(numbers)),
                    "min": float(np.min(numbers)),
                    "max": float(np.max(numbers)),
                    "q1": float(q1),
                    "q3": float(q3)
                }

            report["columns"][column] = {
                "count": len(numbers),
                "missing_count": len(state["missing"]),
                "invalid_count": len(state["invalid"]),
                "missing_row_indices": state["missing"],
                "invalid_row_indices": state["invalid"],
                "statistics": statistics,
                "anomalies": {
                    "iqr": self._iqr(observations),
                    "zscore": self._zscore(observations),
                    "modified_zscore": self._modified_zscore(observations)
                }
            }

        return report
