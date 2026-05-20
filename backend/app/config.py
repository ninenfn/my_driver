from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # База данных
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/mydriver"
    
    # JWT
    JWT_SECRET_KEY: str = "super-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    
    # Приложение
    APP_NAME: str = "MyDriver API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Загрузка файлов локальное хранилище 
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 10
    
    # S3 / MinIO
    STORAGE_TYPE: str = "local"  # "local" или "s3"
    S3_ENDPOINT: str = "http://localhost:9000"
    S3_ACCESS_KEY: str = "minioadmin"
    S3_SECRET_KEY: str = "minioadmin"
    S3_BUCKET: str = "mydriver-documents"
    S3_REGION: str = "us-east-1"
    S3_USE_SSL: bool = False
    
    # Тарифы
    PRICE_PER_KM: float = 50.0
    MIN_ORDER_PRICE: float = 500.0
    
    # Геолокация
    DEFAULT_SEARCH_RADIUS_KM: float = 10.0
    
    class Config:
        env_file = ".env"


settings = Settings()