from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import User
from app.db.session import get_db
from app.schemas.common import MessageResponse
from app.schemas.receipt import PresignedUploadResponse, ReceiptResponse
from app.services.receipt_service import ReceiptService

router = APIRouter(tags=["Receipts"])


@router.post(
    "/transactions/{transaction_id}/receipts",
    response_model=ReceiptResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_receipt(
    transaction_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return await ReceiptService(db).upload_receipt(current_user.id, transaction_id, file)


@router.get(
    "/transactions/{transaction_id}/receipts",
    response_model=list[ReceiptResponse],
)
def list_receipts(
    transaction_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ReceiptService(db).list_for_transaction(current_user.id, transaction_id)


@router.post(
    "/transactions/{transaction_id}/receipts/presign",
    response_model=PresignedUploadResponse,
)
def create_presigned_upload(
    transaction_id: str,
    mime_type: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return ReceiptService(db).create_presigned_upload(current_user.id, transaction_id, mime_type)


@router.get("/receipts/{receipt_id}/download")
def download_receipt(
    receipt_id: str,
    inline: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    receipt, data = ReceiptService(db).get_receipt_content(current_user.id, receipt_id)
    disposition = "inline" if inline else "attachment"
    return Response(
        content=data,
        media_type=receipt.mime_type,
        headers={
            "Content-Disposition": f'{disposition}; filename="{receipt.original_filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.delete("/receipts/{receipt_id}", response_model=MessageResponse)
def delete_receipt(
    receipt_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ReceiptService(db).delete_receipt(current_user.id, receipt_id)
    return MessageResponse(message="Receipt deleted successfully.")
