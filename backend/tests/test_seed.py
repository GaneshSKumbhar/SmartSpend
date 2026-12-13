from sqlalchemy import select

from app.core.security import hash_password
from app.db.models import Transaction, User
from app.db.seed import seed_demo_account


def test_demo_seed_isolated_from_real_users(db_session):
    real_user = User(
        email="real@example.com",
        full_name="Real User",
        password_hash=hash_password("RealPass123"),
        is_demo=False,
    )
    db_session.add(real_user)
    db_session.commit()

    demo_user = seed_demo_account(db_session)
    assert demo_user.is_demo is True
    assert demo_user.email == "demo@smartspend.app"

    demo_txs = db_session.scalars(
        select(Transaction).where(Transaction.user_id == demo_user.id)
    ).all()
    real_txs = db_session.scalars(
        select(Transaction).where(Transaction.user_id == real_user.id)
    ).all()

    assert len(demo_txs) > 10
    assert len(real_txs) == 0

    # Idempotent second run
    demo_user2 = seed_demo_account(db_session)
    assert demo_user2.id == demo_user.id
