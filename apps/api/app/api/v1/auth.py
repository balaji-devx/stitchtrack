from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limit import rate_limit_dependency
from app.db.session import get_db
from app.models.auth import User
from app.schemas.auth import (
    AuthTokenResponse,
    ChangePasswordRequest,
    CustomerRegisterRequest,
    ForgotPasswordRequest,
    LoginRequest,
    ResetPasswordRequest,
    UserSummary,
)
from app.schemas.common import MessageResponse
from app.security.dependencies import get_current_user
from app.services import auth_service
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/customer/register",
    response_model=AuthTokenResponse,
    dependencies=[Depends(rate_limit_dependency("auth_register", max_requests=10, window_seconds=60))],
)
def register_customer(payload: CustomerRegisterRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    token, user = auth_service.register_customer(db, payload)
    settings = get_settings()
    return AuthTokenResponse(
        access_token=token,
        expires_in_minutes=settings.access_token_expire_minutes,
        user=user,
    )


@router.post(
    "/customer/login",
    response_model=AuthTokenResponse,
    dependencies=[Depends(rate_limit_dependency("auth_login", max_requests=20, window_seconds=60))],
)
def customer_login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    token, user = auth_service.authenticate_user(db, payload.email, payload.password, expected_subject_type="customer")
    settings = get_settings()
    return AuthTokenResponse(
        access_token=token,
        expires_in_minutes=settings.access_token_expire_minutes,
        user=user,
    )


@router.post(
    "/staff/login",
    response_model=AuthTokenResponse,
    dependencies=[Depends(rate_limit_dependency("auth_login", max_requests=20, window_seconds=60))],
)
def staff_login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    token, user = auth_service.authenticate_user(db, payload.email, payload.password, expected_subject_type="staff")
    settings = get_settings()
    return AuthTokenResponse(
        access_token=token,
        expires_in_minutes=settings.access_token_expire_minutes,
        user=user,
    )


@router.post(
    "/forgot-password",
    dependencies=[Depends(rate_limit_dependency("auth_reset", max_requests=10, window_seconds=60))],
)
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)) -> dict:
    dev_token = auth_service.request_password_reset(db, payload.email)
    resp = {"message": "If an active account matches that email, a password reset instruction has been issued."}
    if dev_token:
        resp["dev_reset_token"] = dev_token
    return resp


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    dependencies=[Depends(rate_limit_dependency("auth_reset", max_requests=10, window_seconds=60))],
)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)) -> MessageResponse:
    auth_service.reset_password_with_token(db, payload.token, payload.new_password)
    return MessageResponse(message="Password has been reset successfully")


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    auth_service.change_password(db, current_user, payload.current_password, payload.new_password)
    return MessageResponse(message="Password updated successfully")


@router.post("/logout", response_model=MessageResponse)
def logout(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    record_audit_event(
        db,
        actor_user_id=current_user.id,
        entity_type="user",
        entity_id=current_user.id,
        action="user_logged_out",
        summary=f"User {current_user.email} signed out",
    )
    db.commit()
    return MessageResponse(message="Signed out successfully")


@router.get("/me", response_model=UserSummary)
def get_me(current_user: User = Depends(get_current_user)) -> UserSummary:
    return UserSummary(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        phone=current_user.phone,
        subject_type=current_user.subject_type,
        roles=current_user.role_codes,
        is_active=current_user.is_active,
    )
