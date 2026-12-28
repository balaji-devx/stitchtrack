import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.db.session import get_db
from app.models.auth import Customer, User
from app.schemas.auth import CustomerDirectoryOut, CustomerNotesUpdate
from app.schemas.orders import ManufacturerOrderSummaryOut
from app.security.dependencies import require_roles
from app.services import order_service
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/manufacturer/customers", tags=["Customers"])


@router.get(
    "",
    response_model=List[CustomerDirectoryOut],
    dependencies=[Depends(require_roles("owner_admin", "manager"))],
)
def list_customers(search: Optional[str] = None, db: Session = Depends(get_db)) -> List[CustomerDirectoryOut]:
    query = db.query(Customer)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (Customer.full_name.ilike(term))
            | (Customer.email.ilike(term))
            | (Customer.phone.ilike(term))
            | (Customer.company_name.ilike(term))
        )
    customers = query.order_by(Customer.full_name.asc()).all()
    return [CustomerDirectoryOut.model_validate(c) for c in customers]


@router.get(
    "/{customer_id}",
    dependencies=[Depends(require_roles("owner_admin", "manager"))],
)
def get_customer_detail(customer_id: uuid.UUID, db: Session = Depends(get_db)) -> dict:
    customer = db.get(Customer, customer_id)
    if not customer:
        raise NotFoundError("Customer not found")
    orders: List[ManufacturerOrderSummaryOut] = [
        o for o in order_service.list_manufacturer_orders(db) if o.customer_id == customer.id
    ]
    return {
        "customer": CustomerDirectoryOut.model_validate(customer),
        "orders": orders,
    }


@router.patch("/{customer_id}", response_model=CustomerDirectoryOut)
def update_customer_notes(
    customer_id: uuid.UUID,
    payload: CustomerNotesUpdate,
    actor: User = Depends(require_roles("owner_admin", "manager")),
    db: Session = Depends(get_db),
) -> CustomerDirectoryOut:
    customer = db.get(Customer, customer_id)
    if not customer:
        raise NotFoundError("Customer not found")
    if payload.internal_notes is not None:
        customer.internal_notes = payload.internal_notes
    if payload.company_name is not None:
        customer.company_name = payload.company_name
    if payload.address is not None:
        customer.address = payload.address
    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="customer",
        entity_id=customer.id,
        action="customer_updated",
        summary=f"Updated customer profile/notes for {customer.full_name}",
    )
    db.commit()
    db.refresh(customer)
    return CustomerDirectoryOut.model_validate(customer)
