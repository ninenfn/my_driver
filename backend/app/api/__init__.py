from fastapi import APIRouter
from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.api.drivers import router as drivers_router
from app.api.orders import router as orders_router
from app.api.reviews import router as reviews_router
from app.api.messages import router as messages_router
from app.api.notifications import router as notifications_router
from app.api.payments import router as payments_router
from app.api.admin import router as admin_router
from app.api.geocode import router as geocode_router



api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(drivers_router)
api_router.include_router(orders_router)
api_router.include_router(reviews_router)
api_router.include_router(messages_router)
api_router.include_router(notifications_router)
api_router.include_router(payments_router)
api_router.include_router(admin_router)
api_router.include_router(geocode_router)