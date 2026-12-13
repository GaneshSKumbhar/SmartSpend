"""AWS Lambda handler for scheduled monthly summary processing & API Gateway requests.

Triggered by:
1. Amazon EventBridge scheduled rule (e.g., cron(0 3 1 * ? *) on the 1st of every month).
2. Optional Amazon API Gateway HTTP API (GET /summary?month=YYYY-MM&user_id=...).
"""

import json
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import configure_logging, get_logger
from app.db.models import User
from app.db.session import SessionLocal
from app.repositories.transaction_repo import TransactionRepository
from app.services.budget_service import month_bounds, parse_month_string
from app.services.notification_service import NotificationService
from app.services.recurring_service import RecurringService

configure_logging()
logger = get_logger("smartspend.lambda.monthly_summary")


def run_monthly_summary_job(
    db: Session,
    target_month: date | None = None,
    process_recurring: bool = True,
) -> dict[str, Any]:
    if target_month is None:
        today = datetime.now(UTC).date()
        # Summarize previous completed month when run on the 1st, or current month otherwise
        if today.day == 1:
            prev_month = 12 if today.month == 1 else today.month - 1
            prev_year = today.year - 1 if today.month == 1 else today.year
            target_month = date(prev_year, prev_month, 1)
        else:
            target_month = date(today.year, today.month, 1)

    recurring_processed = 0
    if process_recurring:
        rec_res = RecurringService(db).process_due()
        recurring_processed = rec_res.processed_count

    start_d, end_d = month_bounds(target_month)
    month_key = target_month.strftime("%Y-%m")
    month_label = target_month.strftime("%B %Y")

    tx_repo = TransactionRepository(db)
    notifier = NotificationService(db)
    active_users = list(db.scalars(select(User).where(User.is_active.is_(True))).all())

    summaries_created = 0
    for user in active_users:
        income, expenses = tx_repo.sum_totals(user.id, start_d, end_d)
        savings = income - expenses
        dedup_key = f"monthly-summary:{month_key}:{user.id}"
        created = notifier.create_notification(
            user,
            title=f"Monthly Financial Summary — {month_label}",
            message=(
                f"Your {month_label} summary: Income {user.default_currency} {income:.2f}, "
                f"Expenses {user.default_currency} {expenses:.2f}, "
                f"Net Savings {user.default_currency} {savings:.2f}."
            ),
            notification_type="system",
            dedup_key=dedup_key,
        )
        if created is not None:
            summaries_created += 1

    db.commit()
    return {
        "month": month_key,
        "users_evaluated": len(active_users),
        "summaries_created": summaries_created,
        "recurring_transactions_processed": recurring_processed,
    }


def handler(event: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    db = SessionLocal()
    try:
        # API Gateway HTTP API v2 invocation
        if "requestContext" in event and "http" in event.get("requestContext", {}):
            params = event.get("queryStringParameters") or {}
            month_param = params.get("month")
            target_month = parse_month_string(month_param) if month_param else None
            result = run_monthly_summary_job(db, target_month=target_month, process_recurring=False)
            return {
                "statusCode": 200,
                "headers": {"Content-Type": "application/json"},
                "body": json.dumps(result),
            }

        # EventBridge Scheduled Event
        month_override = event.get("month")
        target_month = parse_month_string(month_override) if month_override else None
        result = run_monthly_summary_job(db, target_month=target_month, process_recurring=True)
        logger.info("Monthly summary job finished", extra={"extra_fields": result})
        return {"statusCode": 200, "body": result}
    finally:
        db.close()
