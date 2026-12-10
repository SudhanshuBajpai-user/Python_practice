import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]

DEFAULT_UPLOAD_DIR = (
    PROJECT_ROOT
    / "backend"
    / "storage"
    / "uploads"
)

UPLOAD_DIR = Path(
    os.environ.get(
        "DATASET_UPLOAD_DIR",
        str(DEFAULT_UPLOAD_DIR)
    )
).expanduser().resolve()


MAX_UPLOAD_SIZE_MB = int(
    os.environ.get("MAX_UPLOAD_SIZE_MB", "25")
)

if MAX_UPLOAD_SIZE_MB <= 0:
    raise ValueError("Upload size limit must be positive.")

MAX_UPLOAD_SIZE_BYTES = (
    MAX_UPLOAD_SIZE_MB * 1024 * 1024
)

ALLOWED_UPLOAD_EXTENSIONS = {
    ".csv",
    ".xlsx",
    ".json"
}

UPLOAD_CHUNK_SIZE = 1024 * 1024
