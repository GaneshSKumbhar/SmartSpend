from datetime import date

from tests.conftest import get_category_id, register_and_login


def test_budgets_thresholds_duplicate_prevention_and_notifications(client):
    auth = register_and_login(client, email="budget@example.com")
    headers = auth["headers"]
    food_id = get_category_id(client, headers, "Food", "expense")
    month_str = date.today().strftime("%Y-%m")

    # Create category budget
    b_res = client.post(
        "/api/v1/budgets",
        headers=headers,
        json={
            "month": month_str,
            "is_overall": False,
            "category_id": food_id,
            "amount_limit": "1000.00",
            "warning_threshold_pct": 80,
            "critical_threshold_pct": 100,
        },
    )
    assert b_res.status_code == 201

    # Duplicate budget for same month and category prevented
    dup = client.post(
        "/api/v1/budgets",
        headers=headers,
        json={
            "month": month_str,
            "is_overall": False,
            "category_id": food_id,
            "amount_limit": "2000.00",
        },
    )
    assert dup.status_code == 409

    # Spend 850 (85% -> warning)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Groceries",
            "amount": "850.00",
            "type": "expense",
            "category_id": food_id,
            "transaction_date": date.today().isoformat(),
            "payment_method": "UPI",
        },
    )
    budgets = client.get(f"/api/v1/budgets?month={month_str}", headers=headers).json()
    assert budgets[0]["status"] == "warning"
    assert budgets[0]["spent_amount"] == "850.00"
    assert budgets[0]["remaining_amount"] == "150.00"

    notifs = client.get("/api/v1/notifications", headers=headers).json()
    assert notifs["unread_count"] == 1
    assert notifs["items"][0]["notification_type"] == "budget_warning"

    # Spend another 250 (110% -> exceeded)
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Dining",
            "amount": "250.00",
            "type": "expense",
            "category_id": food_id,
            "transaction_date": date.today().isoformat(),
            "payment_method": "Card",
        },
    )
    notifs2 = client.get("/api/v1/notifications", headers=headers).json()
    assert notifs2["unread_count"] == 2
    types = {n["notification_type"] for n in notifs2["items"]}
    assert types == {"budget_warning", "budget_exceeded"}

    # Mark all read
    mark_all = client.post("/api/v1/notifications/read-all", headers=headers)
    assert mark_all.status_code == 200
    assert client.get("/api/v1/notifications", headers=headers).json()["unread_count"] == 0


def test_dashboard_analytics_and_exports_match_totals(client):
    auth = register_and_login(client, email="analytics@example.com")
    headers = auth["headers"]
    salary_id = get_category_id(client, headers, "Salary", "income")
    food_id = get_category_id(client, headers, "Food", "expense")

    # Empty state first
    empty_dash = client.get(
        "/api/v1/dashboard/summary?period=current_month", headers=headers
    ).json()
    assert empty_dash["has_any_transactions"] is False
    assert empty_dash["current_balance"] == "0.00"

    today_iso = date.today().isoformat()
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Salary",
            "amount": "10000.00",
            "type": "income",
            "category_id": salary_id,
            "transaction_date": today_iso,
            "payment_method": "Bank Transfer",
        },
    )
    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Food",
            "amount": "2500.50",
            "type": "expense",
            "category_id": food_id,
            "transaction_date": today_iso,
            "payment_method": "UPI",
        },
    )

    dash = client.get("/api/v1/dashboard/summary?period=current_month", headers=headers).json()
    assert dash["has_any_transactions"] is True
    assert dash["total_income"] == "10000.00"
    assert dash["total_expenses"] == "2500.50"
    assert dash["net_savings"] == "7499.50"

    analytics = client.get(
        f"/api/v1/analytics?start_date={dash['start_date']}&end_date={dash['end_date']}",
        headers=headers,
    ).json()
    assert analytics["total_income"] == "10000.00"
    assert analytics["total_expenses"] == "2500.50"
    assert analytics["net_savings"] == "7499.50"
    assert analytics["insights"]["highest_expense_category"] == "Food"

    # CSV export
    csv_res = client.get(
        f"/api/v1/analytics/export/csv?start_date={dash['start_date']}&end_date={dash['end_date']}",
        headers=headers,
    )
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Income: 10000.00" in csv_res.text
    assert "Expenses: 2500.50" in csv_res.text

    # PDF export
    pdf_res = client.get(
        f"/api/v1/analytics/export/pdf?start_date={dash['start_date']}&end_date={dash['end_date']}",
        headers=headers,
    )
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")
