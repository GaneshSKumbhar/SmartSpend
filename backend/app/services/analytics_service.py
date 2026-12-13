import csv
import io
from collections import defaultdict
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.db.models import User
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.analytics import (
    AnalyticsInsights,
    AnalyticsResponse,
    BudgetUtilizationItem,
    TopCategoryItem,
)
from app.schemas.dashboard import CategoryBreakdownItem, MonthlyComparisonPoint
from app.services.budget_service import BudgetService


def _month_iter(start_d: date, end_d: date) -> list[date]:
    months: list[date] = []
    cur_y, cur_m = start_d.year, start_d.month
    while (cur_y, cur_m) <= (end_d.year, end_d.month):
        months.append(date(cur_y, cur_m, 1))
        if cur_m == 12:
            cur_y += 1
            cur_m = 1
        else:
            cur_m += 1
    return months


class AnalyticsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.tx_repo = TransactionRepository(db)
        self.budget_service = BudgetService(db)

    def _default_range(self, user: User) -> tuple[date, date]:
        today = datetime.now(ZoneInfo(user.timezone)).date()
        # Default 6 months ending today
        start_month = today.month - 5
        start_year = today.year
        if start_month <= 0:
            start_month += 12
            start_year -= 1
        return date(start_year, start_month, 1), today

    def get_analytics(
        self,
        user: User,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> AnalyticsResponse:
        if start_date is None or end_date is None:
            def_s, def_e = self._default_range(user)
            start_date = start_date or def_s
            end_date = end_date or def_e
        if start_date > end_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="start_date cannot be after end_date.",
            )

        txs = self.tx_repo.list_in_range(user.id, start_date, end_date)
        total_income = Decimal("0.00")
        total_expenses = Decimal("0.00")
        monthly_map: dict[str, dict[str, Decimal]] = defaultdict(
            lambda: {"income": Decimal("0.00"), "expense": Decimal("0.00")}
        )
        cat_map: dict[str, dict] = {}

        for tx in txs:
            amt = Decimal(str(tx.amount)).quantize(Decimal("0.01"))
            m_key = tx.transaction_date.strftime("%Y-%m")
            if tx.type == "income":
                total_income += amt
                monthly_map[m_key]["income"] += amt
            else:
                total_expenses += amt
                monthly_map[m_key]["expense"] += amt
                cid = tx.category_id
                if cid not in cat_map:
                    cat_map[cid] = {
                        "category_id": cid,
                        "category_name": tx.category.name if tx.category else "Other",
                        "color": tx.category.color if tx.category else "#64748b",
                        "amount": Decimal("0.00"),
                        "count": 0,
                    }
                cat_map[cid]["amount"] += amt
                cat_map[cid]["count"] += 1

        total_income = total_income.quantize(Decimal("0.01"))
        total_expenses = total_expenses.quantize(Decimal("0.01"))
        net_savings = (total_income - total_expenses).quantize(Decimal("0.01"))

        monthly_series: list[MonthlyComparisonPoint] = []
        for m_date in _month_iter(start_date, end_date):
            m_key = m_date.strftime("%Y-%m")
            inc = monthly_map[m_key]["income"].quantize(Decimal("0.01"))
            exp = monthly_map[m_key]["expense"].quantize(Decimal("0.01"))
            monthly_series.append(
                MonthlyComparisonPoint(
                    month=m_key,
                    label=m_date.strftime("%b %Y"),
                    income=inc,
                    expense=exp,
                    savings=(inc - exp).quantize(Decimal("0.01")),
                )
            )

        # Yearly trend for end_date's calendar year
        year_start = date(end_date.year, 1, 1)
        year_end = date(end_date.year, 12, 31)
        year_txs = self.tx_repo.list_in_range(user.id, year_start, year_end)
        year_buckets: dict[str, dict[str, Decimal]] = defaultdict(
            lambda: {"income": Decimal("0.00"), "expense": Decimal("0.00")}
        )
        for tx in year_txs:
            year_buckets[tx.transaction_date.strftime("%Y-%m")][tx.type] += Decimal(
                str(tx.amount)
            ).quantize(Decimal("0.01"))

        yearly_trend: list[MonthlyComparisonPoint] = []
        for m in range(1, 13):
            m_date = date(end_date.year, m, 1)
            m_key = m_date.strftime("%Y-%m")
            inc = year_buckets[m_key]["income"].quantize(Decimal("0.01"))
            exp = year_buckets[m_key]["expense"].quantize(Decimal("0.01"))
            yearly_trend.append(
                MonthlyComparisonPoint(
                    month=m_key,
                    label=m_date.strftime("%b"),
                    income=inc,
                    expense=exp,
                    savings=(inc - exp).quantize(Decimal("0.01")),
                )
            )

        sorted_cats = sorted(cat_map.values(), key=lambda x: x["amount"], reverse=True)
        category_distribution: list[CategoryBreakdownItem] = []
        top_spending_categories: list[TopCategoryItem] = []

        for entry in sorted_cats:
            pct = (
                ((entry["amount"] / total_expenses) * Decimal("100")).quantize(
                    Decimal("0.1"), rounding=ROUND_HALF_UP
                )
                if total_expenses > Decimal("0.00")
                else Decimal("0.0")
            )
            category_distribution.append(
                CategoryBreakdownItem(
                    category_id=entry["category_id"],
                    category_name=entry["category_name"],
                    color=entry["color"],
                    amount=entry["amount"].quantize(Decimal("0.01")),
                    percentage=pct,
                )
            )
            top_spending_categories.append(
                TopCategoryItem(
                    category_id=entry["category_id"],
                    category_name=entry["category_name"],
                    color=entry["color"],
                    amount=entry["amount"].quantize(Decimal("0.01")),
                    transaction_count=entry["count"],
                    share_pct=pct,
                )
            )

        # Budget utilization across months in range
        all_budgets = self.budget_service.list_budgets(user.id)
        range_months = {m.strftime("%Y-%m") for m in _month_iter(start_date, end_date)}
        budget_utilization = [
            BudgetUtilizationItem(
                budget_id=b.id,
                label="Overall Budget" if b.is_overall else (b.category_name or "Category"),
                month=b.month,
                allocated=b.amount_limit,
                spent=b.spent_amount,
                remaining=b.remaining_amount,
                utilization_pct=b.percentage_used,
                status=b.status,
            )
            for b in all_budgets
            if b.month in range_months
        ]

        # Real computed insights
        highest_cat = top_spending_categories[0].category_name if top_spending_categories else None
        highest_amt = (
            top_spending_categories[0].amount if top_spending_categories else Decimal("0.00")
        )

        mom_change: Decimal | None = None
        if len(monthly_series) >= 2:
            prev_exp = monthly_series[-2].expense
            curr_exp = monthly_series[-1].expense
            if prev_exp > Decimal("0.00"):
                mom_change = (((curr_exp - prev_exp) / prev_exp) * Decimal("100")).quantize(
                    Decimal("0.1"), rounding=ROUND_HALF_UP
                )

        avg_savings = (
            (net_savings / Decimal(len(monthly_series))).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            if monthly_series
            else Decimal("0.00")
        )

        if len(monthly_series) < 2:
            savings_trend = "insufficient_data"
        elif monthly_series[-1].savings > monthly_series[-2].savings:
            savings_trend = "improving"
        elif monthly_series[-1].savings < monthly_series[-2].savings:
            savings_trend = "declining"
        else:
            savings_trend = "stable"

        insights = AnalyticsInsights(
            highest_expense_category=highest_cat,
            highest_expense_amount=highest_amt,
            month_over_month_expense_change_pct=mom_change,
            average_monthly_savings=avg_savings,
            savings_trend=savings_trend,
            total_transactions_in_range=len(txs),
        )

        return AnalyticsResponse(
            start_date=start_date,
            end_date=end_date,
            currency=user.default_currency,
            total_income=total_income,
            total_expenses=total_expenses,
            net_savings=net_savings,
            monthly_series=monthly_series,
            yearly_trend=yearly_trend,
            category_distribution=category_distribution,
            top_spending_categories=top_spending_categories[:6],
            budget_utilization=budget_utilization,
            insights=insights,
        )

    def export_csv(
        self,
        user: User,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> str:
        analytics = self.get_analytics(user, start_date, end_date)
        txs = self.tx_repo.list_in_range(user.id, analytics.start_date, analytics.end_date)

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "SmartSpend Financial Report",
                f"Account: {user.email}",
                f"Period: {analytics.start_date} to {analytics.end_date}",
                f"Currency: {user.default_currency}",
            ]
        )
        writer.writerow(
            [
                "Summary Totals",
                f"Income: {analytics.total_income}",
                f"Expenses: {analytics.total_expenses}",
                f"Net Savings: {analytics.net_savings}",
            ]
        )
        writer.writerow([])
        writer.writerow(
            ["Date", "Title", "Type", "Category", "Payment Method", "Amount", "Currency", "Notes"]
        )
        for tx in txs:
            writer.writerow(
                [
                    tx.transaction_date.isoformat(),
                    tx.title,
                    tx.type,
                    tx.category.name if tx.category else "Other",
                    tx.payment_method,
                    f"{Decimal(str(tx.amount)):.2f}",
                    user.default_currency,
                    tx.notes or "",
                ]
            )
        return output.getvalue()

    def export_pdf(
        self,
        user: User,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> bytes:
        analytics = self.get_analytics(user, start_date, end_date)
        txs = self.tx_repo.list_in_range(user.id, analytics.start_date, analytics.end_date)

        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=A4,
            leftMargin=16 * mm,
            rightMargin=16 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
        )
        styles = getSampleStyleSheet()
        story = []

        story.append(Paragraph("SmartSpend — Financial Analytics Report", styles["Title"]))
        story.append(
            Paragraph(
                f"Account: {user.full_name} ({user.email}) &nbsp;|&nbsp; "
                f"Period: {analytics.start_date.isoformat()} to {analytics.end_date.isoformat()} &nbsp;|&nbsp; "
                f"Currency: {user.default_currency}",
                styles["Normal"],
            )
        )
        story.append(Spacer(1, 10))

        # Summary Table
        summary_data = [
            ["Metric", "Value"],
            ["Total Income", f"{user.default_currency} {analytics.total_income:.2f}"],
            ["Total Expenses", f"{user.default_currency} {analytics.total_expenses:.2f}"],
            ["Net Savings", f"{user.default_currency} {analytics.net_savings:.2f}"],
            [
                "Top Expense Category",
                f"{analytics.insights.highest_expense_category or 'N/A'} "
                f"({user.default_currency} {analytics.insights.highest_expense_amount:.2f})",
            ],
        ]
        summary_table = Table(summary_data, colWidths=[70 * mm, 100 * mm])
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#f8fafc")],
                    ),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(summary_table)
        story.append(Spacer(1, 14))

        # Category Breakdown
        if analytics.category_distribution:
            story.append(Paragraph("Category Expense Distribution", styles["Heading2"]))
            cat_rows = [["Category", "Amount", "Share (%)"]]
            for item in analytics.category_distribution:
                cat_rows.append(
                    [
                        item.category_name,
                        f"{user.default_currency} {item.amount:.2f}",
                        f"{item.percentage:.1f}%",
                    ]
                )
            cat_table = Table(cat_rows, colWidths=[80 * mm, 55 * mm, 35 * mm])
            cat_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0d9488")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(cat_table)
            story.append(Spacer(1, 14))

        # Transactions Table
        story.append(Paragraph(f"Transactions ({len(txs)})", styles["Heading2"]))
        if txs:
            tx_rows = [["Date", "Title", "Type", "Category", "Amount"]]
            for tx in txs[:200]:
                tx_rows.append(
                    [
                        tx.transaction_date.isoformat(),
                        tx.title[:36],
                        tx.type.capitalize(),
                        (tx.category.name if tx.category else "Other")[:20],
                        f"{Decimal(str(tx.amount)):.2f}",
                    ]
                )
            tx_table = Table(tx_rows, colWidths=[26 * mm, 64 * mm, 22 * mm, 34 * mm, 24 * mm])
            tx_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.HexColor("#f8fafc")],
                        ),
                        ("PADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            story.append(tx_table)
        else:
            story.append(Paragraph("No transactions found in this date range.", styles["Normal"]))

        doc.build(story)
        return buf.getvalue()
