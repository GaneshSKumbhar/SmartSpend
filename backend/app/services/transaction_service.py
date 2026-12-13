import math
from datetime import date
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.adapters.metrics import get_metrics_adapter
from app.db.models import Transaction, User
from app.repositories.category_repo import CategoryRepository
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.common import PaginatedResponse
from app.schemas.transaction import (
    ReceiptSummary,
    TransactionCreate,
    TransactionResponse,
    TransactionUpdate,
)
from app.services.budget_service import BudgetService


def transaction_to_response(tx: Transaction) -> TransactionResponse:
    return TransactionResponse(
        id=tx.id,
        user_id=tx.user_id,
        category_id=tx.category_id,
        category_name=tx.category.name if tx.category else "Unknown",
        category_color=tx.category.color if tx.category else "#64748b",
        recurring_transaction_id=tx.recurring_transaction_id,
        title=tx.title,
        amount=Decimal(str(tx.amount)).quantize(Decimal("0.01")),
        type=tx.type,  # type: ignore[arg-type]
        transaction_date=tx.transaction_date,
        payment_method=tx.payment_method,
        notes=tx.notes,
        receipts=[ReceiptSummary.model_validate(r) for r in (tx.receipts or [])],
        created_at=tx.created_at,
        updated_at=tx.updated_at,
    )


class TransactionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = TransactionRepository(db)
        self.cat_repo = CategoryRepository(db)
        self.budget_service = BudgetService(db)

    def _validate_category(self, user_id: str, category_id: str, expected_type: str) -> None:
        category = self.cat_repo.get_accessible_by_id(user_id, category_id)
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found.",
            )
        if category.type != expected_type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Selected category '{category.name}' is for {category.type}, not {expected_type}.",
            )

    def list_transactions(
        self,
        user_id: str,
        *,
        search: str | None = None,
        tx_type: str | None = None,
        category_id: str | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        sort_by: str = "transaction_date",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[TransactionResponse]:
        if start_date and end_date and start_date > end_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="start_date cannot be after end_date.",
            )
        items, total = self.repo.list_filtered(
            user_id,
            search=search,
            tx_type=tx_type,
            category_id=category_id,
            start_date=start_date,
            end_date=end_date,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
        return PaginatedResponse[TransactionResponse](
            items=[transaction_to_response(tx) for tx in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_transaction(self, user_id: str, transaction_id: str) -> TransactionResponse:
        tx = self.repo.get_by_id(user_id, transaction_id)
        if not tx:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found.",
            )
        return transaction_to_response(tx)

    def create_transaction(self, user: User, payload: TransactionCreate) -> TransactionResponse:
        self._validate_category(user.id, payload.category_id, payload.type)
        tx = Transaction(
            user_id=user.id,
            category_id=payload.category_id,
            title=payload.title,
            amount=payload.amount,
            type=payload.type,
            transaction_date=payload.transaction_date,
            payment_method=payload.payment_method,
            notes=payload.notes,
        )
        self.repo.create(tx)
        self.db.flush()

        if tx.type == "expense":
            self.budget_service.evaluate_budgets_for_month(
                user, date(tx.transaction_date.year, tx.transaction_date.month, 1)
            )
        self.db.commit()
        get_metrics_adapter().record_count("TransactionsCreated")
        loaded = self.repo.get_by_id(user.id, tx.id)
        assert loaded is not None
        return transaction_to_response(loaded)

    def update_transaction(
        self, user: User, transaction_id: str, payload: TransactionUpdate
    ) -> TransactionResponse:
        tx = self.repo.get_by_id(user.id, transaction_id)
        if not tx:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found.",
            )
        old_month = date(tx.transaction_date.year, tx.transaction_date.month, 1)

        new_type = payload.type if payload.type is not None else tx.type
        new_category_id = payload.category_id if payload.category_id is not None else tx.category_id
        self._validate_category(user.id, new_category_id, new_type)

        if payload.title is not None:
            tx.title = payload.title
        if payload.amount is not None:
            tx.amount = payload.amount
        tx.type = new_type
        tx.category_id = new_category_id
        if payload.transaction_date is not None:
            tx.transaction_date = payload.transaction_date
        if payload.payment_method is not None:
            tx.payment_method = payload.payment_method
        if payload.notes is not None:
            tx.notes = payload.notes

        self.db.flush()
        new_month = date(tx.transaction_date.year, tx.transaction_date.month, 1)
        self.budget_service.evaluate_budgets_for_month(user, old_month)
        if new_month != old_month:
            self.budget_service.evaluate_budgets_for_month(user, new_month)

        self.db.commit()
        loaded = self.repo.get_by_id(user.id, tx.id)
        assert loaded is not None
        return transaction_to_response(loaded)

    def delete_transaction(self, user_id: str, transaction_id: str) -> None:
        tx = self.repo.get_by_id(user_id, transaction_id)
        if not tx:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found.",
            )
        self.repo.delete(tx)
        self.db.commit()
