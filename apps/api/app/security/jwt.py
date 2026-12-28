import uuid
from datetime import timedelta
from typing import Any, Dict, List

import jwt

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError
from app.core.timezone import utc_now


def create_access_token(
    user_id: uuid.UUID,
    roles: List[str],
    subject_type: str,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed JWT access token."""
    settings = get_settings()
    now = utc_now()
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "roles": roles,
        "subject_type": subject_type,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_access_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT access token."""
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("Invalid or expired authentication token") from exc

    if payload.get("type") != "access" or not payload.get("sub"):
        raise UnauthorizedError("Invalid token payload")
    return payload
