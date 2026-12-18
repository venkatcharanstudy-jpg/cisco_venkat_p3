from sqlalchemy import inspect

from app.core.config import get_settings
from app.db import models  # noqa: F401
from app.db.session import build_engine, create_tables, ensure_database


def main() -> None:
    database_url = get_settings().database_url
    ensure_database(database_url)
    engine = build_engine(database_url)
    try:
        create_tables(engine)
        print(f"Database ready. Tables: {', '.join(sorted(inspect(engine).get_table_names()))}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()