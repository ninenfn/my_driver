from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.auth import (
    RegisterRequest, LoginRequest, TokenResponse,
    RefreshRequest, ChangePasswordRequest,
    ForgotPasswordRequest, ResetPasswordRequest,
)
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService
from app.services.user_service import UserService
from app.api.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/auth", tags=["Аутентификация"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(request: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Регистрация нового пользователя."""
    return await AuthService.register(db, request.email, request.password, request.role)


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Вход в систему."""
    return await AuthService.login(db, request.email, request.password)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(request: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Обновление токена доступа."""
    return await AuthService.refresh_token(db, request.refresh_token)


@router.post("/logout")
async def logout(user: User = Depends(get_current_user)):
    """Выход из системы (токен на клиенте удаляется)."""
    return {"message": "Вы вышли из системы"}


@router.get("/me", response_model=UserResponse)
async def get_me(user: User = Depends(get_current_user)):
    """Получение информации о текущем пользователе."""
    return user


@router.patch("/change-password")
async def change_password(
    request: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Смена пароля."""
    await UserService.change_password(db, user.id, request.old_password, request.new_password)
    return {"message": "Пароль успешно изменён"}


@router.post("/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    """Запрос на сброс пароля (имитация)."""
    return {"message": f"Инструкции по сбросу пароля отправлены на {request.email}"}


@router.post("/reset-password")
async def reset_password(request: ResetPasswordRequest):
    """Сброс пароля (имитация)."""
    return {"message": "Пароль успешно сброшен"}