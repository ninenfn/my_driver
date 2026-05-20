from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.responses import JSONResponse
from app.config import settings
from app.middleware.logging import LoggingMiddleware
from app.middleware.cors import setup_cors
from app.api import api_router
from app.utils.logger import logger
from contextlib import asynccontextmanager
from app.database import engine, Base
from app.database import async_session


async def init_db():
    """Создание таблиц при старте (для разработки)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    await init_db()
    
    # Заполняем базу тестовыми данными 
    from app.init_db import main as seed_db
    from sqlalchemy import select, func
    from app.models.user import User
    
    async with async_session() as session:
        result = await session.execute(select(func.count(User.id)))
        user_count = result.scalar()
        if user_count == 0:
            logger.info("Empty database detected, seeding...")
            await seed_db()
            logger.info("Database seeded successfully")
        else:
            logger.info(f"Database already has {user_count} users, skipping seed")
    
    yield
    logger.info(f"Shutting down {settings.APP_NAME}")
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# Middleware

setup_cors(app)
app.add_middleware(LoggingMiddleware)

# Роутеры
app.include_router(api_router)


from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for error in exc.errors():
        field = error.get("loc", ["unknown"])[-1]
        msg = error.get("msg", "")
        # Перевод частых ошибок
        if "string_too_short" in error.get("type", ""):
            msg = f"Поле '{field}' должно содержать минимум {error.get('ctx', {}).get('min_length', '?')} символов"
        elif "string_pattern_mismatch" in error.get("type", ""):
            msg = f"Поле '{field}' имеет неверный формат"
        elif "value_error.missing" in error.get("type", ""):
            msg = f"Поле '{field}' обязательно для заполнения"
        elif "string_type" in error.get("type", ""):
            msg = f"Поле '{field}' должно быть строкой"
        else:
            msg = f"Ошибка в поле '{field}': {msg}"
        errors.append(msg)
    
    return JSONResponse(
        status_code=422,
        content={"detail": errors},
    )
    
# Обработчик ошибок
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {type(exc).__name__}: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Внутренняя ошибка сервера",
            "error": str(exc) if settings.DEBUG else None,
        },
    )


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/api/docs",
    }


@app.get("/health")
async def health_check():
    return {"status": "ok"}