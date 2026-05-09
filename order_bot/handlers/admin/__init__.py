from aiogram import Router
from handlers.admin.common import router as common_router
from handlers.admin.orders import router as orders_router
from handlers.admin.products import router as products_router

router = Router(name="admin")
router.include_routers(common_router, orders_router, products_router)

__all__ = ["router"]
