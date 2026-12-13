from datetime import date
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.db.base import Base, TimestampMixin, new_uuid


class Budget(Base, TimestampMixin):
    __tablename__ = "budgets"
    __table_args__ = (
        CheckConstraint("amount_limit > 0", name="ck_budgets_positive_limit"),
        CheckConstraint(
            "warning_threshold_pct >= 1 AND warning_threshold_pct <= 100",
            name="ck_budgets_warning_pct",
        ),
        CheckConstraint(
            "critical_threshold_pct >= 1 AND critical_threshold_pct <= 200",
            name="ck_budgets_critical_pct",
        ),
        UniqueConstraint("user_id", "month_date", "scope_key", name="uq_budgets_user_month_scope"),
        Index("ix_budgets_user_month", "user_id", "month_date"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    month_date: Mapped[date] = mapped_column(Date, nullable=False)  # Always 1st day of month
    is_overall: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    scope_key: Mapped[str] = mapped_column(
        String(64), nullable=False
    )  # "OVERALL" or f"CAT:{category_id}"
    amount_limit: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    warning_threshold_pct: Mapped[int] = mapped_column(Integer, default=80, nullable=False)
    critical_threshold_pct: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    user = relationship("User", back_populates="budgets")
    budget_categories = relationship(
        "BudgetCategory", back_populates="budget", cascade="all, delete-orphan"
    )


class BudgetCategory(Base, TimestampMixin):
    __tablename__ = "budget_categories"
    __table_args__ = (
        CheckConstraint("allocated_amount > 0", name="ck_budget_categories_positive_amount"),
        UniqueConstraint(
            "user_id", "month_date", "category_id", name="uq_budget_categories_user_month_cat"
        ),
        Index("ix_budget_categories_user_month", "user_id", "month_date"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    budget_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("budgets.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    category_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("categories.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    month_date: Mapped[date] = mapped_column(Date, nullable=False)
    allocated_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    budget = relationship("Budget", back_populates="budget_categories")
    category = relationship("Category")
