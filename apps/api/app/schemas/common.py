from datetime import datetime
from typing import Generic, List, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    message: str


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int


class AuditEventOut(ORMBase):
    id: str
    actor_user_id: str | None
    entity_type: str
    entity_id: str
    action: str
    summary: str
    details_json: dict | None
    occurred_at: datetime
