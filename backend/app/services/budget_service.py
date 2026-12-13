from calendar import monthrange
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models import Budget, BudgetCategory, User
from app.repositories.budget_repo import BudgetRepository
from app.repositories.category_repo import CategoryRepository
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.budget import BudgetCreate, BudgetResponse, BudgetUpdate
from app.services.notification_service import NotificationService


def parse_month_string(month_str: str) -> date:
    parts = month_str.split("-")
    year, month = int(parts[0]), int(parts[1])
    if month < 1 or month > 12:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Month must be between 01 and 12.",
        )
    return date(year, month, 1)


def month_bounds(month_date: date) -> tuple[date, date]:
    last_day = monthrange(month_date.year, month_date.month)[1]
    return date(month_date.year, month_date.month, 1), date(
        month_date.year, month_date.month, last_day
    )


def current_month_in_timezone(tz_name: str) -> date:
    now_local = datetime.now(ZoneInfo(tz_name))
    return date(now_local.year, now_local.month, 1)


class BudgetService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = BudgetRepository(db)
        self.tx_repo = TransactionRepository(db)
        self.cat_repo = CategoryRepository(db)
        self.notifier = NotificationService(db)

    def _to_response(self, user_id: str, budget: Budget) -> BudgetResponse:
        start_d, end_d = month_bounds(budget.month_date)
        cat_link = budget.budget_categories[0] if budget.budget_categories else None
        category_id = cat_link.category_id if cat_link else None
        category_name = cat_link.category.name if (cat_link and cat_link.category) else None
        category_color = cat_link.category.color if (cat_link and cat_link.category) else None

        spent = self.tx_repo.sum_expense_for_period(
            user_id, start_d, end_d, category_id=None if budget.is_overall else category_id
        )
        limit_val = Decimal(str(budget.amount_limit)).quantize(Decimal("0.01"))
        remaining = (limit_val - spent).quantize(Decimal("0.01"))
        pct = (
            ((spent / limit_val) * Decimal("100")).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
            if limit_val > 0
            else Decimal("0.0")
        )

        if pct >= Decimal(budget.critical_threshold_pct):
            b_status = "exceeded"
        elif pct >= Decimal(budget.warning_threshold_pct):
            b_status = "warning"
        else:
            b_status = "on_track"

        return BudgetResponse(
            id=budget.id,
            month=budget.month_date.strftime("%Y-%m"),
            month_date=budget.month_date,
            is_overall=budget.is_overall,
            category_id=category_id,
            category_name=category_name,
            category_color=category_color,
            amount_limit=limit_val,
            spent_amount=spent,
            remaining_amount=remaining,
            percentage_used=pct,
            warning_threshold_pct=budget.warning_threshold_pct,
            critical_threshold_pct=budget.critical_threshold_pct,
            status=b_status,
            notes=budget.notes,
            created_at=budget.created_at,
            updated_at=budget.updated_at,
        )

    def list_budgets(self, user_id: str, month_str: str | None = None) -> list[BudgetResponse]:
        month_date = parse_month_string(month_str) if month_str else None
        budgets = self.repo.list_for_user(user_id, month_date)
        return [self._to_response(user_id, b) for b in budgets]

    def create_budget(self, user: User, payload: BudgetCreate) -> BudgetResponse:
        month_date = parse_month_string(payload.month)
        if payload.is_overall:
            scope_key = "OVERALL"
            category = None
        else:
            assert payload.category_id is not None
            category = self.cat_repo.get_accessible_by_id(user.id, payload.category_id)
            if not category:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Category not found.",
                )
            if category.type != "expense":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Budgets can only be set for expense categories.",
                )
            scope_key = f"CAT:{category.id}"

        existing = self.repo.get_by_scope(user.id, month_date, scope_key)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A budget already exists for this month and scope.",
            )

        budget = Budget(
            user_id=user.id,
            month_date=month_date,
            is_overall=payload.is_overall,
            scope_key=scope_key,
            amount_limit=payload.amount_limit,
            warning_threshold_pct=payload.warning_threshold_pct,
            critical_threshold_pct=payload.critical_threshold_pct,
            notes=payload.notes,
        )
        self.repo.create(budget)

        if not payload.is_overall and category is not None:
            bc = BudgetCategory(
                budget_id=budget.id,
                user_id=user.id,
                category_id=category.id,
                month_date=month_date,
                allocated_amount=payload.amount_limit,
            )
            self.db.add(bc)
            self.db.flush()

        self.evaluate_budgets_for_month(user, month_date)
        self.db.commit()
        loaded = self.repo.get_by_id(user.id, budget.id)
        assert loaded is not None
        return self._to_response(user.id, loaded)

    def update_budget(self, user: User, budget_id: str, payload: BudgetUpdate) -> BudgetResponse:
        budget = self.repo.get_by_id(user.id, budget_id)
        if not budget:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Budget not found.",
            )
        new_warning = (
            payload.warning_threshold_pct
            if payload.warning_threshold_pct is not None
            else budget.warning_threshold_pct
        )
        new_critical = (
            payload.critical_threshold_pct
            if payload.critical_threshold_pct is not None
            else budget.critical_threshold_pct
        )
        if new_warning > new_critical:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="warning_threshold_pct cannot exceed critical_threshold_pct.",
            )

        if payload.amount_limit is not None:
            budget.amount_limit = payload.amount_limit
            for bc in budget.budget_categories:
                bc.allocated_amount = payload.amount_limit
        budget.warning_threshold_pct = new_warning
        budget.critical_threshold_pct = new_critical
        if payload.notes is not None:
            budget.notes = payload.notes

        self.evaluate_budgets_for_month(user, budget.month_date)
        self.db.commit()
        loaded = self.repo.get_by_id(user.id, budget.id)
        assert loaded is not None
        return self._to_response(user.id, loaded)

    def delete_budget(self, user_id: str, budget_id: str) -> None:
        budget = self.repo.get_by_id(user_id, budget_id)
        if not budget:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Budget not found.",
            )
        self.repo.delete(budget)
        self.db.commit()

    def evaluate_budgets_for_month(self, user: User, month_date: date) -> None:
        budgets = self.repo.list_for_user(user.id, month_date)
        if not budgets:
            return
        month_label = month_date.strftime("%B %Y")
        month_key = month_date.strftime("%Y-%m")
        for b in budgets:
            resp = self._to_response(user.id, b)
            label = "Overall Monthly Budget" if resp.is_overall else f"{resp.category_name} Budget"
            if resp.status == "exceeded" and user.notify_budget_exceeded:
                self.notifier.create_notification(
                    user,
                    title=f"Budget Exceeded: {label}",
                    message=(
                        f"Your {label} for {month_label} has reached {resp.percentage_used}% "
                        f"({resp.spent_amount} spent of {resp.amount_limit} {user.default_currency})."
                    ),
                    notification_type="budget_exceeded",
                    dedup_key=f"budget:{b.id}:{month_key}:exceeded",
                )
            elif resp.status == "warning" and user.notify_budget_warnings:
                self.notifier.create_notification(
                    user,
                    title=f"Budget Alert: {label}",
                    message=(
                        f"Your {label} for {month_label} has reached {resp.percentage_used}% "
                        f"({resp.spent_amount} spent of {resp.amount_limit} {user.default_currency})."
                    ),
                    notification_type="budget_warning",
                    dedup_key=f"budget:{b.id}:{month_key}:warning",
                )
