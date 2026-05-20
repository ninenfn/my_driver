import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.database import Base, get_db
from app.main import app
from app.models.user import User, UserRole
from app.models.profile import DriverProfile, VerificationStatus
from app.utils.security import get_password_hash

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


@pytest_asyncio.fixture(autouse=True)
async def setup_database():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client():
    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def db_session():
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession):
    user = User(
        email="admin@test.com",
        password_hash=get_password_hash("admin123"),
        role=UserRole.ADMIN,
    )
    db_session.add(user)
    await db_session.commit()
    return user


@pytest_asyncio.fixture
async def client_user(db_session: AsyncSession):
    user = User(
        email="client@test.com",
        password_hash=get_password_hash("client123"),
        role=UserRole.CLIENT,
    )
    db_session.add(user)
    await db_session.commit()
    return user


@pytest_asyncio.fixture
async def driver_user(db_session: AsyncSession):
    user = User(
        email="driver@test.com",
        password_hash=get_password_hash("driver123"),
        role=UserRole.DRIVER,
    )
    db_session.add(user)
    await db_session.commit()
    
    profile = DriverProfile(
        user_id=user.id,
        full_name="Тестовый Водитель",
        phone="+79991234567",
        experience_years=5,
        about_me="Опытный водитель",
        verification_status=VerificationStatus.VERIFIED,
        is_available=True,
        current_latitude=55.7558,
        current_longitude=37.6173,
    )
    db_session.add(profile)
    await db_session.commit()
    return user


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient, client_user: User):
    response = await client.post("/api/auth/login", json={
        "email": "client@test.com",
        "password": "client123",
    })
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def driver_auth_headers(client: AsyncClient, driver_user: User):
    response = await client.post("/api/auth/login", json={
        "email": "driver@test.com",
        "password": "driver123",
    })
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def admin_auth_headers(client: AsyncClient, admin_user: User):
    response = await client.post("/api/auth/login", json={
        "email": "admin@test.com",
        "password": "admin123",
    })
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
    
    
@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient):
    """Заголовки обычного клиента."""
    # Регистрируем
    await client.post("/api/auth/register", json={
        "email": "normalclient@test.com",
        "password": "client123",
        "role": "client",
    })
    # Логинимся
    response = await client.post("/api/auth/login", json={
        "email": "normalclient@test.com",
        "password": "client123",
    })
    data = response.json()
    token = data["access_token"]
    return {"Authorization": f"Bearer {token}"}