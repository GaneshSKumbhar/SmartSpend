from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Notification


class NotificationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_user(
        self, user_id: str, unread_only: bool = False, limit: int = 50
    ) -> list[Notification]:
        stmt = select(Notification).where(Notification.user_id == user_id)
        if unread_only:
            stmt = stmt.where(Notification.is_read.is_(False))
        stmt = stmt.order_by(Notification.created_at.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def count_unread(self, user_id: str) -> int:
        return int(
            self.db.scalar(
                select(func.count(Notification.id)).where(
                    Notification.user_id == user_id,
                    Notification.is_read.is_(False),
                )
            )
            or 0
        )

    def count_all(self, user_id: str) -> int:
        return int(
            self.db.scalar(
                select(func.count(Notification.id)).where(Notification.user_id == user_id)
            )
            or 0
        )

    def get_by_id(self, user_id: str, notification_id: str) -> Notification | None:
        return self.db.scalar(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.user_id == user_id,
            )
        )

    def exists_by_dedup_key(self, user_id: str, dedup_key: str) -> bool:
        found = self.db.scalar(
            select(Notification.id).where(
                Notification.user_id == user_id,
                Notification.dedup_key == dedup_key,
            )
        )
        return found is not None

    def mark_all_read(self, user_id: str, now: datetime) -> int:
        items = self.db.scalars(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.is_read.is_(False),
            )
        ).all()
        for item in items:
            item.is_read = True
            item.read_at = now
        return len(items)

    def create(self, notification: Notification) -> Notification:
        self.db.add(notification)
        self.db.flush()
        return notification
