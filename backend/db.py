import os
from functools import lru_cache
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()


def _connect_args():
    if os.getenv("DB_SSL", "false").lower() == "true":
        import certifi
        return {"ssl": {"ca": certifi.where()}}
    return {}


def _build_url(user, password):
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "3306")
    name = os.getenv("DB_NAME", "job_market_ai")

    return (
        "mysql+pymysql://"
        + quote_plus(user or "")
        + ":"
        + quote_plus(password or "")
        + "@"
        + host
        + ":"
        + port
        + "/"
        + name
        + "?charset=utf8mb4"
    )


@lru_cache(maxsize=1)
def get_admin_engine():
    return create_engine(
        _build_url(
            os.getenv("DB_ADMIN_USER"),
            os.getenv("DB_ADMIN_PASSWORD")
        ),
        connect_args=_connect_args(),
    )


@lru_cache(maxsize=1)
def get_reader_engine():
    return create_engine(
        _build_url(
            os.getenv("DB_READER_USER"),
            os.getenv("DB_READER_PASSWORD")
        ),
        connect_args=_connect_args(),
        pool_pre_ping=True,
    )


def get_connection():
    """
    Backward-compatible connection helper for API endpoints.
    Uses the read-only database user.
    """
    return get_reader_engine().connect()


def get_schema():
    sql = text(
        "SELECT table_name, column_name, data_type "
        "FROM information_schema.columns "
        "WHERE table_schema = :db "
        "ORDER BY table_name, ordinal_position"
    )

    schema = {}

    with get_reader_engine().connect() as conn:
        rows = conn.execute(
            sql,
            {"db": os.getenv("DB_NAME", "job_market_ai")}
        ).fetchall()

    for table_name, column_name, data_type in rows:
        schema.setdefault(table_name, []).append(
            {"column": column_name, "type": data_type}
        )

    return schema