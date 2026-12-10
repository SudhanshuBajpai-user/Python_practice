
import json
import shutil
import zipfile

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from backend.app.core.config import (
    UPLOAD_DIR,
    MAX_UPLOAD_SIZE_BYTES,
    ALLOWED_UPLOAD_EXTENSIONS,
    UPLOAD_CHUNK_SIZE,
)


class UploadError(Exception):

    def __init__(self, message, status_code=400):
        self.message = message
        self.status_code = status_code

        super().__init__(message)


def validate_filename(filename):

    # Never use the supplied filename as a storage path.
    filename = (filename or "").replace("\\", "/")
    filename = filename.rsplit("/", 1)[-1].strip()

    filename = "".join(
        character
        for character in filename
        if character.isprintable()
    )

    if not filename or filename in {".", ".."}:
        raise UploadError("Invalid filename.", 400)

    if len(filename) > 255:
        raise UploadError("Filename is too long.", 400)

    return filename


def validate_xlsx(path):

    try:
        with zipfile.ZipFile(path) as archive:

            names = set(archive.namelist())

            required_files = {
                "[Content_Types].xml",
                "xl/workbook.xml"
            }

            if not required_files.issubset(names):
                raise UploadError(
                    "Invalid XLSX workbook structure.",
                    400
                )

    except zipfile.BadZipFile as exc:
        raise UploadError(
            "The uploaded file is not a valid XLSX workbook.",
            400
        ) from exc


async def store_upload(upload: UploadFile):

    original_filename = validate_filename(
        upload.filename
    )

    extension = Path(original_filename).suffix.lower()

    if extension not in ALLOWED_UPLOAD_EXTENSIONS:
        raise UploadError(
            "Unsupported file format. Upload CSV, XLSX or JSON.",
            415
        )

    # Generate a unique identifier.
    upload_id = str(uuid4())

    # One directory per upload.
    upload_directory = UPLOAD_DIR / upload_id

    temporary_path = upload_directory / ".upload.part"

    stored_filename = f"source{extension}"
    stored_path = upload_directory / stored_filename

    metadata_temp = upload_directory / ".metadata.part"
    metadata_path = upload_directory / "metadata.json"

    file_size = 0

    try:

        UPLOAD_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        upload_directory.mkdir(
            exist_ok=False
        )

        # Read and store the file incrementally.
        with temporary_path.open("xb") as destination:

            while True:

                chunk = await upload.read(
                    UPLOAD_CHUNK_SIZE
                )

                if not chunk:
                    break

                file_size += len(chunk)

                if file_size > MAX_UPLOAD_SIZE_BYTES:
                    raise UploadError(
                        "File exceeds the 25 MB upload limit.",
                        413
                    )

                destination.write(chunk)

        if file_size == 0:
            raise UploadError(
                "Empty files cannot be uploaded.",
                400
            )

        # Check that XLSX files have a valid workbook container.
        if extension == ".xlsx":
            validate_xlsx(temporary_path)

        # Finalize the source file.
        temporary_path.replace(stored_path)

        uploaded_at = datetime.now(timezone.utc)

        metadata = {
            "upload_id": upload_id,
            "original_filename": original_filename,
            "extension": extension,
            "content_type": upload.content_type,
            "size_bytes": file_size,
            "stored_filename": stored_filename,
            "status": "uploaded",
            "uploaded_at": uploaded_at.isoformat()
        }

        # Write metadata using a temporary file.
        with metadata_temp.open(
            "x",
            encoding="utf-8"
        ) as metadata_file:

            json.dump(
                metadata,
                metadata_file,
                indent=4,
                ensure_ascii=False
            )

        metadata_temp.replace(metadata_path)

        # Return only the information needed by the API.
        return {
            "upload_id": upload_id,
            "filename": original_filename,
            "file_type": extension.lstrip("."),
            "size_bytes": file_size,
            "status": "uploaded",
            "uploaded_at": uploaded_at
        }

    except UploadError:

        shutil.rmtree(
            upload_directory,
            ignore_errors=True
        )

        raise

    except OSError as exc:

        shutil.rmtree(
            upload_directory,
            ignore_errors=True
        )

        raise UploadError(
            "Unable to store the uploaded file. Check storage permissions.",
            500
        ) from exc

    except BaseException:

        # Also clean partial files if an unexpected interruption occurs.
        shutil.rmtree(
            upload_directory,
            ignore_errors=True
        )

        raise
