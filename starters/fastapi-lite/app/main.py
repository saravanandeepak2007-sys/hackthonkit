import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import router
from .core import Settings
from .db import Base, connect


def create_app(settings=None, *, initialize_schema=True):
    settings = settings or Settings()
    engine, sessions = connect(settings.database_url, sqlite_timeout_ms=settings.sqlite_timeout_ms)

    @asynccontextmanager
    async def lifespan(app):
        # Initial schema only. Existing projects need reviewed migrations for changes.
        try:
            if initialize_schema:
                Base.metadata.create_all(engine)
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="Hackathon FastAPI Lite", version="1.0.0", lifespan=lifespan)
    app.state.sessions = sessions
    app.state.engine = engine
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(Exception)
    async def unexpected(request: Request, exc: Exception):
        # Do not log request bodies, credentials, SQL parameters or exception text.
        logging.getLogger("kit").error("Unhandled %s", type(exc).__name__)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    app.include_router(router)
    return app


app = create_app()
