from datetime import UTC, datetime, timedelta

from app.core.security import hash_token
from app.db.models import PasswordResetToken
from tests.conftest import register_and_login


def test_register_login_refresh_profile_and_logout(client):
    auth = register_and_login(client, email="user1@example.com")
    headers = auth["headers"]

    # Current user
    me = client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "user1@example.com"
    assert me.json()["default_currency"] == "INR"

    # Update profile
    upd = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"full_name": "Alice Updated", "default_currency": "USD"},
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Alice Updated"
    assert upd.json()["default_currency"] == "USD"

    # Refresh token rotates session
    ref = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": auth["refresh_token"]},
    )
    assert ref.status_code == 200
    new_refresh = ref.json()["refresh_token"]
    assert new_refresh != auth["refresh_token"]

    # Reusing old refresh token must fail
    reused = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": auth["refresh_token"]},
    )
    assert reused.status_code == 401

    # Logout revokes refresh token
    out = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {ref.json()['access_token']}"},
        json={"refresh_token": new_refresh},
    )
    assert out.status_code == 200

    after_logout = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
    assert after_logout.status_code == 401


def test_password_reset_single_use_and_expiry(client, db_session):
    auth = register_and_login(client, email="reset@example.com", password="OldPassword1")
    user_id = auth["user"]["id"]

    # Create known valid reset token
    raw_token = "test-reset-token-1234567890"
    db_session.add(
        PasswordResetToken(
            user_id=user_id,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(UTC) + timedelta(minutes=15),
        )
    )
    db_session.commit()

    # Reset succeeds once
    res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_token, "new_password": "NewPassword2"},
    )
    assert res.status_code == 200

    # Single-use check: second attempt fails
    res2 = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_token, "new_password": "AnotherPass3"},
    )
    assert res2.status_code == 400

    # Old password fails, new password works
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "OldPassword1"},
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "NewPassword2"},
    )
    assert good_login.status_code == 200

    # Expired token check
    expired_raw = "expired-token-1234567890"
    db_session.add(
        PasswordResetToken(
            user_id=user_id,
            token_hash=hash_token(expired_raw),
            expires_at=datetime.now(UTC) - timedelta(minutes=5),
        )
    )
    db_session.commit()
    exp_res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": expired_raw, "new_password": "NewPassword9"},
    )
    assert exp_res.status_code == 400


def test_unauthorized_access_blocked(client):
    assert client.get("/api/v1/transactions").status_code == 401
    assert client.get("/api/v1/dashboard/summary").status_code == 401
    assert client.get("/api/v1/budgets").status_code == 401
    assert client.get("/api/v1/users/me").status_code == 401
