import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.auth import Customer, User
from app.schemas.orders import (
    CustomerOrderSummaryOut,
    CustomerOrderTrackingOut,
    ManufacturerOrderDetailOut,
    ManufacturerOrderSummaryOut,
    OrderStatusUpdateRequest,
)
from app.security.dependencies import require_customer, require_roles, require_staff
from app.services import order_service

router = APIRouter(tags=["Orders"])


@router.get("/customer/orders", response_model=List[CustomerOrderSummaryOut])
def list_my_orders(
    customer: Customer = Depends(require_customer),
    db: Session = Depends(get_db),
) -> List[CustomerOrderSummaryOut]:
    return order_service.list_customer_orders(db, customer)


@router.get("/customer/orders/{order_id}/tracking", response_model=CustomerOrderTrackingOut)
def track_my_order(
    order_id: uuid.UUID,
    customer: Customer = Depends(require_customer),
    db: Session = Depends(get_db),
) -> CustomerOrderTrackingOut:
    return order_service.get_customer_order_tracking(db, customer, order_id)


@router.get(
    "/manufacturer/orders",
    response_model=List[ManufacturerOrderSummaryOut],
    dependencies=[Depends(require_roles("owner_admin", "manager", "supervisor"))],
)
def list_orders(
    phase_id: Optional[uuid.UUID] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    actor: User = Depends(require_roles("owner_admin", "manager", "supervisor")),
    db: Session = Depends(get_db),
) -> List[ManufacturerOrderSummaryOut]:
    return order_service.list_manufacturer_orders(db, actor, phase_id=phase_id, status_filter=status, search=search)


@router.get(
    "/manufacturer/orders/{order_id}",
    response_model=ManufacturerOrderDetailOut,
    dependencies=[Depends(require_roles("owner_admin", "manager", "supervisor"))],
)
def get_order_detail(
    order_id: uuid.UUID,
    actor: User = Depends(require_roles("owner_admin", "manager", "supervisor")),
    db: Session = Depends(get_db),
) -> ManufacturerOrderDetailOut:
    return order_service.get_manufacturer_order_detail(db, order_id, actor=actor)


@router.patch("/manufacturer/orders/{order_id}/status", response_model=ManufacturerOrderDetailOut)
def update_order_status(
    order_id: uuid.UUID,
    payload: OrderStatusUpdateRequest,
    actor: User = Depends(require_roles("owner_admin", "manager", "supervisor")),
    db: Session = Depends(get_db),
) -> ManufacturerOrderDetailOut:
    return order_service.update_order_status(db, actor, order_id, payload)
