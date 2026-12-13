import smtplib
from abc import ABC, abstractmethod
from dataclasses import dataclass
from email.message import EmailMessage

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("smartspend.email")


@dataclass
class EmailDispatchResult:
    sent: bool
    provider: str
    detail: str


class EmailAdapter(ABC):
    @abstractmethod
    def send_email(self, to_email: str, subject: str, body_text: str) -> EmailDispatchResult:
        raise NotImplementedError


class ConsoleEmailAdapter(EmailAdapter):
    def send_email(self, to_email: str, subject: str, body_text: str) -> EmailDispatchResult:
        banner = (
            f"\n{'=' * 72}\n"
            f"[SmartSpend Local Email Console Adapter]\n"
            f"To: {to_email}\n"
            f"Subject: {subject}\n"
            f"{'-' * 72}\n"
            f"{body_text}\n"
            f"{'=' * 72}\n"
        )
        print(banner, flush=True)
        logger.info(
            "Email logged to local console",
            extra={"extra_fields": {"provider": "console", "subject": subject}},
        )
        return EmailDispatchResult(
            sent=True,
            provider="console",
            detail="Logged to local development console",
        )


class SMTPEmailAdapter(EmailAdapter):
    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        from_email: str,
        use_tls: bool = True,
    ) -> None:
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.from_email = from_email
        self.use_tls = use_tls

    def send_email(self, to_email: str, subject: str, body_text: str) -> EmailDispatchResult:
        if not self.host:
            logger.warning("SMTP_HOST is not configured; email was not sent")
            return EmailDispatchResult(
                sent=False,
                provider="smtp",
                detail="SMTP provider is not configured (SMTP_HOST missing)",
            )
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self.from_email
        msg["To"] = to_email
        msg.set_content(body_text)

        with smtplib.SMTP(self.host, self.port, timeout=15) as server:
            if self.use_tls:
                server.starttls()
            if self.username and self.password:
                server.login(self.username, self.password)
            server.send_message(msg)

        logger.info(
            "Email sent via SMTP",
            extra={"extra_fields": {"provider": "smtp", "subject": subject}},
        )
        return EmailDispatchResult(sent=True, provider="smtp", detail="Delivered via SMTP")


class SNSEmailAdapter(EmailAdapter):
    def __init__(self, topic_arn: str, region: str) -> None:
        self.topic_arn = topic_arn
        self.region = region

    def send_email(self, to_email: str, subject: str, body_text: str) -> EmailDispatchResult:
        if not self.topic_arn:
            logger.warning("SNS_TOPIC_ARN is not configured; notification not published")
            return EmailDispatchResult(
                sent=False,
                provider="sns",
                detail="Amazon SNS topic ARN is not configured",
            )
        import boto3

        client = boto3.client("sns", region_name=self.region)
        client.publish(
            TopicArn=self.topic_arn,
            Subject=subject[:100],
            Message=f"Recipient: {to_email}\n\n{body_text}",
        )
        logger.info(
            "Notification published to Amazon SNS",
            extra={"extra_fields": {"provider": "sns", "subject": subject}},
        )
        return EmailDispatchResult(sent=True, provider="sns", detail="Published to Amazon SNS")


def get_email_adapter() -> EmailAdapter:
    settings = get_settings()
    if settings.email_backend == "smtp":
        return SMTPEmailAdapter(
            host=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_user,
            password=settings.smtp_password,
            from_email=settings.smtp_from_email,
            use_tls=settings.smtp_use_tls,
        )
    if settings.email_backend == "sns":
        return SNSEmailAdapter(topic_arn=settings.sns_topic_arn, region=settings.aws_region)
    return ConsoleEmailAdapter()
