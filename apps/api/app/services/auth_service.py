import hashlib
import secrets
import uuid
from datetime import timedelta
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError, UnauthorizedError, ValidationDomainError
from app.core.timezone import utc_now
from app.models.auth import Customer, Manufacturer, PasswordResetToken, Role, User, UserRole
from app.schemas.auth import CustomerRegisterRequest, ManufacturerSettingsUpdate, StaffCreateRequest, UserSummary
from app.security.jwt import create_access_token
from app.security.password import hash_password, verify_password
from app.services.audit_service import record_audit_event


def _to_user_summary(user: User) -> UserSummary:
    return UserSummary(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        subject_type=user.subject_type,
        roles=user.role_codes,
        is_active=user.is_active,
    )


def register_customer(db: Session, payload: CustomerRegisterRequest) -> Tuple[str, UserSummary]:
    email_norm = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email_norm).first()
    if existing:
        raise ConflictError("An account with this email already exists")

    customer_role = db.query(Role).filter(Role.code == "customer").first()
    if not customer_role:
        raise ValidationDomainError("Customer role is not initialized")

    user = User(
        email=email_norm,
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip(),
        password_hash=hash_password(payload.password),
        subject_type="customer",
        is_active=True,
    )
    db.add(user)
    db.flush()

    db.add(UserRole(user_id=user.id, role_id=customer_role.id))
    customer = Customer(
        user_id=user.id,
        full_name=payload.full_name.strip(),
        company_name=payload.company_name.strip() if payload.company_name else None,
        phone=payload.phone.strip(),
        email=email_norm,
        address=payload.address.strip() if payload.address else None,
        is_active=True,
    )
    db.add(customer)
    record_audit_event(
        db,
        actor_user_id=user.id,
        entity_type="customer",
        entity_id=customer.id,
        action="customer_registered",
        summary=f"Customer account registered for {email_norm}",
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.role_codes, user.subject_type)
    return token, _to_user_summary(user)


def authenticate_user(
    db: Session, email: str, password: str, expected_subject_type: Optional[str] = None
) -> Tuple[str, UserSummary]:
    email_norm = email.strip().lower()
    user = db.query(User).filter(User.email == email_norm).first()
    if not user or not verify_password(password, user.password_hash):
        raise UnauthorizedError("Invalid email or password")
    if not user.is_active:
        raise UnauthorizedError("Account is deactivated")
    if expected_subject_type and user.subject_type != expected_subject_type:
        raise UnauthorizedError("Account type is not permitted for this portal")

    token = create_access_token(user.id, user.role_codes, user.subject_type)
    return token, _to_user_summary(user)


def request_password_reset(db: Session, email: str) -> Optional[str]:
    """Generate a single-use password reset token if the staff/customer account exists.
    Returns the plain token only in development/testing boundary; never leaks user existence to HTTP callers.
    """
    email_norm = email.strip().lower()
    user = db.query(User).filter(User.email == email_norm, User.is_active.is_(True)).first()
    if not user:
        return None

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    reset_entry = PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=utc_now() + timedelta(minutes=30),
    )
    db.add(reset_entry)
    record_audit_event(
        db,
        actor_user_id=user.id,
        entity_type="user",
        entity_id=user.id,
        action="password_reset_requested",
        summary=f"Password reset requested for {email_norm}",
    )
    db.commit()
    settings = get_settings()
    return raw_token if settings.app_env in {"development", "test"} else None


def reset_password_with_token(db: Session, raw_token: str, new_password: str) -> None:
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    entry = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == token_hash).first()
    if not entry or entry.used_at is not None or entry.expires_at < utc_now():
        raise ValidationDomainError("Reset token is invalid or expired")

    user = db.get(User, entry.user_id)
    if not user or not user.is_active:
        raise NotFoundError("User not found")

    user.password_hash = hash_password(new_password)
    entry.used_at = utc_now()
    record_audit_event(
        db,
        actor_user_id=user.id,
        entity_type="user",
        entity_id=user.id,
        action="password_reset_completed",
        summary=f"Password reset completed for {user.email}",
    )
    db.commit()


def change_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    if not verify_password(current_password, user.password_hash):
        raise UnauthorizedError("Current password is incorrect")
    user.password_hash = hash_password(new_password)
    record_audit_event(
        db,
        actor_user_id=user.id,
        entity_type="user",
        entity_id=user.id,
        action="password_changed",
        summary=f"Password changed by {user.email}",
    )
    db.commit()


def list_staff_users(db: Session) -> List[UserSummary]:
    users = db.query(User).filter(User.subject_type == "staff").order_by(User.full_name.asc()).all()
    return [_to_user_summary(u) for u in users]


def create_staff_user(db: Session, actor: User, payload: StaffCreateRequest) -> UserSummary:
    email_norm = payload.email.strip().lower()
    if db.query(User).filter(User.email == email_norm).first():
        raise ConflictError("An account with this email already exists")

    role = db.query(Role).filter(Role.code == payload.role_code).first()
    if not role:
        raise ValidationDomainError(f"Unknown role code: {payload.role_code}")

    manufacturer = db.query(Manufacturer).filter(Manufacturer.is_active.is_(True)).first()
    user = User(
        email=email_norm,
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip() if payload.phone else None,
        password_hash=hash_password(payload.password),
        subject_type="staff",
        is_active=True,
        manufacturer_id=manufacturer.id if manufacturer else None,
    )
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))
    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="user",
        entity_id=user.id,
        action="staff_created",
        summary=f"Staff account {email_norm} created with role {payload.role_code}",
    )
    db.commit()
    db.refresh(user)
    return _to_user_summary(user)


def update_staff_roles(
    db: Session, actor: User, target_user_id: uuid.UUID, role_codes: List[str], is_active: Optional[bool]
) -> UserSummary:
    user = db.query(User).filter(User.id == target_user_id, User.subject_type == "staff").first()
    if not user:
        raise NotFoundError("Staff user not found")

    roles = db.query(Role).filter(Role.code.in_(role_codes)).all()
    if len(roles) != len(set(role_codes)):
        raise ValidationDomainError("One or more invalid role codes supplied")
    if any(r.code == "customer" for r in roles):
        raise ValidationDomainError("Cannot assign customer role to staff account")

    db.query(UserRole).filter(UserRole.user_id == user.id).delete()
    db.flush()
    for r in roles:
        db.add(UserRole(user_id=user.id, role_id=r.id))
    if is_active is not None:
        user.is_active = is_active

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="user",
        entity_id=user.id,
        action="staff_roles_updated",
        summary=f"Updated roles for {user.email} to {role_codes} (active={user.is_active})",
    )
    db.commit()
    db.refresh(user)
    return _to_user_summary(user)


def get_manufacturer_settings(db: Session) -> Manufacturer:
    manufacturer = db.query(Manufacturer).filter(Manufacturer.is_active.is_(True)).first()
    if not manufacturer:
        raise NotFoundError("Manufacturer configuration not found")
    return manufacturer


def update_manufacturer_settings(
    db: Session, actor: User, payload: ManufacturerSettingsUpdate
) -> Manufacturer:
    manufacturer = get_manufacturer_settings(db)
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(manufacturer, k, v)
    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="manufacturer",
        entity_id=manufacturer.id,
        action="settings_updated",
        summary="Updated manufacturer business settings",
        details=data,
    )
    db.commit()
    db.refresh(manufacturer)
    return manufacturer
