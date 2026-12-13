import argparse
from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.models import (
    Budget,
    BudgetCategory,
    Category,
    Notification,
    RecurringTransaction,
    Transaction,
    User,
)
from app.db.session import SessionLocal
from app.services.budget_service import BudgetService

DEFAULT_EXPENSE_CATEGORIES = [
    ("Food", "#f97316", "utensils"),
    ("Transportation", "#3b82f6", "car"),
    ("Shopping", "#ec4899", "shopping-bag"),
    ("Education", "#8b5cf6", "graduation-cap"),
    ("Healthcare", "#ef4444", "heart-pulse"),
    ("Entertainment", "#eab308", "film"),
    ("Bills", "#06b6d4", "receipt"),
    ("Rent", "#6366f1", "home"),
    ("Travel", "#14b8a6", "plane"),
    ("Other", "#64748b", "tag"),
]

DEFAULT_INCOME_CATEGORIES = [
    ("Salary", "#10b981", "briefcase"),
    ("Freelancing", "#0d9488", "laptop"),
    ("Scholarship", "#8b5cf6", "award"),
    ("Business", "#0284c7", "building"),
    ("Investment Income", "#22c55e", "trending-up"),
    ("Other", "#64748b", "plus-circle"),
]


def ensure_system_categories(db: Session) -> dict[tuple[str, str], Category]:
    existing = db.scalars(select(Category).where(Category.is_system_default.is_(True))).all()
    cat_map: dict[tuple[str, str], Category] = {(c.type, c.name): c for c in existing}

    for name, color, icon in DEFAULT_EXPENSE_CATEGORIES:
        if ("expense", name) not in cat_map:
            c = Category(
                user_id=None,
                name=name,
                type="expense",
                color=color,
                icon=icon,
                is_system_default=True,
            )
            db.add(c)
            db.flush()
            cat_map[("expense", name)] = c

    for name, color, icon in DEFAULT_INCOME_CATEGORIES:
        if ("income", name) not in cat_map:
            c = Category(
                user_id=None,
                name=name,
                type="income",
                color=color,
                icon=icon,
                is_system_default=True,
            )
            db.add(c)
            db.flush()
            cat_map[("income", name)] = c

    db.commit()
    return cat_map


def _shift_month_start(base: date, offset: int) -> date:
    total = base.year * 12 + (base.month - 1) + offset
    y, m_zero = divmod(total, 12)
    return date(y, m_zero + 1, 1)


def seed_demo_account(db: Session) -> User:
    cat_map = ensure_system_categories(db)
    demo_email = "demo@smartspend.app"
    demo_user = db.scalar(select(User).where(User.email == demo_email))

    if demo_user is not None:
        if not demo_user.is_demo:
            raise RuntimeError("Refusing to seed into a non-demo user account.")
        # Skip if demo user already has transactions (idempotent)
        existing_tx = db.scalar(
            select(Transaction.id).where(Transaction.user_id == demo_user.id).limit(1)
        )
        if existing_tx is not None:
            return demo_user
    else:
        demo_user = User(
            email=demo_email,
            full_name="Aarav Sharma (Demo)",
            password_hash=hash_password("DemoUser@2026"),
            default_currency="INR",
            timezone="Asia/Kolkata",
            is_active=True,
            is_demo=True,
            notify_budget_warnings=True,
            notify_budget_exceeded=True,
            notify_recurring_reminders=True,
            email_notifications_enabled=False,
        )
        db.add(demo_user)
        db.flush()

    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    curr_month = date(today.year, today.month, 1)

    # Create 6 months of realistic transactions ending in current month
    for offset in range(-5, 1):
        m_start = _shift_month_start(curr_month, offset)
        # Salary on 1st
        db.add(
            Transaction(
                user_id=demo_user.id,
                category_id=cat_map[("income", "Salary")].id,
                title="Monthly Tech Salary",
                amount=Decimal("95000.00"),
                type="income",
                transaction_date=m_start,
                payment_method="Bank Transfer",
                notes="Net monthly salary credit",
            )
        )
        # Freelance side project in alternate months
        if offset % 2 == 0:
            db.add(
                Transaction(
                    user_id=demo_user.id,
                    category_id=cat_map[("income", "Freelancing")].id,
                    title="UI Consulting Sprint",
                    amount=Decimal("18500.00"),
                    type="income",
                    transaction_date=m_start
                    + timedelta(days=min(14, max(1, today.day - 1)) if offset == 0 else 14),
                    payment_method="UPI",
                    notes="Client milestone payment",
                )
            )
        # Rent on 3rd
        rent_day = m_start + timedelta(days=2)
        if rent_day <= today:
            db.add(
                Transaction(
                    user_id=demo_user.id,
                    category_id=cat_map[("expense", "Rent")].id,
                    title="Apartment Rent",
                    amount=Decimal("24000.00"),
                    type="expense",
                    transaction_date=rent_day,
                    payment_method="Bank Transfer",
                    notes="2BHK monthly rent",
                )
            )
        # Groceries & Food
        food_amt = Decimal("9200.00") if offset == 0 else Decimal(str(7800 + abs(offset) * 350))
        food_day = m_start + timedelta(days=min(6, max(1, today.day - 1)) if offset == 0 else 6)
        db.add(
            Transaction(
                user_id=demo_user.id,
                category_id=cat_map[("expense", "Food")].id,
                title="Weekly Groceries & Dining",
                amount=food_amt,
                type="expense",
                transaction_date=food_day,
                payment_method="UPI",
                notes="Fresh market, groceries, and weekend dinners",
            )
        )
        # Bills & Utilities
        bills_day = m_start + timedelta(days=min(8, max(1, today.day - 1)) if offset == 0 else 8)
        db.add(
            Transaction(
                user_id=demo_user.id,
                category_id=cat_map[("expense", "Bills")].id,
                title="Electricity, Fiber & Mobile",
                amount=Decimal("4150.00"),
                type="expense",
                transaction_date=bills_day,
                payment_method="Auto-Debit",
            )
        )
        # Transportation
        trans_day = m_start + timedelta(days=min(10, max(1, today.day - 1)) if offset == 0 else 10)
        db.add(
            Transaction(
                user_id=demo_user.id,
                category_id=cat_map[("expense", "Transportation")].id,
                title="Metro Pass & Fuel",
                amount=Decimal("3600.00"),
                type="expense",
                transaction_date=trans_day,
                payment_method="Credit Card",
            )
        )
        # Shopping
        shop_day = m_start + timedelta(days=min(11, max(1, today.day - 1)) if offset == 0 else 12)
        db.add(
            Transaction(
                user_id=demo_user.id,
                category_id=cat_map[("expense", "Shopping")].id,
                title="Home Essentials & Apparel",
                amount=Decimal("5800.00") if offset == 0 else Decimal("4200.00"),
                type="expense",
                transaction_date=shop_day,
                payment_method="Credit Card",
            )
        )
        # Healthcare / Education / Entertainment mix
        if offset in (-4, -1, 0):
            db.add(
                Transaction(
                    user_id=demo_user.id,
                    category_id=cat_map[("expense", "Healthcare")].id,
                    title="Pharmacy & Wellness Check",
                    amount=Decimal("2450.00"),
                    type="expense",
                    transaction_date=m_start
                    + timedelta(days=min(5, max(1, today.day - 1)) if offset == 0 else 16),
                    payment_method="UPI",
                )
            )
        if offset in (-3, -1, 0):
            db.add(
                Transaction(
                    user_id=demo_user.id,
                    category_id=cat_map[("expense", "Entertainment")].id,
                    title="Streaming & Cinema",
                    amount=Decimal("1850.00"),
                    type="expense",
                    transaction_date=m_start
                    + timedelta(days=min(7, max(1, today.day - 1)) if offset == 0 else 19),
                    payment_method="UPI",
                )
            )
        if offset == -2:
            db.add(
                Transaction(
                    user_id=demo_user.id,
                    category_id=cat_map[("expense", "Travel")].id,
                    title="Weekend Hill Station Trip",
                    amount=Decimal("11400.00"),
                    type="expense",
                    transaction_date=m_start + timedelta(days=20),
                    payment_method="Credit Card",
                )
            )

    db.flush()

    # Budgets for current month
    overall_budget = Budget(
        user_id=demo_user.id,
        month_date=curr_month,
        is_overall=True,
        scope_key="OVERALL",
        amount_limit=Decimal("55000.00"),
        warning_threshold_pct=80,
        critical_threshold_pct=100,
        notes="Monthly household spending cap",
    )
    db.add(overall_budget)

    food_cat = cat_map[("expense", "Food")]
    food_budget = Budget(
        user_id=demo_user.id,
        month_date=curr_month,
        is_overall=False,
        scope_key=f"CAT:{food_cat.id}",
        amount_limit=Decimal("10000.00"),
        warning_threshold_pct=80,
        critical_threshold_pct=100,
        notes="Dining and groceries cap",
    )
    db.add(food_budget)
    db.flush()
    db.add(
        BudgetCategory(
            budget_id=food_budget.id,
            user_id=demo_user.id,
            category_id=food_cat.id,
            month_date=curr_month,
            allocated_amount=Decimal("10000.00"),
        )
    )

    shop_cat = cat_map[("expense", "Shopping")]
    shop_budget = Budget(
        user_id=demo_user.id,
        month_date=curr_month,
        is_overall=False,
        scope_key=f"CAT:{shop_cat.id}",
        amount_limit=Decimal("5000.00"),
        warning_threshold_pct=80,
        critical_threshold_pct=100,
    )
    db.add(shop_budget)
    db.flush()
    db.add(
        BudgetCategory(
            budget_id=shop_budget.id,
            user_id=demo_user.id,
            category_id=shop_cat.id,
            month_date=curr_month,
            allocated_amount=Decimal("5000.00"),
        )
    )

    # Recurring transaction rules
    next_month = _shift_month_start(curr_month, 1)
    db.add(
        RecurringTransaction(
            user_id=demo_user.id,
            category_id=cat_map[("expense", "Rent")].id,
            title="Apartment Rent",
            amount=Decimal("24000.00"),
            type="expense",
            frequency="monthly",
            start_date=curr_month + timedelta(days=2),
            next_run_date=next_month + timedelta(days=2),
            payment_method="Bank Transfer",
            description="Recurring monthly rent",
            status="active",
        )
    )
    db.add(
        RecurringTransaction(
            user_id=demo_user.id,
            category_id=cat_map[("income", "Salary")].id,
            title="Monthly Tech Salary",
            amount=Decimal("95000.00"),
            type="income",
            frequency="monthly",
            start_date=curr_month,
            next_run_date=next_month,
            payment_method="Bank Transfer",
            description="Recurring salary credit",
            status="active",
        )
    )

    db.flush()
    BudgetService(db).evaluate_budgets_for_month(demo_user, curr_month)
    db.add(
        Notification(
            user_id=demo_user.id,
            title="Welcome to SmartSpend Demo",
            message="You are viewing the local demo account with 6 months of sample INR transactions.",
            notification_type="system",
            dedup_key="demo-welcome",
        )
    )
    db.commit()
    return demo_user


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed SmartSpend database")
    parser.add_argument("--demo", action="store_true", help="Also seed the demo account")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        ensure_system_categories(db)
        print("System default categories verified.")
        if args.demo:
            user = seed_demo_account(db)
            print(f"Demo account ready: {user.email}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
