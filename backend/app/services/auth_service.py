from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.adapters.email import get_email_adapter
from app.adapters.metrics import get_metrics_adapter
from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.security import (
    create_access_token,
    generate_secure_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.db.models import PasswordResetToken, RefreshToken, User
from app.repositories.user_repo import UserRepository
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    NotificationPreferencesUpdate,
    RegisterRequest,
    TokenResponse,
    UserProfileUpdate,
    UserResponse,
)

logger = get_logger("smartspend.auth")


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)
        self.settings = get_settings()

    def _issue_tokens(self, user: User) -> TokenResponse:
        access_token = create_access_token(user.id, user.email)
        raw_refresh = generate_secure_token(48)
        refresh_row = RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=datetime.now(UTC) + timedelta(days=self.settings.refresh_token_expire_days),
        )
        self.repo.create_refresh_token(refresh_row)
        self.db.commit()
        self.db.refresh(user)
        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            expires_in=self.settings.access_token_expire_minutes * 60,
            user=UserResponse.model_validate(user),
        )

    def register(self, payload: RegisterRequest) -> TokenResponse:
        existing = self.repo.get_by_email(payload.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )
        user = User(
            email=payload.email,
            full_name=payload.full_name,
            password_hash=hash_password(payload.password),
            default_currency=payload.default_currency,
            timezone=payload.timezone,
        )
        self.repo.create(user)
        get_metrics_adapter().record_count("UserRegistrations")
        logger.info("User registered", extra={"extra_fields": {"user_id": user.id}})
        return self._issue_tokens(user)

    def login(self, payload: LoginRequest) -> TokenResponse:
        user = self.repo.get_by_email(payload.email)
        if not user or not verify_password(payload.password, user.password_hash):
            get_metrics_adapter().record_count("FailedLogins")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This account has been deactivated.",
            )
        get_metrics_adapter().record_count("SuccessfulLogins")
        logger.info("User logged in", extra={"extra_fields": {"user_id": user.id}})
        return self._issue_tokens(user)

    def refresh(self, raw_refresh_token: str) -> TokenResponse:
        token_row = self.repo.get_refresh_token(hash_token(raw_refresh_token))
        now = datetime.now(UTC)
        if not token_row or token_row.revoked or _as_utc(token_row.expires_at) <= now:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh session expired or invalid. Please log in again.",
            )
        user = self.repo.get_by_id(token_row.user_id)
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account not found or inactive.",
            )
        # Rotate refresh token
        token_row.revoked = True
        return self._issue_tokens(user)

    def logout(self, user_id: str, raw_refresh_token: str | None = None) -> None:
        if raw_refresh_token:
            token_row = self.repo.get_refresh_token(hash_token(raw_refresh_token))
            if token_row and token_row.user_id == user_id:
                token_row.revoked = True
        else:
            self.repo.revoke_all_refresh_tokens(user_id)
        self.db.commit()

    def forgot_password(self, email: str) -> None:
        user = self.repo.get_by_email(email)
        if not user or not user.is_active:
            # Never reveal whether email exists
            return
        now = datetime.now(UTC)
        self.repo.invalidate_unused_reset_tokens(user.id, now)
        raw_token = generate_secure_token(32)
        reset_row = PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=now + timedelta(minutes=self.settings.password_reset_expire_minutes),
        )
        self.repo.create_password_reset_token(reset_row)
        self.db.commit()

        reset_link = f"{self.settings.frontend_url.rstrip('/')}/reset-password?token={raw_token}"
        body = (
            f"Hello {user.full_name},\n\n"
            f"We received a request to reset your SmartSpend password.\n"
            f"Use the link below within {self.settings.password_reset_expire_minutes} minutes:\n\n"
            f"{reset_link}\n\n"
            f"If you did not request this, you can safely ignore this message.\n"
        )
        result = get_email_adapter().send_email(
            to_email=user.email,
            subject="SmartSpend Password Reset Request",
            body_text=body,
        )
        if not result.sent:
            logger.warning(
                "Password reset email could not be delivered",
                extra={"extra_fields": {"provider": result.provider, "detail": result.detail}},
            )

    def reset_password(self, raw_token: str, new_password: str) -> None:
        token_row = self.repo.get_password_reset_token(hash_token(raw_token))
        now = datetime.now(UTC)
        if not token_row or token_row.used_at is not None or _as_utc(token_row.expires_at) <= now:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password reset token is invalid, expired, or already used.",
            )
        user = self.repo.get_by_id(token_row.user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Associated user account no longer exists.",
            )
        token_row.used_at = now
        user.password_hash = hash_password(new_password)
        self.repo.revoke_all_refresh_tokens(user.id)
        self.db.commit()
        logger.info("Password reset completed", extra={"extra_fields": {"user_id": user.id}})

    def update_profile(self, user: User, payload: UserProfileUpdate) -> User:
        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()
        if payload.default_currency is not None:
            user.default_currency = payload.default_currency
        if payload.timezone is not None:
            user.timezone = payload.timezone
        self.db.commit()
        self.db.refresh(user)
        return user

    def change_password(self, user: User, payload: ChangePasswordRequest) -> None:
        if not verify_password(payload.current_password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect.",
            )
        if payload.current_password == payload.new_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must differ from current password.",
            )
        user.password_hash = hash_password(payload.new_password)
        self.repo.revoke_all_refresh_tokens(user.id)
        self.db.commit()

    def update_notification_preferences(
        self, user: User, payload: NotificationPreferencesUpdate
    ) -> User:
        user.notify_budget_warnings = payload.notify_budget_warnings
        user.notify_budget_exceeded = payload.notify_budget_exceeded
        user.notify_recurring_reminders = payload.notify_recurring_reminders
        user.email_notifications_enabled = payload.email_notifications_enabled
        self.db.commit()
        self.db.refresh(user)
        return user
