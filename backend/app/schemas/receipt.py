from datetime import datetime

from pydantic import BaseModel

from app.schemas.common import ORMBase


class ReceiptResponse(ORMBase):
    id: str
    transaction_id: str
    original_filename: str
    storage_backend: str
    mime_type: str
    file_size_bytes: int
    download_url: str
    presigned_url: str | None = None
    created_at: datetime


class PresignedUploadResponse(BaseModel):
    storage_key: str
    upload_url: str
    expires_in_seconds: int
