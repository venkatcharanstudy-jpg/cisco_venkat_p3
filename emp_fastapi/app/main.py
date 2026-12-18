import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.engine import Engine, URL
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.session import build_engine, create_tables, ensure_database
from app.exceptions import EmployeeAlreadyExistsError, EmployeeNotFoundError
from app.routes.employees import router as employees_router

logger = logging.getLogger("employee_management")


def create_app(
    settings: Settings | None = None,
    database_url: URL | str | None = None,
    engine: Engine | None = None,
) -> FastAPI:
    app_settings = settings or get_settings()
    resolved_url = database_url or app_settings.database_url
    db_engine = engine or build_engine(resolved_url)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        if db_engine.dialect.name == "mysql":
            ensure_database(resolved_url)
        create_tables(db_engine)
        yield
        db_engine.dispose()

    app = FastAPI(
        title="Employee Management API",
        description="Layered CRUD API for managing employee records.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.session_factory = sessionmaker(
        bind=db_engine,
        class_=Session,
        autoflush=False,
        expire_on_commit=False,
    )
    app.include_router(employees_router)

    @app.exception_handler(EmployeeNotFoundError)
    async def employee_not_found_handler(
        _request: Request,
        exc: EmployeeNotFoundError,
    ) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(EmployeeAlreadyExistsError)
    async def employee_already_exists_handler(
        _request: Request,
        exc: EmployeeAlreadyExistsError,
    ) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(SQLAlchemyError)
    async def database_error_handler(_request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.exception("Database operation failed", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "A database error occurred. Please try again."},
        )

    @app.get("/health", tags=["System"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()