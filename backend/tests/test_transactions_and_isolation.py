from datetime import date

from tests.conftest import get_category_id, register_and_login


def test_transaction_crud_filtering_and_validation(client):
    auth = register_and_login(client, email="tx@example.com")
    headers = auth["headers"]
    food_id = get_category_id(client, headers, "Food", "expense")
    salary_id = get_category_id(client, headers, "Salary", "income")

    # Invalid negative amount rejected
    bad_amt = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Negative",
            "amount": "-50.00",
            "type": "expense",
            "category_id": food_id,
            "transaction_date": "2026-12-01",
            "payment_method": "UPI",
        },
    )
    assert bad_amt.status_code == 422

    # Mismatched category type rejected
    bad_cat = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Mismatch",
            "amount": "100.00",
            "type": "expense",
            "category_id": salary_id,
            "transaction_date": "2026-12-01",
            "payment_method": "UPI",
        },
    )
    assert bad_cat.status_code == 400

    # Invalid date year rejected
    bad_date = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Ancient",
            "amount": "100.00",
            "type": "expense",
            "category_id": food_id,
            "transaction_date": "1800-01-01",
            "payment_method": "UPI",
        },
    )
    assert bad_date.status_code == 422

    # Create income & expense
    inc = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "December Salary",
            "amount": "50000.25",
            "type": "income",
            "category_id": salary_id,
            "transaction_date": "2026-12-01",
            "payment_method": "Bank Transfer",
        },
    )
    assert inc.status_code == 201
    assert inc.json()["amount"] == "50000.25"

    exp = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Dinner Bistro",
            "amount": "1249.75",
            "type": "expense",
            "category_id": food_id,
            "transaction_date": "2026-12-05",
            "payment_method": "UPI",
            "notes": "Team dinner",
        },
    )
    assert exp.status_code == 201
    exp_id = exp.json()["id"]

    # Search & type filter
    listed = client.get("/api/v1/transactions?search=Bistro&type=expense", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == exp_id

    # Update transaction
    upd = client.put(
        f"/api/v1/transactions/{exp_id}",
        headers=headers,
        json={"amount": "1500.00", "title": "Updated Dinner"},
    )
    assert upd.status_code == 200
    assert upd.json()["amount"] == "1500.00"
    assert upd.json()["title"] == "Updated Dinner"

    # Delete transaction
    d_res = client.delete(f"/api/v1/transactions/{exp_id}", headers=headers)
    assert d_res.status_code == 200
    assert client.get(f"/api/v1/transactions/{exp_id}", headers=headers).status_code == 404


def test_cross_user_ownership_isolation(client):
    user_a = register_and_login(client, email="usera@example.com")
    user_b = register_and_login(client, email="userb@example.com")

    food_id = get_category_id(client, user_a["headers"], "Food", "expense")

    # User A creates transaction, category, budget, recurring rule, receipt
    tx_a = client.post(
        "/api/v1/transactions",
        headers=user_a["headers"],
        json={
            "title": "User A Private Coffee",
            "amount": "250.00",
            "type": "expense",
            "category_id": food_id,
            "transaction_date": date.today().isoformat(),
            "payment_method": "UPI",
        },
    ).json()

    cat_a = client.post(
        "/api/v1/categories",
        headers=user_a["headers"],
        json={"name": "A Custom", "type": "expense", "color": "#112233", "icon": "star"},
    ).json()

    budget_a = client.post(
        "/api/v1/budgets",
        headers=user_a["headers"],
        json={
            "month": date.today().strftime("%Y-%m"),
            "is_overall": True,
            "amount_limit": "5000.00",
        },
    ).json()

    rec_a = client.post(
        "/api/v1/recurring",
        headers=user_a["headers"],
        json={
            "title": "User A Subscription",
            "amount": "199.00",
            "type": "expense",
            "category_id": food_id,
            "frequency": "monthly",
            "start_date": date.today().isoformat(),
        },
    ).json()

    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00"
    receipt_a = client.post(
        f"/api/v1/transactions/{tx_a['id']}/receipts",
        headers=user_a["headers"],
        files={"file": ("bill.png", png_bytes, "image/png")},
    ).json()

    # User B MUST NOT access any of User A's resources
    b_hdrs = user_b["headers"]
    assert client.get(f"/api/v1/transactions/{tx_a['id']}", headers=b_hdrs).status_code == 404
    assert (
        client.put(
            f"/api/v1/transactions/{tx_a['id']}", headers=b_hdrs, json={"title": "Hacked"}
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/transactions/{tx_a['id']}", headers=b_hdrs).status_code == 404
    assert (
        client.patch(
            f"/api/v1/categories/{cat_a['id']}", headers=b_hdrs, json={"name": "Hacked"}
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/categories/{cat_a['id']}", headers=b_hdrs).status_code == 404
    assert (
        client.patch(
            f"/api/v1/budgets/{budget_a['id']}", headers=b_hdrs, json={"amount_limit": "1.00"}
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/budgets/{budget_a['id']}", headers=b_hdrs).status_code == 404
    assert client.post(f"/api/v1/recurring/{rec_a['id']}/pause", headers=b_hdrs).status_code == 404
    assert (
        client.get(f"/api/v1/receipts/{receipt_a['id']}/download", headers=b_hdrs).status_code
        == 404
    )
    assert client.delete(f"/api/v1/receipts/{receipt_a['id']}", headers=b_hdrs).status_code == 404


def test_custom_category_safe_reassignment_on_delete(client):
    auth = register_and_login(client, email="cat@example.com")
    headers = auth["headers"]
    other_food_id = get_category_id(client, headers, "Food", "expense")

    custom = client.post(
        "/api/v1/categories",
        headers=headers,
        json={"name": "Coffee Shops", "type": "expense", "color": "#a855f7", "icon": "coffee"},
    ).json()

    tx = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Latte",
            "amount": "180.00",
            "type": "expense",
            "category_id": custom["id"],
            "transaction_date": "2026-12-02",
            "payment_method": "UPI",
        },
    ).json()

    # Delete without reassignment must fail with 409 Conflict
    blocked = client.delete(f"/api/v1/categories/{custom['id']}", headers=headers)
    assert blocked.status_code == 409

    # Delete with reassignment moves transaction to Food
    ok = client.delete(
        f"/api/v1/categories/{custom['id']}?reassign_to_category_id={other_food_id}",
        headers=headers,
    )
    assert ok.status_code == 200

    reassigned_tx = client.get(f"/api/v1/transactions/{tx['id']}", headers=headers).json()
    assert reassigned_tx["category_id"] == other_food_id
