from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import ORMBase


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    type: Literal["income", "expense"]
    color: str = Field(default="#0d9488", pattern=r"^#[0-9A-Fa-f]{6}$")
    icon: str = Field(default="tag", min_length=1, max_length=40)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Category name cannot be empty")
        return cleaned


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    icon: str | None = Field(default=None, min_length=1, max_length=40)

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Category name cannot be empty")
        return cleaned


class CategoryResponse(ORMBase):
    id: str
    user_id: str | None
    name: str
    type: Literal["income", "expense"]
    color: str
    icon: str
    is_system_default: bool
    transaction_count: int = 0
    created_at: datetime
    updated_at: datetime
