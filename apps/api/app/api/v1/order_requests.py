import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.auth import Customer, User
from app.schemas.orders import (
    AttachmentOut,
    CustomerOrderRequestOut,
    ManufacturerOrderRequestOut,
    OrderRequestCreate,
    RequestConfirmAction,
    RequestReviewAction,
)
from app.security.dependencies import require_customer, require_roles
from app.services import order_request_service

router = APIRouter(tags=["Order Requests"])


@router.post("/customer/requests", response_model=CustomerOrderRequestOut)
def submit_customer_request(
    payload: OrderRequestCreate,
    customer: Customer = Depends(require_customer),
    db: Session = Depends(get_db),
) -> CustomerOrderRequestOut:
    return order_request_service.submit_order_request(db, customer, payload)


@router.post("/customer/requests/{request_id}/attachments", response_model=AttachmentOut)
async def upload_attachment(
    request_id: uuid.UUID,
    file: UploadFile = File(...),
    customer: Customer = Depends(require_customer),
    db: Session = Depends(get_db),
) -> AttachmentOut:
    return await order_request_service.upload_request_attachment(db, customer, request_id, file)


@router.get("/customer/requests", response_model=List[CustomerOrderRequestOut])
def list_my_requests(
    customer: Customer = Depends(require_customer),
    db: Session = Depends(get_db),
) -> List[CustomerOrderRequestOut]:
    return order_request_service.list_customer_requests(db, customer)


@router.get("/customer/requests/{request_id}", response_model=CustomerOrderRequestOut)
def get_my_request(
    request_id: uuid.UUID,
    customer: Customer = Depends(require_customer),
    db: Session = Depends(get_db),
) -> CustomerOrderRequestOut:
    return order_request_service.get_customer_request(db, customer, request_id)


@router.get(
    "/manufacturer/requests",
    response_model=List[ManufacturerOrderRequestOut],
    dependencies=[Depends(require_roles("owner_admin", "manager"))],
)
def list_incoming_requests(
    status: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
) -> List[ManufacturerOrderRequestOut]:
    return order_request_service.list_manufacturer_requests(db, status_filter=status, search=search)


@router.get(
    "/manufacturer/requests/{request_id}",
    response_model=ManufacturerOrderRequestOut,
    dependencies=[Depends(require_roles("owner_admin", "manager"))],
)
def get_incoming_request(request_id: uuid.UUID, db: Session = Depends(get_db)) -> ManufacturerOrderRequestOut:
    return order_request_service.get_manufacturer_request(db, request_id)


@router.post("/manufacturer/requests/{request_id}/review", response_model=ManufacturerOrderRequestOut)
def mark_under_review(
    request_id: uuid.UUID,
    payload: RequestReviewAction,
    actor: User = Depends(require_roles("owner_admin", "manager")),
    db: Session = Depends(get_db),
) -> ManufacturerOrderRequestOut:
    return order_request_service.mark_request_under_review(db, actor, request_id, payload.internal_review_notes)


@router.post("/manufacturer/requests/{request_id}/confirm", response_model=ManufacturerOrderRequestOut)
def confirm_request(
    request_id: uuid.UUID,
    payload: RequestConfirmAction,
    actor: User = Depends(require_roles("owner_admin", "manager")),
    db: Session = Depends(get_db),
) -> ManufacturerOrderRequestOut:
    return order_request_service.confirm_order_request(db, actor, request_id, payload)


@router.post("/manufacturer/requests/{request_id}/decline", response_model=ManufacturerOrderRequestOut)
def decline_request(
    request_id: uuid.UUID,
    payload: RequestReviewAction,
    actor: User = Depends(require_roles("owner_admin", "manager")),
    db: Session = Depends(get_db),
) -> ManufacturerOrderRequestOut:
    return order_request_service.decline_order_request(db, actor, request_id, payload.internal_review_notes)
