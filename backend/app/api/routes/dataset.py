import shutil
import uuid
from pathlib import Path
from fastapi import APIRouter, File, UploadFile

from backend.app.schemas.dataset import (
    DatasetMetadataRequest,
    DatasetMetadataResponse
)

router = APIRouter()
UPLOAD_DIR = Path("backend/storage/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.post(
    "/api/v1/datasets/metadata",
    response_model=DatasetMetadataResponse
)
async def recieve_dataset_metadata(metadata: DatasetMetadataRequest):
    return {
        "message": "Dataset metadata received successfully",
        "dataset_name": metadata.dataset_name,
        "description": metadata.description
    }


@router.post("/api/v1/uploads")
async def upload_file(file: UploadFile = File(...)):

    upload_id = str(uuid.uuid4())

    extension = Path(file.filename).suffix
    stored_filename = f"{upload_id}{extension}"

    file_path = UPLOAD_DIR / stored_filename

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return {
        "upload_id": upload_id,
        "filename": file.filename,
        "stored_filename": stored_filename,
        "message": "File uploaded successfully"
    }