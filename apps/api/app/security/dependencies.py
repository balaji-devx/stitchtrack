import uuid
from typing import Callable, Iterable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.db.session import get_db
from app.models.auth import Customer, User
from app.models.resources import Worker
from app.security.jwt import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)

STAFF_ROLES = {"owner_admin", "manager", "supervisor", "worker"}
MANAGEMENT_ROLES = {"owner_admin", "manager", "supervisor"}
ADMIN_ROLES = {"owner_admin"}


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve and validate the currently authenticated active user."""
    if not credentials or not credentials.credentials:
        raise UnauthorizedError("Authentication token is missing")

    payload = decode_access_token(credentials.credentials)
    try:
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, KeyError) as exc:
        raise UnauthorizedError("Invalid user identifier in token") from exc

    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise UnauthorizedError("User account is inactive or does not exist")
    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Dependency enforcing that the authenticated user holds at least one allowed role."""

    allowed_set = set(allowed_roles)

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        user_roles = set(current_user.role_codes)
        if not user_roles.intersection(allowed_set):
            raise ForbiddenError("Insufficient role permissions for this operation")
        return current_user

    return _checker


def require_staff(current_user: User = Depends(get_current_user)) -> User:
    """Require any active manufacturer staff role."""
    if current_user.subject_type != "staff" or not set(current_user.role_codes).intersection(STAFF_ROLES):
        raise ForbiddenError("Manufacturer staff access required")
    return current_user


def require_customer(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Customer:
    """Require an authenticated customer account and return their Customer profile."""
    if current_user.subject_type != "customer" or "customer" not in current_user.role_codes:
        raise ForbiddenError("Customer account access required")
    customer = db.query(Customer).filter(Customer.user_id == current_user.id, Customer.is_active.is_(True)).first()
    if not customer:
        raise ForbiddenError("Active customer profile not found")
    return customer


def get_staff_worker_profile(user: User, db: Session) -> Worker | None:
    """Return the Worker profile linked to a staff user, if any."""
    return db.query(Worker).filter(Worker.user_id == user.id).first()


def has_any_role(user: User, roles: Iterable[str]) -> bool:
    return bool(set(user.role_codes).intersection(set(roles)))
