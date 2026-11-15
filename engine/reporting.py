
import csv
import json

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from openpyxl import Workbook


# --------------------------------
# 1. BUILD QUALITY REPORT
# --------------------------------

def build_quality_report(
    total_records,
    valid_records,
    invalid_records,
    duplicate_statistics=None,
    profiling_report=None,
    recommendations=None,
    transformation_log=None
):

    duplicate_statistics = duplicate_statistics or {}

    return {
        "report_version": "1.0",

        "summary": {
            "total_records": total_records,
            "valid_records": valid_records,
            "invalid_records": invalid_records,
            "duplicate_records": duplicate_statistics.get(
                "duplicate_count", 0
            )
        },

        "duplicate_statistics": duplicate_statistics,
        "profiling": profiling_report or {},
        "recommendations": recommendations or [],
        "transformation_log": transformation_log or []
    }


# --------------------------------
# 2. SAVE JSON REPORT
# --------------------------------

def save_json_report(report, path):

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False, default=str)

    return path


# --------------------------------
# 3. EXTRACT COLUMN HEADERS
# --------------------------------

def get_headers(rows):

    headers = []
    seen = set()

    for row in rows:
        for column in row:

            if column not in seen:
                seen.add(column)
                headers.append(column)

    return headers


# --------------------------------
# 4. EXPORT DATASET
# --------------------------------

def export_dataset(rows, path):

    rows = [dict(row) for row in rows]

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    extension = path.suffix.lower()

    if extension == ".json":

        with open(path, "w", encoding="utf-8") as file:
            json.dump(rows, file, indent=4, ensure_ascii=False, default=str)

    elif extension == ".csv":

        headers = get_headers(rows)

        if not headers:
            raise ValueError("Dataset has no headers")

        with open(path, "w", newline="", encoding="utf-8-sig") as file:

            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()

            for row in rows:
                writer.writerow(row)

    elif extension == ".xlsx":

        headers = get_headers(rows)

        if not headers:
            raise ValueError("Dataset has no headers")

        workbook = Workbook(write_only=True)
        worksheet = workbook.create_sheet("Cleaned Data")

        worksheet.append(headers)

        for row in rows:
            worksheet.append([
                row.get(column) for column in headers
            ])

        workbook.save(path)

    else:
        raise ValueError("Supported formats: CSV, JSON, XLSX")

    return path


# --------------------------------
# 5. EXPORT COMPLETE RESULTS
# --------------------------------

def export_results(
    rows,
    report,
    output_dir="exports",
    dataset_format="csv"
):

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    extension = dataset_format.lower().lstrip(".")

    if extension not in ["csv", "json", "xlsx"]:
        raise ValueError("Unsupported export format")

    dataset_path = export_dataset(
        rows,
        output_dir / f"cleaned_dataset.{extension}"
    )

    report_path = save_json_report(
        report,
        output_dir / "quality_report.json"
    )

    archive_path = output_dir / "analysis_export.zip"

    with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:

        archive.write(dataset_path, dataset_path.name)
        archive.write(report_path, report_path.name)

    return {
        "dataset": str(dataset_path),
        "report": str(report_path),
        "archive": str(archive_path)
    }
