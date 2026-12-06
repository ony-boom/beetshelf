from fastapi import APIRouter

from beetshelf.api import albums, system

router = APIRouter(prefix="/api")
router.include_router(system.router)
router.include_router(albums.router)
