from fastapi import APIRouter

from services.api.app.config import settings

router = APIRouter()


@router.get("/healthz")
def healthz() -> dict[str, str]:
    return {
        "status": "ok",
        "app": settings.app_name,
        "env": settings.app_env,
        "store_backend": settings.store_backend,
    }
