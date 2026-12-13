from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from app.schemas.dashboard import CategoryBreakdownItem, MonthlyComparisonPoint


class TopCategoryItem(BaseModel):
    category_id: str
    category_name: str
    color: str
    amount: Decimal
    transaction_count: int
    share_pct: Decimal


class BudgetUtilizationItem(BaseModel):
    budget_id: str
    label: str
    month: str
    allocated: Decimal
    spent: Decimal
    remaining: Decimal
    utilization_pct: Decimal
    status: str


class AnalyticsInsights(BaseModel):
    highest_expense_category: str | None
    highest_expense_amount: Decimal
    month_over_month_expense_change_pct: Decimal | None
    average_monthly_savings: Decimal
    savings_trend: str  # improving | declining | stable | insufficient_data
    total_transactions_in_range: int


class AnalyticsResponse(BaseModel):
    start_date: date
    end_date: date
    currency: str
    total_income: Decimal
    total_expenses: Decimal
    net_savings: Decimal
    monthly_series: list[MonthlyComparisonPoint]
    yearly_trend: list[MonthlyComparisonPoint]
    category_distribution: list[CategoryBreakdownItem]
    top_spending_categories: list[TopCategoryItem]
    budget_utilization: list[BudgetUtilizationItem]
    insights: AnalyticsInsights
