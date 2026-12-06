from fastapi import APIRouter

from beetshelf.api import system

router = APIRouter(prefix="/api")
router.include_router(system.router)
