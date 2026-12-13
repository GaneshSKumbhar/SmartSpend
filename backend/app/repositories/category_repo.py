from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.models import BudgetCategory, Category, RecurringTransaction, Transaction


class CategoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_accessible(self, user_id: str, category_type: str | None = None) -> list[Category]:
        stmt = select(Category).where(
            or_(Category.user_id == user_id, Category.is_system_default.is_(True))
        )
        if category_type:
            stmt = stmt.where(Category.type == category_type)
        stmt = stmt.order_by(Category.is_system_default.desc(), Category.name.asc())
        return list(self.db.scalars(stmt).all())

    def get_accessible_by_id(self, user_id: str, category_id: str) -> Category | None:
        return self.db.scalar(
            select(Category).where(
                Category.id == category_id,
                or_(Category.user_id == user_id, Category.is_system_default.is_(True)),
            )
        )

    def get_owned_by_id(self, user_id: str, category_id: str) -> Category | None:
        return self.db.scalar(
            select(Category).where(
                Category.id == category_id,
                Category.user_id == user_id,
                Category.is_system_default.is_(False),
            )
        )

    def get_by_name_and_type(
        self, user_id: str | None, name: str, cat_type: str
    ) -> Category | None:
        if user_id is None:
            stmt = select(Category).where(
                Category.user_id.is_(None),
                func.lower(Category.name) == name.lower(),
                Category.type == cat_type,
            )
        else:
            stmt = select(Category).where(
                or_(Category.user_id == user_id, Category.is_system_default.is_(True)),
                func.lower(Category.name) == name.lower(),
                Category.type == cat_type,
            )
        return self.db.scalar(stmt)

    def count_usage(self, user_id: str, category_id: str) -> dict[str, int]:
        tx_count = (
            self.db.scalar(
                select(func.count(Transaction.id)).where(
                    Transaction.user_id == user_id, Transaction.category_id == category_id
                )
            )
            or 0
        )
        rec_count = (
            self.db.scalar(
                select(func.count(RecurringTransaction.id)).where(
                    RecurringTransaction.user_id == user_id,
                    RecurringTransaction.category_id == category_id,
                )
            )
            or 0
        )
        budget_count = (
            self.db.scalar(
                select(func.count(BudgetCategory.id)).where(
                    BudgetCategory.user_id == user_id,
                    BudgetCategory.category_id == category_id,
                )
            )
            or 0
        )
        return {"transactions": tx_count, "recurring": rec_count, "budgets": budget_count}

    def transaction_counts_by_category(self, user_id: str) -> dict[str, int]:
        rows = self.db.execute(
            select(Transaction.category_id, func.count(Transaction.id))
            .where(Transaction.user_id == user_id)
            .group_by(Transaction.category_id)
        ).all()
        return {cat_id: int(count) for cat_id, count in rows}

    def reassign_references(self, user_id: str, old_cat_id: str, new_cat_id: str) -> None:
        self.db.query(Transaction).filter(
            Transaction.user_id == user_id, Transaction.category_id == old_cat_id
        ).update({Transaction.category_id: new_cat_id}, synchronize_session=False)
        self.db.query(RecurringTransaction).filter(
            RecurringTransaction.user_id == user_id,
            RecurringTransaction.category_id == old_cat_id,
        ).update({RecurringTransaction.category_id: new_cat_id}, synchronize_session=False)
        self.db.query(BudgetCategory).filter(
            BudgetCategory.user_id == user_id,
            BudgetCategory.category_id == old_cat_id,
        ).delete(synchronize_session=False)

    def create(self, category: Category) -> Category:
        self.db.add(category)
        self.db.flush()
        return category

    def delete(self, category: Category) -> None:
        self.db.delete(category)
        self.db.flush()
