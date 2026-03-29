from fastapi import FastAPI

from services.api.app.config import settings
from services.api.app.routes.health import router as health_router
from services.api.app.routes.market import router as market_router
from services.api.app.routes.meta import router as meta_router
from services.api.app.routes.pro import router as pro_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="AShare Data Platform",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.include_router(health_router)
    app.include_router(pro_router)
    app.include_router(market_router)
    app.include_router(meta_router)

    @app.get("/")
    def root() -> dict[str, str]:
        return {
            "app": settings.app_name,
            "version": "0.1.0",
            "docs": "/docs",
        }

    return app


app = create_app()
