from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "SmartSpend"
    app_env: str = "local"
    app_mode: Literal["local", "aws"] = "local"
    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+psycopg2://smartspend:smartspend_dev_password_change_me@localhost:5432/smartspend"

    secret_key: str = "dev-only-replace-with-64-char-random-hex-secret-key"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    password_reset_expire_minutes: int = 30

    frontend_url: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    default_currency: str = "INR"
    default_timezone: str = "Asia/Kolkata"

    storage_backend: Literal["local", "s3"] = "local"
    local_storage_path: str = "./storage/receipts"
    max_receipt_size_bytes: int = 5 * 1024 * 1024  # 5 MB

    email_backend: Literal["console", "smtp", "sns"] = "console"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    smtp_from_email: str = "noreply@smartspend.local"

    aws_region: str = "ap-south-1"
    s3_bucket_name: str = ""
    s3_presigned_expire_seconds: int = 300
    sns_topic_arn: str = ""
    cloudwatch_log_group: str = "/smartspend/backend"
    cloudwatch_metrics_namespace: str = "SmartSpend"

    rate_limit_enabled: bool = True
    auth_rate_limit_requests: int = 20
    auth_rate_limit_window_seconds: int = 60

    @field_validator("cors_origins")
    @classmethod
    def validate_cors(cls, v: str) -> str:
        return v.strip()

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
