
import json

from pipeline.analyzer import DataAnalyzer


def main():

    analyzer = DataAnalyzer(
        config_path="config/schema.json",
        batch_size=3
    )

    result = analyzer.analyze(
        file_path="data/students.csv"
    )

    # Save unified JSON output
    with open(
        "exports/unified_analysis.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            result,
            file,
            indent=4,
            ensure_ascii=False,
            default=str
        )

    print("\n========== ANALYSIS COMPLETE ==========")

    print("Dataset:", result["dataset"]["filename"])

    print(
        "Total records:",
        result["dataset"]["total_records"]
    )

    print(
        "Valid records:",
        result["validation"]["valid_count"]
    )

    print(
        "Invalid records:",
        result["validation"]["invalid_count"]
    )

    print(
        "Duplicate records:",
        result["duplicates"]["duplicate_count"]
    )

    print(
        "Recommendations:",
        len(result["recommendations"])
    )

    print("\nUnified report saved successfully.")


if __name__ == "__main__":
    main()
