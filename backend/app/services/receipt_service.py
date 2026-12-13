import os
import re
import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.adapters.storage import get_storage_adapter
from app.core.config import get_settings
from app.db.models import Receipt
from app.repositories.receipt_repo import ReceiptRepository
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.receipt import PresignedUploadResponse, ReceiptResponse

ALLOWED_MIME_EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}


def _sanitize_display_filename(filename: str | None) -> str:
    base = os.path.basename(filename or "receipt")
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base).strip("._")
    return (cleaned or "receipt")[:120]


def _matches_magic_bytes(content: bytes, mime_type: str) -> bool:
    if mime_type == "image/jpeg":
        return content.startswith(b"\xff\xd8\xff")
    if mime_type == "image/png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if mime_type == "image/webp":
        return len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    if mime_type == "application/pdf":
        return content.startswith(b"%PDF-")
    return False


class ReceiptService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ReceiptRepository(db)
        self.tx_repo = TransactionRepository(db)
        self.settings = get_settings()

    def _to_response(self, receipt: Receipt) -> ReceiptResponse:
        presigned = None
        if receipt.storage_backend == "s3" and self.settings.storage_backend == "s3":
            presigned = get_storage_adapter().generate_presigned_download_url(
                receipt.storage_key, receipt.original_filename
            )
        return ReceiptResponse(
            id=receipt.id,
            transaction_id=receipt.transaction_id,
            original_filename=receipt.original_filename,
            storage_backend=receipt.storage_backend,
            mime_type=receipt.mime_type,
            file_size_bytes=receipt.file_size_bytes,
            download_url=f"{self.settings.api_v1_prefix}/receipts/{receipt.id}/download",
            presigned_url=presigned,
            created_at=receipt.created_at,
        )

    async def upload_receipt(
        self, user_id: str, transaction_id: str, file: UploadFile
    ) -> ReceiptResponse:
        tx = self.tx_repo.get_by_id(user_id, transaction_id)
        if not tx:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found.",
            )
        mime_type = (file.content_type or "").lower()
        if mime_type not in ALLOWED_MIME_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported receipt format. Allowed: JPEG, PNG, WEBP, PDF.",
            )

        content = await file.read()
        if len(content) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty.",
            )
        if len(content) > self.settings.max_receipt_size_bytes:
            max_mb = self.settings.max_receipt_size_bytes // (1024 * 1024)
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Receipt exceeds maximum allowed size of {max_mb} MB.",
            )
        if not _matches_magic_bytes(content, mime_type):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File content does not match declared MIME type.",
            )

        ext = ALLOWED_MIME_EXTENSIONS[mime_type]
        storage_key = f"{user_id}/{transaction_id}/{uuid.uuid4().hex}{ext}"
        safe_name = _sanitize_display_filename(file.filename)

        adapter = get_storage_adapter()
        adapter.save_bytes(storage_key, content, mime_type)

        receipt = Receipt(
            user_id=user_id,
            transaction_id=transaction_id,
            original_filename=safe_name,
            storage_key=storage_key,
            storage_backend=self.settings.storage_backend,
            mime_type=mime_type,
            file_size_bytes=len(content),
        )
        self.repo.create(receipt)
        self.db.commit()
        self.db.refresh(receipt)
        return self._to_response(receipt)

    def list_for_transaction(self, user_id: str, transaction_id: str) -> list[ReceiptResponse]:
        tx = self.tx_repo.get_by_id(user_id, transaction_id)
        if not tx:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found.",
            )
        receipts = self.repo.list_for_transaction(user_id, transaction_id)
        return [self._to_response(r) for r in receipts]

    def get_receipt_content(self, user_id: str, receipt_id: str) -> tuple[Receipt, bytes]:
        receipt = self.repo.get_by_id(user_id, receipt_id)
        if not receipt:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Receipt not found.",
            )
        adapter = get_storage_adapter()
        try:
            data = adapter.read_bytes(receipt.storage_key)
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Receipt file object is missing in storage.",
            ) from exc
        return receipt, data

    def create_presigned_upload(
        self, user_id: str, transaction_id: str, mime_type: str
    ) -> PresignedUploadResponse:
        tx = self.tx_repo.get_by_id(user_id, transaction_id)
        if not tx:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found.",
            )
        if mime_type not in ALLOWED_MIME_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported MIME type.",
            )
        if self.settings.storage_backend != "s3":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Presigned S3 upload URLs are only available when STORAGE_BACKEND=s3.",
            )
        ext = ALLOWED_MIME_EXTENSIONS[mime_type]
        storage_key = f"{user_id}/{transaction_id}/{uuid.uuid4().hex}{ext}"
        url = get_storage_adapter().generate_presigned_upload_url(storage_key, mime_type)
        assert url is not None
        return PresignedUploadResponse(
            storage_key=storage_key,
            upload_url=url,
            expires_in_seconds=self.settings.s3_presigned_expire_seconds,
        )

    def delete_receipt(self, user_id: str, receipt_id: str) -> None:
        receipt = self.repo.get_by_id(user_id, receipt_id)
        if not receipt:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Receipt not found.",
            )
        storage_key = receipt.storage_key
        self.repo.delete(receipt)
        self.db.commit()
        try:
            get_storage_adapter().delete(storage_key)
        except Exception:
            pass
