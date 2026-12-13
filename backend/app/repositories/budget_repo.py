from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db.models import Budget, BudgetCategory


class BudgetRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: str, budget_id: str) -> Budget | None:
        return self.db.scalar(
            select(Budget)
            .options(joinedload(Budget.budget_categories).joinedload(BudgetCategory.category))
            .where(Budget.id == budget_id, Budget.user_id == user_id)
        )

    def get_by_scope(self, user_id: str, month_date: date, scope_key: str) -> Budget | None:
        return self.db.scalar(
            select(Budget).where(
                Budget.user_id == user_id,
                Budget.month_date == month_date,
                Budget.scope_key == scope_key,
            )
        )

    def list_for_user(
        self,
        user_id: str,
        month_date: date | None = None,
    ) -> list[Budget]:
        stmt = (
            select(Budget)
            .options(joinedload(Budget.budget_categories).joinedload(BudgetCategory.category))
            .where(Budget.user_id == user_id)
        )
        if month_date is not None:
            stmt = stmt.where(Budget.month_date == month_date)
        stmt = stmt.order_by(Budget.month_date.desc(), Budget.is_overall.desc())
        return list(self.db.scalars(stmt).unique().all())

    def create(self, budget: Budget) -> Budget:
        self.db.add(budget)
        self.db.flush()
        return budget

    def delete(self, budget: Budget) -> None:
        self.db.delete(budget)
        self.db.flush()
