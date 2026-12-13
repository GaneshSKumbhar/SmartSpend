"""Initial SmartSpend PostgreSQL schema

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-12-13
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("default_currency", sa.String(10), nullable=False, server_default="INR"),
        sa.Column("timezone", sa.String(64), nullable=False, server_default="Asia/Kolkata"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("notify_budget_warnings", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notify_budget_exceeded", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notify_recurring_reminders", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("email_notifications_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])
    op.create_index("ix_refresh_tokens_token_hash", "refresh_tokens", ["token_hash"], unique=True)

    op.create_table(
        "password_reset_tokens",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])
    op.create_index("ix_password_reset_tokens_token_hash", "password_reset_tokens", ["token_hash"], unique=True)

    op.create_table(
        "categories",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("name", sa.String(60), nullable=False),
        sa.Column("type", sa.String(16), nullable=False),
        sa.Column("color", sa.String(16), nullable=False, server_default="#0d9488"),
        sa.Column("icon", sa.String(40), nullable=False, server_default="tag"),
        sa.Column("is_system_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "name", "type", name="uq_categories_user_name_type"),
    )
    op.create_index("ix_categories_user_id", "categories", ["user_id"])
    op.create_index("ix_categories_user_type", "categories", ["user_id", "type"])

    op.create_table(
        "recurring_transactions",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category_id", sa.Uuid(as_uuid=False), sa.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(140), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("type", sa.String(16), nullable=False),
        sa.Column("frequency", sa.String(16), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("next_run_date", sa.Date(), nullable=False),
        sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("payment_method", sa.String(40), nullable=False, server_default="Auto-Debit"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(16), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_recurring_positive_amount"),
        sa.CheckConstraint("type IN ('income', 'expense')", name="ck_recurring_valid_type"),
        sa.CheckConstraint("frequency IN ('weekly', 'monthly', 'yearly')", name="ck_recurring_valid_frequency"),
        sa.CheckConstraint("status IN ('active', 'paused', 'cancelled')", name="ck_recurring_valid_status"),
    )
    op.create_index("ix_recurring_transactions_user_id", "recurring_transactions", ["user_id"])
    op.create_index("ix_recurring_user_status_next", "recurring_transactions", ["user_id", "status", "next_run_date"])

    op.create_table(
        "transactions",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category_id", sa.Uuid(as_uuid=False), sa.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("recurring_transaction_id", sa.Uuid(as_uuid=False), sa.ForeignKey("recurring_transactions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(140), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("type", sa.String(16), nullable=False),
        sa.Column("transaction_date", sa.Date(), nullable=False),
        sa.Column("payment_method", sa.String(40), nullable=False, server_default="UPI"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_transactions_positive_amount"),
        sa.CheckConstraint("type IN ('income', 'expense')", name="ck_transactions_valid_type"),
    )
    op.create_index("ix_transactions_user_id", "transactions", ["user_id"])
    op.create_index("ix_transactions_category_id", "transactions", ["category_id"])
    op.create_index("ix_transactions_transaction_date", "transactions", ["transaction_date"])
    op.create_index("ix_transactions_user_date", "transactions", ["user_id", "transaction_date"])
    op.create_index("ix_transactions_user_category", "transactions", ["user_id", "category_id"])
    op.create_index("ix_transactions_user_type_date", "transactions", ["user_id", "type", "transaction_date"])

    op.create_table(
        "recurring_executions",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("recurring_transaction_id", sa.Uuid(as_uuid=False), sa.ForeignKey("recurring_transactions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("transaction_id", sa.Uuid(as_uuid=False), sa.ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("occurrence_date", sa.Date(), nullable=False),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("recurring_transaction_id", "occurrence_date", name="uq_recurring_executions_rec_date"),
    )

    op.create_table(
        "budgets",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("month_date", sa.Date(), nullable=False),
        sa.Column("is_overall", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("scope_key", sa.String(64), nullable=False),
        sa.Column("amount_limit", sa.Numeric(14, 2), nullable=False),
        sa.Column("warning_threshold_pct", sa.Integer(), nullable=False, server_default="80"),
        sa.Column("critical_threshold_pct", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount_limit > 0", name="ck_budgets_positive_limit"),
        sa.CheckConstraint("warning_threshold_pct >= 1 AND warning_threshold_pct <= 100", name="ck_budgets_warning_pct"),
        sa.CheckConstraint("critical_threshold_pct >= 1 AND critical_threshold_pct <= 200", name="ck_budgets_critical_pct"),
        sa.UniqueConstraint("user_id", "month_date", "scope_key", name="uq_budgets_user_month_scope"),
    )
    op.create_index("ix_budgets_user_id", "budgets", ["user_id"])
    op.create_index("ix_budgets_user_month", "budgets", ["user_id", "month_date"])

    op.create_table(
        "budget_categories",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("budget_id", sa.Uuid(as_uuid=False), sa.ForeignKey("budgets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category_id", sa.Uuid(as_uuid=False), sa.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("month_date", sa.Date(), nullable=False),
        sa.Column("allocated_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("allocated_amount > 0", name="ck_budget_categories_positive_amount"),
        sa.UniqueConstraint("user_id", "month_date", "category_id", name="uq_budget_categories_user_month_cat"),
    )
    op.create_index("ix_budget_categories_user_id", "budget_categories", ["user_id"])
    op.create_index("ix_budget_categories_category_id", "budget_categories", ["category_id"])
    op.create_index("ix_budget_categories_user_month", "budget_categories", ["user_id", "month_date"])

    op.create_table(
        "receipts",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("transaction_id", sa.Uuid(as_uuid=False), sa.ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("storage_key", sa.String(512), nullable=False),
        sa.Column("storage_backend", sa.String(16), nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_receipts_user_id", "receipts", ["user_id"])
    op.create_index("ix_receipts_transaction_id", "receipts", ["transaction_id"])
    op.create_index("ix_receipts_storage_key", "receipts", ["storage_key"], unique=True)
    op.create_index("ix_receipts_user_tx", "receipts", ["user_id", "transaction_id"])

    op.create_table(
        "notifications",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("notification_type", sa.String(40), nullable=False),
        sa.Column("dedup_key", sa.String(128), nullable=True),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_index("ix_notifications_dedup_key", "notifications", ["dedup_key"])
    op.create_index("ix_notifications_user_read", "notifications", ["user_id", "is_read", "created_at"])


def downgrade() -> None:
    op.drop_table("notifications")
    op.drop_table("receipts")
    op.drop_table("budget_categories")
    op.drop_table("budgets")
    op.drop_table("recurring_executions")
    op.drop_table("transactions")
    op.drop_table("recurring_transactions")
    op.drop_table("categories")
    op.drop_table("password_reset_tokens")
    op.drop_table("refresh_tokens")
    op.drop_table("users")
