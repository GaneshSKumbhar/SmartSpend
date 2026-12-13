from calendar import monthrange
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models import User
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.dashboard import (
    CategoryBreakdownItem,
    DashboardSummaryResponse,
    MonthlyComparisonPoint,
    PeriodDelta,
)
from app.services.budget_service import BudgetService
from app.services.transaction_service import transaction_to_response


def _pct_change(current: Decimal, previous: Decimal) -> Decimal | None:
    if previous == Decimal("0.00"):
        return None
    delta = ((current - previous) / abs(previous)) * Decimal("100")
    return delta.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def _shift_month(year: int, month: int, delta_months: int) -> tuple[int, int]:
    total = year * 12 + (month - 1) + delta_months
    new_year, new_month_zero = divmod(total, 12)
    return new_year, new_month_zero + 1


def _month_range(year: int, month: int) -> tuple[date, date]:
    last_day = monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def resolve_period_dates(
    period: str,
    tz_name: str,
    start_date: date | None = None,
    end_date: date | None = None,
) -> tuple[date, date, date, date, date]:
    today = datetime.now(ZoneInfo(tz_name)).date()
    if period == "current_month":
        s, e = _month_range(today.year, today.month)
        py, pm = _shift_month(today.year, today.month, -1)
        ps, pe = _month_range(py, pm)
        return s, e, ps, pe, date(today.year, today.month, 1)
    if period == "previous_month":
        py, pm = _shift_month(today.year, today.month, -1)
        s, e = _month_range(py, pm)
        ppy, ppm = _shift_month(py, pm, -1)
        ps, pe = _month_range(ppy, ppm)
        return s, e, ps, pe, date(py, pm, 1)
    if period == "year":
        s = date(today.year, 1, 1)
        e = date(today.year, 12, 31)
        ps = date(today.year - 1, 1, 1)
        pe = date(today.year - 1, 12, 31)
        return s, e, ps, pe, date(today.year, today.month, 1)
    if period == "custom":
        if not start_date or not end_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="start_date and end_date are required for custom period.",
            )
        if start_date > end_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="start_date cannot be after end_date.",
            )
        span_days = (end_date - start_date).days + 1
        pe = start_date - timedelta(days=1)
        ps = pe - timedelta(days=span_days - 1)
        return start_date, end_date, ps, pe, date(end_date.year, end_date.month, 1)
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail="Invalid period. Use current_month, previous_month, year, or custom.",
    )


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tx_repo = TransactionRepository(db)
        self.budget_service = BudgetService(db)

    def get_summary(
        self,
        user: User,
        period: str = "current_month",
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> DashboardSummaryResponse:
        s_date, e_date, prev_s, prev_e, target_month_date = resolve_period_dates(
            period, user.timezone, start_date, end_date
        )

        # All-time balance
        all_income, all_expense = self.tx_repo.sum_totals(user.id)
        current_balance = (all_income - all_expense).quantize(Decimal("0.01"))

        # Period totals
        total_income, total_expenses = self.tx_repo.sum_totals(user.id, s_date, e_date)
        net_savings = (total_income - total_expenses).quantize(Decimal("0.01"))
        savings_rate_pct = (
            ((net_savings / total_income) * Decimal("100")).quantize(
                Decimal("0.1"), rounding=ROUND_HALF_UP
            )
            if total_income > Decimal("0.00")
            else Decimal("0.0")
        )

        # Previous equivalent period totals
        prev_income, prev_expense = self.tx_repo.sum_totals(user.id, prev_s, prev_e)
        prev_savings = prev_income - prev_expense
        comparison = PeriodDelta(
            income_change_pct=_pct_change(total_income, prev_income),
            expense_change_pct=_pct_change(total_expenses, prev_expense),
            savings_change_pct=_pct_change(net_savings, prev_savings),
        )

        # Category-wise expense breakdown for selected period
        period_txs = self.tx_repo.list_in_range(user.id, s_date, e_date)
        cat_totals: dict[str, dict] = {}
        for tx in period_txs:
            if tx.type != "expense":
                continue
            cid = tx.category_id
            if cid not in cat_totals:
                cat_totals[cid] = {
                    "category_id": cid,
                    "category_name": tx.category.name if tx.category else "Other",
                    "color": tx.category.color if tx.category else "#64748b",
                    "amount": Decimal("0.00"),
                }
            cat_totals[cid]["amount"] += Decimal(str(tx.amount)).quantize(Decimal("0.01"))

        category_expenses = []
        for entry in sorted(cat_totals.values(), key=lambda x: x["amount"], reverse=True):
            pct = (
                ((entry["amount"] / total_expenses) * Decimal("100")).quantize(
                    Decimal("0.1"), rounding=ROUND_HALF_UP
                )
                if total_expenses > Decimal("0.00")
                else Decimal("0.0")
            )
            category_expenses.append(
                CategoryBreakdownItem(
                    category_id=entry["category_id"],
                    category_name=entry["category_name"],
                    color=entry["color"],
                    amount=entry["amount"].quantize(Decimal("0.01")),
                    percentage=pct,
                )
            )

        # 6-month (or 12-month for year) comparison series ending at e_date's month
        months_count = 12 if period == "year" else 6
        anchor_year, anchor_month = (
            (e_date.year, 12) if period == "year" else (e_date.year, e_date.month)
        )
        month_keys: list[tuple[int, int]] = []
        for offset in range(-(months_count - 1), 1):
            month_keys.append(_shift_month(anchor_year, anchor_month, offset))

        series_start = date(month_keys[0][0], month_keys[0][1], 1)
        _, series_end = _month_range(month_keys[-1][0], month_keys[-1][1])
        series_txs = self.tx_repo.list_in_range(user.id, series_start, series_end)

        monthly_buckets: dict[str, dict[str, Decimal]] = defaultdict(
            lambda: {"income": Decimal("0.00"), "expense": Decimal("0.00")}
        )
        for tx in series_txs:
            m_key = tx.transaction_date.strftime("%Y-%m")
            monthly_buckets[m_key][tx.type] += Decimal(str(tx.amount)).quantize(Decimal("0.01"))

        series_points: list[MonthlyComparisonPoint] = []
        for y, m in month_keys:
            m_date = date(y, m, 1)
            m_key = m_date.strftime("%Y-%m")
            inc = monthly_buckets[m_key]["income"].quantize(Decimal("0.01"))
            exp = monthly_buckets[m_key]["expense"].quantize(Decimal("0.01"))
            series_points.append(
                MonthlyComparisonPoint(
                    month=m_key,
                    label=m_date.strftime("%b %Y"),
                    income=inc,
                    expense=exp,
                    savings=(inc - exp).quantize(Decimal("0.01")),
                )
            )

        # Budgets for target month
        budgets = self.budget_service.list_budgets(user.id, target_month_date.strftime("%Y-%m"))
        overall_budget = next((b for b in budgets if b.is_overall), None)
        if overall_budget:
            overall_limit = overall_budget.amount_limit
            overall_spent = overall_budget.spent_amount
            overall_usage_pct = overall_budget.percentage_used
        else:
            overall_limit = None
            m_start, m_end = _month_range(target_month_date.year, target_month_date.month)
            overall_spent = self.tx_repo.sum_expense_for_period(user.id, m_start, m_end)
            overall_usage_pct = Decimal("0.0")

        recent_items, _ = self.tx_repo.list_filtered(user.id, page=1, page_size=6)
        recent_transactions = [transaction_to_response(tx) for tx in recent_items]

        return DashboardSummaryResponse(
            period=period,
            start_date=s_date,
            end_date=e_date,
            currency=user.default_currency,
            current_balance=current_balance,
            total_income=total_income,
            total_expenses=total_expenses,
            net_savings=net_savings,
            savings_rate_pct=savings_rate_pct,
            overall_budget_limit=overall_limit,
            overall_budget_spent=overall_spent,
            overall_budget_usage_pct=overall_usage_pct,
            comparison=comparison,
            income_vs_expense=series_points,
            category_expenses=category_expenses,
            monthly_spending_trend=series_points,
            budgets=budgets,
            recent_transactions=recent_transactions,
            has_any_transactions=self.tx_repo.has_any(user.id),
        )
