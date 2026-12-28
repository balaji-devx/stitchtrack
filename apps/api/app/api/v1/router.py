from fastapi import APIRouter

from app.api.v1 import (
    admin,
    auth,
    customers,
    dashboard,
    health,
    machines,
    notifications,
    offerings,
    optimisation,
    order_requests,
    orders,
    production,
    workers,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(offerings.router)
api_router.include_router(order_requests.router)
api_router.include_router(orders.router)
api_router.include_router(production.router)
api_router.include_router(workers.router)
api_router.include_router(machines.router)
api_router.include_router(optimisation.router)
api_router.include_router(notifications.router)
api_router.include_router(dashboard.router)
api_router.include_router(customers.router)
api_router.include_router(admin.router)
