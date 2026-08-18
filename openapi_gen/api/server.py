import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openapi_gen.api.routes import router
from openapi_gen.config import get_settings
from openapi_gen.logging_conf import setup_logging

logger = setup_logging()

STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logger.info("Initializing OpenAPI Generator service...")
    logger.info(f"Using Groq model: {settings.groq_model}")
    yield
    logger.info("Shutting down OpenAPI Generator service.")


def create_app() -> FastAPI:
    app = FastAPI(
        title="OpenAPI Documentation Generator API",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # API routes
    app.include_router(router)

    # Mount static assets
    if os.path.exists(STATIC_DIR):
        app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

        @app.get("/", include_in_schema=False)
        def serve_ui():
            return FileResponse(os.path.join(STATIC_DIR, "index.html"))

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "openapi_gen.api.server:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=True,
    )