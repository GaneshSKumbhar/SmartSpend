from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import MoneyDecimal, ORMBase


class ReceiptSummary(ORMBase):
    id: str
    original_filename: str
    mime_type: str
    file_size_bytes: int
    created_at: datetime


class TransactionCreate(BaseModel):
    title: str = Field(min_length=1, max_length=140)
    amount: MoneyDecimal
    type: Literal["income", "expense"]
    category_id: str
    transaction_date: date
    payment_method: str = Field(default="UPI", min_length=1, max_length=40)
    notes: str | None = Field(default=None, max_length=2000)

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
        if v > Decimal("9999999999.99"):
            raise ValueError("Amount exceeds maximum limit")
        return v

    @field_validator("transaction_date")
    @classmethod
    def sane_date(cls, v: date) -> date:
        if v.year < 2000 or v.year > 2100:
            raise ValueError("Transaction date must be between year 2000 and 2100")
        return v


class TransactionUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=140)
    amount: MoneyDecimal | None = None
    type: Literal["income", "expense"] | None = None
    category_id: str | None = None
    transaction_date: date | None = None
    payment_method: str | None = Field(default=None, min_length=1, max_length=40)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("title")
    @classmethod
    def clean_title(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Title cannot be empty")
        return cleaned

    @field_validator("amount")
    @classmethod
    def positive_amount(cls, v: Decimal | None) -> Decimal | None:
        if v is None:
            return None
        if v <= Decimal("0.00"):
            raise ValueError("Amount must be greater than 0")
        return v

    @field_validator("transaction_date")
    @classmethod
    def sane_date(cls, v: date | None) -> date | None:
        if v is None:
            return None
        if v.year < 2000 or v.year > 2100:
            raise ValueError("Transaction date must be between year 2000 and 2100")
        return v


class TransactionResponse(ORMBase):
    id: str
    user_id: str
    category_id: str
    category_name: str
    category_color: str
    recurring_transaction_id: str | None = None
    title: str
    amount: Decimal
    type: Literal["income", "expense"]
    transaction_date: date
    payment_method: str
    notes: str | None
    receipts: list[ReceiptSummary] = []
    created_at: datetime
    updated_at: datetime
