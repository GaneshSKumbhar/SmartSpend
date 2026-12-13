from abc import ABC, abstractmethod
from pathlib import Path

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("smartspend.storage")


class StorageAdapter(ABC):
    @abstractmethod
    def save_bytes(self, storage_key: str, content: bytes, content_type: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def read_bytes(self, storage_key: str) -> bytes:
        raise NotImplementedError

    @abstractmethod
    def delete(self, storage_key: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def generate_presigned_download_url(self, storage_key: str, filename: str) -> str | None:
        raise NotImplementedError

    @abstractmethod
    def generate_presigned_upload_url(self, storage_key: str, content_type: str) -> str | None:
        raise NotImplementedError


class LocalStorageAdapter(StorageAdapter):
    def __init__(self, base_path: str) -> None:
        self.base_dir = Path(base_path).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_key(self, storage_key: str) -> Path:
        candidate = (self.base_dir / storage_key).resolve()
        if self.base_dir not in candidate.parents and candidate != self.base_dir:
            raise ValueError("Invalid storage key path traversal attempt")
        return candidate

    def save_bytes(self, storage_key: str, content: bytes, content_type: str) -> None:
        target = self._resolve_key(storage_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)

    def read_bytes(self, storage_key: str) -> bytes:
        target = self._resolve_key(storage_key)
        if not target.exists():
            raise FileNotFoundError(f"Receipt object not found: {storage_key}")
        return target.read_bytes()

    def delete(self, storage_key: str) -> None:
        target = self._resolve_key(storage_key)
        if target.exists():
            target.unlink()

    def generate_presigned_download_url(self, storage_key: str, filename: str) -> str | None:
        return None

    def generate_presigned_upload_url(self, storage_key: str, content_type: str) -> str | None:
        return None


class S3StorageAdapter(StorageAdapter):
    def __init__(self, bucket_name: str, region: str, expire_seconds: int = 300) -> None:
        if not bucket_name:
            raise ValueError("S3_BUCKET_NAME must be configured when STORAGE_BACKEND=s3")
        import boto3

        self.bucket_name = bucket_name
        self.expire_seconds = expire_seconds
        # Uses IAM instance role / environment credentials automatically
        self.client = boto3.client("s3", region_name=region)

    def save_bytes(self, storage_key: str, content: bytes, content_type: str) -> None:
        self.client.put_object(
            Bucket=self.bucket_name,
            Key=storage_key,
            Body=content,
            ContentType=content_type,
            ServerSideEncryption="AES256",
        )

    def read_bytes(self, storage_key: str) -> bytes:
        response = self.client.get_object(Bucket=self.bucket_name, Key=storage_key)
        return response["Body"].read()

    def delete(self, storage_key: str) -> None:
        self.client.delete_object(Bucket=self.bucket_name, Key=storage_key)

    def generate_presigned_download_url(self, storage_key: str, filename: str) -> str | None:
        return self.client.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": self.bucket_name,
                "Key": storage_key,
                "ResponseContentDisposition": f'attachment; filename="{filename}"',
            },
            ExpiresIn=self.expire_seconds,
        )

    def generate_presigned_upload_url(self, storage_key: str, content_type: str) -> str | None:
        return self.client.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": self.bucket_name,
                "Key": storage_key,
                "ContentType": content_type,
                "ServerSideEncryption": "AES256",
            },
            ExpiresIn=self.expire_seconds,
        )


def get_storage_adapter() -> StorageAdapter:
    settings = get_settings()
    if settings.storage_backend == "s3":
        return S3StorageAdapter(
            bucket_name=settings.s3_bucket_name,
            region=settings.aws_region,
            expire_seconds=settings.s3_presigned_expire_seconds,
        )
    return LocalStorageAdapter(base_path=settings.local_storage_path)
