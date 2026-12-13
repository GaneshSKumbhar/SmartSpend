from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.adapters.email import get_email_adapter
from app.core.logging import get_logger
from app.db.models import Notification, User
from app.repositories.notification_repo import NotificationRepository
from app.schemas.notification import NotificationListResponse, NotificationResponse

logger = get_logger("smartspend.notifications")


class NotificationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = NotificationRepository(db)

    def create_notification(
        self,
        user: User,
        *,
        title: str,
        message: str,
        notification_type: str,
        dedup_key: str | None = None,
        send_external: bool = True,
    ) -> Notification | None:
        if dedup_key and self.repo.exists_by_dedup_key(user.id, dedup_key):
            return None

        notification = Notification(
            user_id=user.id,
            title=title,
            message=message,
            notification_type=notification_type,
            dedup_key=dedup_key,
        )
        self.repo.create(notification)

        if send_external and user.email_notifications_enabled:
            result = get_email_adapter().send_email(
                to_email=user.email,
                subject=f"[SmartSpend] {title}",
                body_text=message,
            )
            if not result.sent:
                logger.info(
                    "External notification skipped or unconfigured",
                    extra={"extra_fields": {"provider": result.provider, "detail": result.detail}},
                )

        return notification

    def list_notifications(
        self, user_id: str, unread_only: bool = False
    ) -> NotificationListResponse:
        items = self.repo.list_for_user(user_id, unread_only=unread_only)
        unread_count = self.repo.count_unread(user_id)
        total = self.repo.count_all(user_id)
        return NotificationListResponse(
            items=[NotificationResponse.model_validate(item) for item in items],
            unread_count=unread_count,
            total=total,
        )

    def mark_read(self, user_id: str, notification_id: str) -> NotificationResponse:
        item = self.repo.get_by_id(user_id, notification_id)
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found.",
            )
        if not item.is_read:
            item.is_read = True
            item.read_at = datetime.now(UTC)
            self.db.commit()
            self.db.refresh(item)
        return NotificationResponse.model_validate(item)

    def mark_all_read(self, user_id: str) -> int:
        updated = self.repo.mark_all_read(user_id, datetime.now(UTC))
        self.db.commit()
        return updated
