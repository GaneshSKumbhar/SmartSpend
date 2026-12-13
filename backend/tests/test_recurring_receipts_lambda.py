from datetime import date, timedelta

from app.lambda_handlers.monthly_summary import run_monthly_summary_job
from tests.conftest import get_category_id, register_and_login


def test_recurring_idempotency_pause_resume_cancel(client):
    auth = register_and_login(client, email="rec@example.com")
    headers = auth["headers"]
    rent_id = get_category_id(client, headers, "Rent", "expense")

    start = date.today() - timedelta(days=14)
    rule = client.post(
        "/api/v1/recurring",
        headers=headers,
        json={
            "title": "Weekly Hostel Fee",
            "amount": "1500.00",
            "type": "expense",
            "category_id": rent_id,
            "frequency": "weekly",
            "start_date": start.isoformat(),
            "payment_method": "Auto-Debit",
        },
    )
    assert rule.status_code == 201
    rec_id = rule.json()["id"]

    # Process due up to today -> should create 3 occurrences (start, start+7, start+14)
    proc1 = client.post(
        f"/api/v1/recurring/process?as_of_date={date.today().isoformat()}",
        headers=headers,
    )
    assert proc1.status_code == 200
    assert proc1.json()["processed_count"] == 3

    # Running again for the same date MUST NOT duplicate transactions
    proc2 = client.post(
        f"/api/v1/recurring/process?as_of_date={date.today().isoformat()}",
        headers=headers,
    )
    assert proc2.status_code == 200
    assert proc2.json()["processed_count"] == 0

    tx_list = client.get("/api/v1/transactions", headers=headers).json()
    assert tx_list["total"] == 3

    # Pause -> Resume -> Cancel
    assert (
        client.post(f"/api/v1/recurring/{rec_id}/pause", headers=headers).json()["status"]
        == "paused"
    )
    assert (
        client.post(f"/api/v1/recurring/{rec_id}/resume", headers=headers).json()["status"]
        == "active"
    )
    assert (
        client.post(f"/api/v1/recurring/{rec_id}/cancel", headers=headers).json()["status"]
        == "cancelled"
    )
    assert client.post(f"/api/v1/recurring/{rec_id}/resume", headers=headers).status_code == 400


def test_receipt_upload_mime_validation_download_and_delete(client):
    auth = register_and_login(client, email="receipt@example.com")
    headers = auth["headers"]
    food_id = get_category_id(client, headers, "Food", "expense")

    tx = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Lunch",
            "amount": "320.00",
            "type": "expense",
            "category_id": food_id,
            "transaction_date": date.today().isoformat(),
            "payment_method": "UPI",
        },
    ).json()

    # Reject invalid MIME / executable
    bad = client.post(
        f"/api/v1/transactions/{tx['id']}/receipts",
        headers=headers,
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/x-msdownload")},
    )
    assert bad.status_code == 400

    # Reject spoofed MIME with mismatched magic bytes
    spoofed = client.post(
        f"/api/v1/transactions/{tx['id']}/receipts",
        headers=headers,
        files={"file": ("fake.pdf", b"not a real pdf", "application/pdf")},
    )
    assert spoofed.status_code == 400

    # Valid PDF upload with untrusted path-traversal filename
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n"
    up = client.post(
        f"/api/v1/transactions/{tx['id']}/receipts",
        headers=headers,
        files={"file": ("../../etc/passwd.pdf", pdf_bytes, "application/pdf")},
    )
    assert up.status_code == 201
    receipt_id = up.json()["id"]
    assert ".." not in up.json()["original_filename"]

    dl = client.get(f"/api/v1/receipts/{receipt_id}/download", headers=headers)
    assert dl.status_code == 200
    assert dl.content == pdf_bytes

    del_res = client.delete(f"/api/v1/receipts/{receipt_id}", headers=headers)
    assert del_res.status_code == 200
    assert client.get(f"/api/v1/receipts/{receipt_id}/download", headers=headers).status_code == 404


def test_lambda_monthly_summary_idempotency(client, db_session):
    auth = register_and_login(client, email="lambda@example.com")
    headers = auth["headers"]
    salary_id = get_category_id(client, headers, "Salary", "income")

    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Salary",
            "amount": "40000.00",
            "type": "income",
            "category_id": salary_id,
            "transaction_date": date.today().isoformat(),
            "payment_method": "Bank Transfer",
        },
    )

    target = date(date.today().year, date.today().month, 1)
    run1 = run_monthly_summary_job(db_session, target_month=target, process_recurring=False)
    assert run1["summaries_created"] == 1

    # Second run for same month must be idempotent
    run2 = run_monthly_summary_job(db_session, target_month=target, process_recurring=False)
    assert run2["summaries_created"] == 0
