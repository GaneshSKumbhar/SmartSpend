from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.common import MoneyDecimal, ORMBase


class RecurringCreate(BaseModel):
    title: str = Field(min_length=1, max_length=140)
    amount: MoneyDecimal
    type: Literal["income", "expense"]
    category_id: str
    frequency: Literal["weekly", "monthly", "yearly"]
    start_date: date
    end_date: date | None = None
    payment_method: str = Field(default="Auto-Debit", min_length=1, max_length=40)
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("title")
    @classmethod
    def clean_title(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Title cannot be empty")
        return cleaned

    @field_validator("amount")
    @classmethod
    def positive_amount(cls, v: Decimal) -> Decimal:
        if v <= Decimal("0.00"):
            raise ValueError("Amount must be greater than 0")
        return v

    @model_validator(mode="after")
    def validate_dates(self) -> "RecurringCreate":
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("end_date cannot be earlier than start_date")
        return self


class RecurringUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=140)
    amount: MoneyDecimal | None = None
    category_id: str | None = None
    frequency: Literal["weekly", "monthly", "yearly"] | None = None
    end_date: date | None = None
    payment_method: str | None = Field(default=None, min_length=1, max_length=40)
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("amount")
    @classmethod
    def positive_amount(cls, v: Decimal | None) -> Decimal | None:
        if v is not None and v <= Decimal("0.00"):
            raise ValueError("Amount must be greater than 0")
        return v


class RecurringResponse(ORMBase):
    id: str
    user_id: str
    category_id: str
    category_name: str
    category_color: str
    title: str
    amount: Decimal
    type: Literal["income", "expense"]
    frequency: Literal["weekly", "monthly", "yearly"]
    start_date: date
    end_date: date | None
    next_run_date: date
    last_run_at: datetime | None
    payment_method: str
    description: str | None
    status: Literal["active", "paused", "cancelled"]
    created_at: datetime
    updated_at: datetime


class RecurringProcessResponse(BaseModel):
    processed_count: int
    generated_transaction_ids: list[str]
