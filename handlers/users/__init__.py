from aiogram import Router
from .start import router as start_router
from .contact import router as contact_router

router = Router()
router.include_router(start_router)
router.include_router(contact_router)
