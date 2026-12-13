from datetime import datetime

from pydantic import BaseModel

from app.schemas.common import ORMBase


class NotificationResponse(ORMBase):
    id: str
    title: str
    message: str
    notification_type: str
    is_read: bool
    read_at: datetime | None
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: list[NotificationResponse]
    unread_count: int
    total: int
