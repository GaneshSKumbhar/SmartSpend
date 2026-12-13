from fastapi import APIRouter

from app.api.routes import (
    analytics,
    auth,
    budgets,
    categories,
    dashboard,
    health,
    notifications,
    receipts,
    recurring,
    transactions,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(dashboard.router)
api_router.include_router(transactions.router)
api_router.include_router(categories.router)
api_router.include_router(budgets.router)
api_router.include_router(analytics.router)
api_router.include_router(receipts.router)
api_router.include_router(recurring.router)
api_router.include_router(notifications.router)
