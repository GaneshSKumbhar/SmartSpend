from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from app.schemas.budget import BudgetResponse
from app.schemas.transaction import TransactionResponse


class PeriodDelta(BaseModel):
    income_change_pct: Decimal | None
    expense_change_pct: Decimal | None
    savings_change_pct: Decimal | None


class CategoryBreakdownItem(BaseModel):
    category_id: str
    category_name: str
    color: str
    amount: Decimal
    percentage: Decimal


class MonthlyComparisonPoint(BaseModel):
    month: str  # YYYY-MM
    label: str
    income: Decimal
    expense: Decimal
    savings: Decimal


class DashboardSummaryResponse(BaseModel):
    period: str
    start_date: date
    end_date: date
    currency: str
    current_balance: Decimal
    total_income: Decimal
    total_expenses: Decimal
    net_savings: Decimal
    savings_rate_pct: Decimal
    overall_budget_limit: Decimal | None
    overall_budget_spent: Decimal
    overall_budget_usage_pct: Decimal
    comparison: PeriodDelta
    income_vs_expense: list[MonthlyComparisonPoint]
    category_expenses: list[CategoryBreakdownItem]
    monthly_spending_trend: list[MonthlyComparisonPoint]
    budgets: list[BudgetResponse]
    recent_transactions: list[TransactionResponse]
    has_any_transactions: bool
