import re
from collections.abc import Generator

from fastapi import Request
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, URL
from sqlalchemy.orm import Session, sessionmaker

from app.db.base import Base


def build_engine(database_url: URL | str) -> Engine:
    return create_engine(database_url, pool_pre_ping=True)


def ensure_database(database_url: URL | str) -> None:
    url = URL.create(database_url) if isinstance(database_url, str) else database_url
    database_name = url.database
    if not database_name or not re.fullmatch(r"[A-Za-z0-9_]+", database_name):
        raise ValueError("Database name must contain only letters, numbers, and underscores.")

    server_url = URL.create(
        drivername=url.drivername,
        username=url.username,
        password=url.password,
        host=url.host,
        port=url.port,
        query=url.query,
    )
    engine = create_engine(server_url, pool_pre_ping=True)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    f"CREATE DATABASE IF NOT EXISTS `{database_name}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            )
    finally:
        engine.dispose()


def create_tables(engine: Engine) -> None:
    Base.metadata.create_all(bind=engine)
    if engine.dialect.name == "mysql":
        with engine.begin() as connection:
            column = connection.execute(text("SHOW COLUMNS FROM employees LIKE 'eid'")).mappings().one()
            if "auto_increment" in column["Extra"].lower():
                connection.execute(text("ALTER TABLE employees MODIFY eid INT NOT NULL"))


def get_session(request: Request) -> Generator[Session, None, None]:
    session_factory: sessionmaker[Session] = request.app.state.session_factory
    session = session_factory()
    try:
        yield session
    finally:
        session.close()