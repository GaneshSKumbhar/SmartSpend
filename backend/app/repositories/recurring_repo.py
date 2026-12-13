from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db.models import RecurringExecution, RecurringTransaction


class RecurringRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_user(self, user_id: str) -> list[RecurringTransaction]:
        return list(
            self.db.scalars(
                select(RecurringTransaction)
                .options(joinedload(RecurringTransaction.category))
                .where(RecurringTransaction.user_id == user_id)
                .order_by(
                    RecurringTransaction.status.asc(), RecurringTransaction.next_run_date.asc()
                )
            ).all()
        )

    def get_by_id(self, user_id: str, recurring_id: str) -> RecurringTransaction | None:
        return self.db.scalar(
            select(RecurringTransaction)
            .options(joinedload(RecurringTransaction.category))
            .where(
                RecurringTransaction.id == recurring_id,
                RecurringTransaction.user_id == user_id,
            )
        )

    def list_due(self, as_of_date: date, user_id: str | None = None) -> list[RecurringTransaction]:
        stmt = (
            select(RecurringTransaction)
            .options(
                joinedload(RecurringTransaction.user), joinedload(RecurringTransaction.category)
            )
            .where(
                RecurringTransaction.status == "active",
                RecurringTransaction.next_run_date <= as_of_date,
            )
        )
        if user_id:
            stmt = stmt.where(RecurringTransaction.user_id == user_id)
        return list(self.db.scalars(stmt).all())

    def get_execution(self, recurring_id: str, occurrence_date: date) -> RecurringExecution | None:
        return self.db.scalar(
            select(RecurringExecution).where(
                RecurringExecution.recurring_transaction_id == recurring_id,
                RecurringExecution.occurrence_date == occurrence_date,
            )
        )

    def create(self, recurring: RecurringTransaction) -> RecurringTransaction:
        self.db.add(recurring)
        self.db.flush()
        return recurring

    def create_execution(self, execution: RecurringExecution) -> RecurringExecution:
        self.db.add(execution)
        self.db.flush()
        return execution
