import uuid
import io
from abc import ABC, abstractmethod
from pathlib import Path
from typing import BinaryIO
import boto3
from botocore.exceptions import ClientError
from app.config import settings
from app.utils.logger import logger


class StorageBackend(ABC):
    """Абстрактный класс для хранилища файлов."""
    
    @abstractmethod
    async def upload(self, file_content: bytes, filename: str, folder: str = "") -> str:
        """Загружает файл и возвращает путь/ключ."""
        pass
    
    @abstractmethod
    async def download(self, file_path: str) -> bytes | None:
        """Скачивает файл по пути/ключу."""
        pass
    
    @abstractmethod
    async def delete(self, file_path: str) -> bool:
        """Удаляет файл."""
        pass
    
    @abstractmethod
    async def get_url(self, file_path: str, expires_in: int = 3600) -> str:
        """Возвращает URL для доступа к файлу."""
        pass


class LocalStorage(StorageBackend):
    """Локальное файловое хранилище."""
    
    def __init__(self, base_dir: str = "uploads"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
    
    async def upload(self, file_content: bytes, filename: str, folder: str = "") -> str:
        folder_path = self.base_dir / folder
        folder_path.mkdir(parents=True, exist_ok=True)
        
        # Генерируем уникальное имя
        ext = Path(filename).suffix
        unique_name = f"{uuid.uuid4()}{ext}"
        file_path = folder_path / unique_name
        
        with open(file_path, "wb") as f:
            f.write(file_content)
        
        relative_path = str(Path(folder) / unique_name)
        logger.info(f"File saved locally: {relative_path}")
        return relative_path
    
    async def download(self, file_path: str) -> bytes | None:
        full_path = self.base_dir / file_path
        if not full_path.exists():
            return None
        with open(full_path, "rb") as f:
            return f.read()
    
    async def delete(self, file_path: str) -> bool:
        full_path = self.base_dir / file_path
        if full_path.exists():
            full_path.unlink()
            logger.info(f"File deleted locally: {file_path}")
            return True
        return False
    
    async def get_url(self, file_path: str, expires_in: int = 3600) -> str:
        # Для локального хранилища возвращаем относительный путь
        return f"/files/{file_path}"


class S3Storage(StorageBackend):
    """S3-совместимое хранилище (MinIO, AWS S3)."""
    
    def __init__(self):
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT,
            aws_access_key_id=settings.S3_ACCESS_KEY,
            aws_secret_access_key=settings.S3_SECRET_KEY,
            region_name=settings.S3_REGION,
            use_ssl=settings.S3_USE_SSL,
        )
        self.bucket = settings.S3_BUCKET
        self._ensure_bucket()
    
    def _ensure_bucket(self):
        """Создаёт бакет, если его нет."""
        try:
            self.client.head_bucket(Bucket=self.bucket)
            logger.info(f"S3 bucket '{self.bucket}' exists")
        except ClientError:
            self.client.create_bucket(Bucket=self.bucket)
            logger.info(f"S3 bucket '{self.bucket}' created")
    
    async def upload(self, file_content: bytes, filename: str, folder: str = "") -> str:
        ext = Path(filename).suffix
        unique_name = f"{uuid.uuid4()}{ext}"
        key = f"{folder}/{unique_name}" if folder else unique_name
        
        content_type = self._get_content_type(filename)
        
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=file_content,
            ContentType=content_type,
        )
        
        logger.info(f"File uploaded to S3: {key}")
        return key
    
    async def download(self, file_path: str) -> bytes | None:
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=file_path)
            return response["Body"].read()
        except ClientError as e:
            logger.error(f"Failed to download from S3: {e}")
            return None
    
    async def delete(self, file_path: str) -> bool:
        try:
            self.client.delete_object(Bucket=self.bucket, Key=file_path)
            logger.info(f"File deleted from S3: {file_path}")
            return True
        except ClientError as e:
            logger.error(f"Failed to delete from S3: {e}")
            return False
    
    async def get_url(self, file_path: str, expires_in: int = 3600) -> str:
        try:
            url = self.client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket, "Key": file_path},
                ExpiresIn=expires_in,
            )
            return url
        except ClientError:
            return file_path
    
    @staticmethod
    def _get_content_type(filename: str) -> str:
        ext = Path(filename).suffix.lower()
        content_types = {
            ".pdf": "application/pdf",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".gif": "image/gif",
            ".webp": "image/webp",
            ".doc": "application/msword",
            ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        }
        return content_types.get(ext, "application/octet-stream")


def get_storage() -> StorageBackend:
    if settings.STORAGE_TYPE == "s3":
        return S3Storage()
    return LocalStorage(settings.UPLOAD_DIR)


storage: StorageBackend = get_storage()