from __future__ import annotations

from app.db.session import get_engine, init_db


def database_mode() -> str:
    return str(get_engine().url)


def initialize_database() -> None:
    init_db()
