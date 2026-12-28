import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMBase


class VapidPublicKeyOut(BaseModel):
    public_key: str
    configured: bool


class PushSubscriptionKeys(BaseModel):
    p256dh: str = Field(min_length=10, max_length=500)
    auth: str = Field(min_length=5, max_length=500)


class PushSubscriptionCreateRequest(BaseModel):
    endpoint: str = Field(min_length=10, max_length=1000)
    keys: PushSubscriptionKeys
    user_agent: Optional[str] = Field(default=None, max_length=300)


class PushSubscriptionDeleteRequest(BaseModel):
    endpoint: str = Field(min_length=10, max_length=1000)


class PushSubscriptionOut(ORMBase):
    id: uuid.UUID
    endpoint: str
    is_active: bool
    created_at: datetime


class CustomerNotificationOut(ORMBase):
    id: uuid.UUID
    order_id: uuid.UUID
    order_reference: str
    phase_name: str
    title: str
    body: str
    target_url: str
    created_at: datetime
