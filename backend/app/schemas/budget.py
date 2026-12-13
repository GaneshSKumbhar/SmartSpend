from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.common import MoneyDecimal, ORMBase


class BudgetCreate(BaseModel):
    month: str = Field(pattern=r"^\d{4}-\d{2}$", description="YYYY-MM")
    category_id: str | None = None
    is_overall: bool = False
    amount_limit: MoneyDecimal
    warning_threshold_pct: int = Field(default=80, ge=1, le=100)
    critical_threshold_pct: int = Field(default=100, ge=1, le=200)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("amount_limit")
    @classmethod
    def positive_limit(cls, v: Decimal) -> Decimal:
        if v <= Decimal("0.00"):
            raise ValueError("Budget limit must be greater than 0")
        return v

    @model_validator(mode="after")
    def validate_scope(self) -> "BudgetCreate":
        if self.is_overall and self.category_id is not None:
            raise ValueError("Overall budget cannot specify a category_id")
        if not self.is_overall and not self.category_id:
            raise ValueError("Category-specific budget requires category_id")
        if self.warning_threshold_pct > self.critical_threshold_pct:
            raise ValueError("warning_threshold_pct cannot exceed critical_threshold_pct")
        return self


class BudgetUpdate(BaseModel):
    amount_limit: MoneyDecimal | None = None
    warning_threshold_pct: int | None = Field(default=None, ge=1, le=100)
    critical_threshold_pct: int | None = Field(default=None, ge=1, le=200)
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("amount_limit")
    @classmethod
    def positive_limit(cls, v: Decimal | None) -> Decimal | None:
        if v is not None and v <= Decimal("0.00"):
            raise ValueError("Budget limit must be greater than 0")
        return v


class BudgetResponse(ORMBase):
    id: str
    month: str
    month_date: date
    is_overall: bool
    category_id: str | None
    category_name: str | None
    category_color: str | None
    amount_limit: Decimal
    spent_amount: Decimal
    remaining_amount: Decimal
    percentage_used: Decimal
    warning_threshold_pct: int
    critical_threshold_pct: int
    status: str  # on_track | warning | exceeded
    notes: str | None
    created_at: datetime
    updated_at: datetime
