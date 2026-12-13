from calendar import monthrange
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models import RecurringExecution, RecurringTransaction, Transaction, User
from app.repositories.category_repo import CategoryRepository
from app.repositories.recurring_repo import RecurringRepository
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.recurring import (
    RecurringCreate,
    RecurringProcessResponse,
    RecurringResponse,
    RecurringUpdate,
)
from app.services.budget_service import BudgetService
from app.services.notification_service import NotificationService


def advance_occurrence_date(current: date, frequency: str) -> date:
    if frequency == "weekly":
        return current + timedelta(days=7)
    if frequency == "monthly":
        next_month = current.month + 1
        next_year = current.year
        if next_month == 13:
            next_month = 1
            next_year += 1
        last_day = monthrange(next_year, next_month)[1]
        return date(next_year, next_month, min(current.day, last_day))
    if frequency == "yearly":
        next_year = current.year + 1
        last_day = monthrange(next_year, current.month)[1]
        return date(next_year, current.month, min(current.day, last_day))
    raise ValueError(f"Unsupported frequency: {frequency}")


def _to_response(item: RecurringTransaction) -> RecurringResponse:
    return RecurringResponse(
        id=item.id,
        user_id=item.user_id,
        category_id=item.category_id,
        category_name=item.category.name if item.category else "Unknown",
        category_color=item.category.color if item.category else "#64748b",
        title=item.title,
        amount=Decimal(str(item.amount)).quantize(Decimal("0.01")),
        type=item.type,  # type: ignore[arg-type]
        frequency=item.frequency,  # type: ignore[arg-type]
        start_date=item.start_date,
        end_date=item.end_date,
        next_run_date=item.next_run_date,
        last_run_at=item.last_run_at,
        payment_method=item.payment_method,
        description=item.description,
        status=item.status,  # type: ignore[arg-type]
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


class RecurringService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = RecurringRepository(db)
        self.cat_repo = CategoryRepository(db)
        self.tx_repo = TransactionRepository(db)
        self.budget_service = BudgetService(db)
        self.notifier = NotificationService(db)

    def list_recurring(self, user_id: str) -> list[RecurringResponse]:
        items = self.repo.list_for_user(user_id)
        return [_to_response(item) for item in items]

    def create_recurring(self, user_id: str, payload: RecurringCreate) -> RecurringResponse:
        cat = self.cat_repo.get_accessible_by_id(user_id, payload.category_id)
        if not cat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found.",
            )
        if cat.type != payload.type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Category '{cat.name}' is for {cat.type}, not {payload.type}.",
            )
        rec = RecurringTransaction(
            user_id=user_id,
            category_id=payload.category_id,
            title=payload.title,
            amount=payload.amount,
            type=payload.type,
            frequency=payload.frequency,
            start_date=payload.start_date,
            end_date=payload.end_date,
            next_run_date=payload.start_date,
            payment_method=payload.payment_method,
            description=payload.description,
            status="active",
        )
        self.repo.create(rec)
        self.db.commit()
        loaded = self.repo.get_by_id(user_id, rec.id)
        assert loaded is not None
        return _to_response(loaded)

    def update_recurring(
        self, user_id: str, recurring_id: str, payload: RecurringUpdate
    ) -> RecurringResponse:
        rec = self.repo.get_by_id(user_id, recurring_id)
        if not rec:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Recurring transaction not found.",
            )
        if payload.category_id is not None:
            cat = self.cat_repo.get_accessible_by_id(user_id, payload.category_id)
            if not cat or cat.type != rec.type:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid category for this recurring transaction.",
                )
            rec.category_id = payload.category_id
        if payload.title is not None:
            rec.title = payload.title
        if payload.amount is not None:
            rec.amount = payload.amount
        if payload.frequency is not None:
            rec.frequency = payload.frequency
        if payload.end_date is not None:
            if payload.end_date < rec.start_date:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="end_date cannot be earlier than start_date.",
                )
            rec.end_date = payload.end_date
        if payload.payment_method is not None:
            rec.payment_method = payload.payment_method
        if payload.description is not None:
            rec.description = payload.description

        self.db.commit()
        loaded = self.repo.get_by_id(user_id, rec.id)
        assert loaded is not None
        return _to_response(loaded)

    def set_status(self, user_id: str, recurring_id: str, new_status: str) -> RecurringResponse:
        rec = self.repo.get_by_id(user_id, recurring_id)
        if not rec:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Recurring transaction not found.",
            )
        if rec.status == "cancelled" and new_status == "active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cancelled recurring rules cannot be resumed; create a new rule instead.",
            )
        rec.status = new_status
        self.db.commit()
        loaded = self.repo.get_by_id(user_id, rec.id)
        assert loaded is not None
        return _to_response(loaded)

    def process_due(
        self,
        *,
        user: User | None = None,
        as_of_date: date | None = None,
    ) -> RecurringProcessResponse:
        if as_of_date is None:
            tz = ZoneInfo(user.timezone) if user else ZoneInfo("Asia/Kolkata")
            as_of_date = datetime.now(tz).date()

        due_rules = self.repo.list_due(as_of_date, user_id=user.id if user else None)
        generated_ids: list[str] = []
        now_utc = datetime.now(UTC)

        for rec in due_rules:
            owner = rec.user
            while rec.status == "active" and rec.next_run_date <= as_of_date:
                occ_date = rec.next_run_date
                if rec.end_date is not None and occ_date > rec.end_date:
                    rec.status = "cancelled"
                    break

                # Idempotency guard: never generate duplicate for same (recurring_id, occurrence_date)
                existing_exec = self.repo.get_execution(rec.id, occ_date)
                if existing_exec is None:
                    tx = Transaction(
                        user_id=rec.user_id,
                        category_id=rec.category_id,
                        recurring_transaction_id=rec.id,
                        title=rec.title,
                        amount=rec.amount,
                        type=rec.type,
                        transaction_date=occ_date,
                        payment_method=rec.payment_method,
                        notes=rec.description or f"Auto-generated ({rec.frequency} recurring)",
                    )
                    self.tx_repo.create(tx)
                    self.db.flush()

                    exec_row = RecurringExecution(
                        recurring_transaction_id=rec.id,
                        transaction_id=tx.id,
                        occurrence_date=occ_date,
                    )
                    self.repo.create_execution(exec_row)
                    generated_ids.append(tx.id)

                    if tx.type == "expense":
                        self.budget_service.evaluate_budgets_for_month(
                            owner, date(occ_date.year, occ_date.month, 1)
                        )
                    if owner.notify_recurring_reminders:
                        self.notifier.create_notification(
                            owner,
                            title=f"Recurring {rec.type.capitalize()} Recorded",
                            message=(
                                f"'{rec.title}' for {owner.default_currency} {rec.amount:.2f} "
                                f"was automatically recorded for {occ_date.isoformat()}."
                            ),
                            notification_type="recurring_reminder",
                            dedup_key=f"recurring:{rec.id}:{occ_date.isoformat()}",
                        )

                rec.last_run_at = now_utc
                next_date = advance_occurrence_date(occ_date, rec.frequency)
                rec.next_run_date = next_date
                if rec.end_date is not None and next_date > rec.end_date:
                    rec.status = "cancelled"
                    break

        self.db.commit()
        return RecurringProcessResponse(
            processed_count=len(generated_ids),
            generated_transaction_ids=generated_ids,
        )
