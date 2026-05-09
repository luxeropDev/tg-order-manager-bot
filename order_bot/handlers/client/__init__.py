from aiogram import Router
from handlers.client.common import router as common_router
from handlers.client.catalog import router as catalog_router
from handlers.client.cart import router as cart_router
from handlers.client.checkout import router as checkout_router

router = Router(name="client")
router.include_routers(common_router, catalog_router, cart_router, checkout_router)

__all__ = ["router"]
