from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Receipt


class ReceiptRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: str, receipt_id: str) -> Receipt | None:
        return self.db.scalar(
            select(Receipt).where(Receipt.id == receipt_id, Receipt.user_id == user_id)
        )

    def list_for_transaction(self, user_id: str, transaction_id: str) -> list[Receipt]:
        return list(
            self.db.scalars(
                select(Receipt)
                .where(Receipt.user_id == user_id, Receipt.transaction_id == transaction_id)
                .order_by(Receipt.created_at.desc())
            ).all()
        )

    def create(self, receipt: Receipt) -> Receipt:
        self.db.add(receipt)
        self.db.flush()
        return receipt

    def delete(self, receipt: Receipt) -> None:
        self.db.delete(receipt)
        self.db.flush()
