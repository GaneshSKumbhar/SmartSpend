from datetime import date
from decimal import Decimal

from sqlalchemy import and_, asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.db.models import Transaction


class TransactionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: str, transaction_id: str) -> Transaction | None:
        return self.db.scalar(
            select(Transaction)
            .options(joinedload(Transaction.category), joinedload(Transaction.receipts))
            .where(Transaction.id == transaction_id, Transaction.user_id == user_id)
        )

    def list_filtered(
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
    ) -> tuple[list[Transaction], int]:
        conditions = [Transaction.user_id == user_id]
        if tx_type:
            conditions.append(Transaction.type == tx_type)
        if category_id:
            conditions.append(Transaction.category_id == category_id)
        if start_date:
            conditions.append(Transaction.transaction_date >= start_date)
        if end_date:
            conditions.append(Transaction.transaction_date <= end_date)
        if search:
            term = f"%{search.strip()}%"
            conditions.append(
                or_(
                    Transaction.title.ilike(term),
                    Transaction.notes.ilike(term),
                    Transaction.payment_method.ilike(term),
                )
            )

        where_clause = and_(*conditions)
        total = self.db.scalar(select(func.count(Transaction.id)).where(where_clause)) or 0

        sort_map = {
            "transaction_date": Transaction.transaction_date,
            "amount": Transaction.amount,
            "created_at": Transaction.created_at,
            "title": Transaction.title,
        }
        sort_col = sort_map.get(sort_by, Transaction.transaction_date)
        order_fn = asc if sort_order == "asc" else desc

        stmt = (
            select(Transaction)
            .options(joinedload(Transaction.category), joinedload(Transaction.receipts))
            .where(where_clause)
            .order_by(order_fn(sort_col), desc(Transaction.created_at))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(self.db.scalars(stmt).unique().all())
        return items, int(total)

    def list_in_range(
        self,
        user_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[Transaction]:
        conditions = [Transaction.user_id == user_id]
        if start_date:
            conditions.append(Transaction.transaction_date >= start_date)
        if end_date:
            conditions.append(Transaction.transaction_date <= end_date)
        stmt = (
            select(Transaction)
            .options(joinedload(Transaction.category))
            .where(and_(*conditions))
            .order_by(Transaction.transaction_date.asc(), Transaction.created_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def sum_totals(
        self,
        user_id: str,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> tuple[Decimal, Decimal]:
        conditions = [Transaction.user_id == user_id]
        if start_date:
            conditions.append(Transaction.transaction_date >= start_date)
        if end_date:
            conditions.append(Transaction.transaction_date <= end_date)
        rows = self.db.execute(
            select(Transaction.type, func.coalesce(func.sum(Transaction.amount), 0))
            .where(and_(*conditions))
            .group_by(Transaction.type)
        ).all()
        income = Decimal("0.00")
        expense = Decimal("0.00")
        for t_type, total in rows:
            dec = Decimal(str(total)).quantize(Decimal("0.01"))
            if t_type == "income":
                income = dec
            elif t_type == "expense":
                expense = dec
        return income, expense

    def sum_expense_for_period(
        self,
        user_id: str,
        start_date: date,
        end_date: date,
        category_id: str | None = None,
    ) -> Decimal:
        conditions = [
            Transaction.user_id == user_id,
            Transaction.type == "expense",
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date,
        ]
        if category_id:
            conditions.append(Transaction.category_id == category_id)
        val = self.db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(and_(*conditions))
        )
        return Decimal(str(val or 0)).quantize(Decimal("0.01"))

    def has_any(self, user_id: str) -> bool:
        found = self.db.scalar(
            select(Transaction.id).where(Transaction.user_id == user_id).limit(1)
        )
        return found is not None

    def create(self, tx: Transaction) -> Transaction:
        self.db.add(tx)
        self.db.flush()
        return tx

    def delete(self, tx: Transaction) -> None:
        self.db.delete(tx)
        self.db.flush()
