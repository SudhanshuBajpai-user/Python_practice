
import csv
import json
from pathlib import Path
from openpyxl import load_workbook


# --------------------------------
# HEADER VALIDATION
# --------------------------------

def normalize_headers(headers):

    if not headers:
        raise ValueError("Dataset has no headers")

    cleaned = []

    for header in headers:

        if header is None or str(header).strip() == "":
            raise ValueError("Empty column name detected")

        cleaned.append(str(header).strip())

    normalized = [name.casefold() for name in cleaned]

    if len(normalized) != len(set(normalized)):
        raise ValueError("Duplicate column names detected")

    return cleaned


# --------------------------------
# CSV READER
# --------------------------------

def read_csv_rows(path):

    with open(path, "r", newline="", encoding="utf-8-sig") as file:

        reader = csv.DictReader(file)

        headers = normalize_headers(reader.fieldnames)
        reader.fieldnames = headers

        for row in reader:

            if None in row:
                raise ValueError(
                    f"Extra values detected in CSV row {reader.line_num}"
                )

            yield row


# --------------------------------
# JSON READER
# --------------------------------

def read_json_rows(path):

    with open(path, "r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list):
        raise ValueError(
            "JSON must contain a list of records"
        )

    for index, record in enumerate(records, start=1):

        if not isinstance(record, dict):
            raise ValueError(
                f"JSON record {index} must be an object"
            )

        yield record


# --------------------------------
# EXCEL READER
# --------------------------------

def read_excel_rows(path, sheet_name=None):

    workbook = load_workbook(
        filename=path,
        read_only=True,
        data_only=True
    )

    try:

        if sheet_name is not None:

            if sheet_name not in workbook.sheetnames:
                raise ValueError(
                    f"Sheet '{sheet_name}' not found"
                )

            worksheet = workbook[sheet_name]

        else:
            worksheet = workbook.active

        rows = worksheet.iter_rows(values_only=True)

        headers = normalize_headers(next(rows, None))

        for row in rows:

            # Skip completely empty Excel rows
            if all(
                value is None or str(value).strip() == ""
                for value in row
            ):
                continue

            if len(row) > len(headers):
                extra_values = row[len(headers):]

                if any(value is not None for value in extra_values):
                    raise ValueError(
                        "Extra values detected in Excel row"
                    )

            record = {
                header: row[index] if index < len(row) else None
                for index, header in enumerate(headers)
            }

            yield record

    finally:
        workbook.close()


# --------------------------------
# UNIFIED DATA READER
# --------------------------------

def read_rows(path, sheet_name=None):

    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(path)

    extension = path.suffix.lower()

    if extension == ".csv":
        return read_csv_rows(path)

    elif extension == ".json":
        return read_json_rows(path)

    elif extension == ".xlsx":
        return read_excel_rows(path, sheet_name)

    else:
        raise ValueError(
            f"Unsupported file format: {extension}"
        )

if __name__ == "__main__":

    clean = read_rows(
        "/home/sudhanshu_bajpai/projects/Python_practice/data/students.csv"
    )

    for cl in clean:
        print(cl)