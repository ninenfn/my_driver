import sys
from pathlib import Path
from loguru import logger
from app.config import settings

# Создаём директорию для логов
Path("logs").mkdir(exist_ok=True)

# Удаляем стандартный обработчик
logger.remove()

# Консольный вывод
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | <level>{message}</level>",
    level="DEBUG" if settings.DEBUG else "INFO",
    colorize=True,
)

# Файл для всех логов
logger.add(
    "logs/app.log",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} | {message}",
    level="INFO",
    rotation="10 MB",
    retention="7 days",
    compression="zip",
)

# Файл для ошибок
logger.add(
    "logs/error.log",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} | {message}",
    level="ERROR",
    rotation="10 MB",
    retention="30 days",
    compression="zip",
)