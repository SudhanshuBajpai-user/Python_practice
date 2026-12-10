from itertools import islice
from pathlib import Path

from ETL_processing.engine.ingestion import read_rows


def preview_dataset(file_path: str, limit: int = 5):

    rows = read_rows(Path(file_path))

    preview = list(islice(rows, limit))

    columns = list(preview[0].keys()) if preview else []

    return {
        "columns": columns,
        "total_columns": len(columns),
        "preview": preview
    }