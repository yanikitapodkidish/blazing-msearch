from datetime import timedelta
import msgspec

from litestar import post, get, Request
from litestar.exceptions import NotAuthorizedException, PermissionDeniedException
from litestar.dto.msgspec_dto import MsgspecDTO
from litestar.di import Provide

from psycopg import AsyncConnection
from psycopg.rows import class_row

from app.core.config import settings
from app.core.models import User
from app.auth import utils as auth_utils


# --- DTOs ---
class UserLogin(msgspec.Struct):
    username: str
    password: str


class TokenResponse(msgspec.Struct):
    access_token: str
    token_type: str = "bearer"


# --- Вспомогательные функции ---
async def _get_user_by_username(db_connection: AsyncConnection, username: str) -> User | None:
    """Вспомогательная функция для безопасного извлечения пользователя из БД."""
    sql = "SELECT id, username, password, access_level, active FROM users WHERE username = %s"
    async with db_connection.cursor(row_factory=class_row(User)) as cur:
        await cur.execute(sql, (username,))
        return await cur.fetchone()


# --- Зависимости (Dependencies) ---
async def get_current_user(
    request: Request,
    db_connection: AsyncConnection
) -> User:
    """
    Извлекает токен из заголовка Authorization, валидирует его 
    и достает пользователя из базы.
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise NotAuthorizedException("Missing or invalid Authorization header")
    
    token = auth_header.split(" ")[1]
    
    try:
        payload = auth_utils.decode_jwt(token)
        username = payload.get("sub")
        if not username:
            raise NotAuthorizedException("Invalid token payload")
    except Exception as e:
        raise NotAuthorizedException(f"Invalid or expired token: {e}")

    user = await _get_user_by_username(db_connection, username)
    if not user:
        raise NotAuthorizedException("User not found")
    
    if not user.active:
        raise PermissionDeniedException("User account is inactive")
        
    return user


async def get_current_user_from_query(
    request: Request,
    db_connection: AsyncConnection
) -> User:
    """
    Зависимость для SSE: EventSource в браузере не умеет отправлять кастомные 
    Authorization headers, поэтому токен приходит в query-параметре ?token=...
    """
    token = request.query_params.get("token")
    if not token:
        raise NotAuthorizedException("Missing token query parameter")

    try:
        payload = auth_utils.decode_jwt(token)
        username = payload.get("sub")
        if not username:
            raise NotAuthorizedException("Invalid token payload")
    except Exception as e:
        raise NotAuthorizedException(f"Invalid or expired token: {e}")

    user = await _get_user_by_username(db_connection, username)
    if not user:
        raise NotAuthorizedException("User not found")

    if not user.active:
        raise PermissionDeniedException("User account is inactive")

    return user


# --- Роуты ---
@post("/auth/login", dto=MsgspecDTO[UserLogin])
async def login(
    data: UserLogin,
    db_connection: AsyncConnection
) -> TokenResponse:
    """Логин и получение JWT токена"""
    user = await _get_user_by_username(db_connection, data.username)

    if not user or not auth_utils.validate_password(data.password, user.password):
        raise NotAuthorizedException("Invalid username or password")

    if not user.active:
        raise PermissionDeniedException("User account is inactive")

    # Создание JWT токена
    access_token = auth_utils.encode_jwt(
        payload={"sub": user.username},
        expire_timedelta=timedelta(minutes=settings.auth.expire_minutes),
    )

    return TokenResponse(access_token=access_token)


@get("/auth/protected", dependencies={"current_user": Provide(get_current_user)})
async def protected_route(
    current_user: User
) -> dict[str, str]:
    """Пример защищенного эндпоинта (проверка токена)"""
    return {
        "msg": f"Hello, {current_user.username}. You have access level {current_user.access_level}."
    }