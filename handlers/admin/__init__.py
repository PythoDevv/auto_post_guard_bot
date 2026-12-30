from aiogram import Router
from .admin_handlers import router as admin_router
from .superadmin import router as superadmin_router
from .admin_management import router as admin_management_router
from .user_replies import router as user_replies_router

router = Router()
router.include_router(admin_router)
router.include_router(superadmin_router)
router.include_router(admin_management_router)
router.include_router(user_replies_router)
