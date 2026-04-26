from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import bcrypt
import jwt

from app.core.config import settings

def _read_private_key() -> str:
    return settings.auth.private_key_path.read_text(encoding="utf-8")

def _read_public_key() -> str:
    return settings.auth.public_key_path.read_text(encoding="utf-8")

def encode_jwt(
    payload: dict,
    expire_timedelta: timedelta | None = None,
) -> str:
    to_encode = payload.copy()
    now = datetime.now(ZoneInfo(settings.api.tz))
    
    expire = now + (expire_timedelta or timedelta(minutes=settings.auth.expire_minutes))
    to_encode.update({"exp": expire})
    
    return jwt.encode(
        to_encode,
        _read_private_key(),
        algorithm=settings.auth.algorithm,
    )

def decode_jwt(token: str) -> dict:
    return jwt.decode(
        token,
        _read_public_key(),
        algorithms=[settings.auth.algorithm],
    )

def hash_password(password: str) -> bytes:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())

def validate_password(password: str, hashed_password: bytes) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed_password)