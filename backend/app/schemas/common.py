from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, BeforeValidator, ConfigDict

T = TypeVar("T")


def parse_exact_decimal(value: object) -> Decimal:
    if isinstance(value, float):
        # Convert via str to avoid binary float representation artifacts if a client sends JSON number
        dec = Decimal(str(value))
    elif isinstance(value, (Decimal, int, str)):
        dec = Decimal(str(value).strip())
    else:
        raise ValueError("Invalid monetary amount")
    if not dec.is_finite():
        raise ValueError("Monetary amount must be finite")
    return dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


MoneyDecimal = Annotated[Decimal, BeforeValidator(parse_exact_decimal)]


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    message: str


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int
