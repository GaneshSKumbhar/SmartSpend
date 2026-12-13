from abc import ABC, abstractmethod

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("smartspend.metrics")


class MetricsAdapter(ABC):
    @abstractmethod
    def record_count(self, metric_name: str, value: float = 1.0, unit: str = "Count") -> None:
        raise NotImplementedError


class LogMetricsAdapter(MetricsAdapter):
    def record_count(self, metric_name: str, value: float = 1.0, unit: str = "Count") -> None:
        logger.debug(
            "Metric recorded",
            extra={"extra_fields": {"metric": metric_name, "value": value, "unit": unit}},
        )


class CloudWatchMetricsAdapter(MetricsAdapter):
    def __init__(self, namespace: str, region: str) -> None:
        import boto3

        self.namespace = namespace
        self.client = boto3.client("cloudwatch", region_name=region)

    def record_count(self, metric_name: str, value: float = 1.0, unit: str = "Count") -> None:
        try:
            self.client.put_metric_data(
                Namespace=self.namespace,
                MetricData=[
                    {
                        "MetricName": metric_name,
                        "Value": value,
                        "Unit": unit,
                    }
                ],
            )
        except Exception as exc:
            logger.warning(
                "Failed to emit CloudWatch metric",
                extra={"extra_fields": {"metric": metric_name, "error": str(exc)}},
            )


def get_metrics_adapter() -> MetricsAdapter:
    settings = get_settings()
    if settings.app_mode == "aws":
        return CloudWatchMetricsAdapter(
            namespace=settings.cloudwatch_metrics_namespace,
            region=settings.aws_region,
        )
    return LogMetricsAdapter()
