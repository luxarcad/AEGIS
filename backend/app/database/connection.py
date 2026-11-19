
import psycopg

from psycopg.rows import dict_row

from app.core.config import settings


def get_connection():

    return psycopg.connect(
        host=settings.db_host,
        port=settings.db_port,
        dbname=settings.db_name,
        user=settings.db_user,
        password=settings.db_password,

        connect_timeout=5,

        row_factory=dict_row
    )


def check_connection() -> bool:

    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")

        return True

    except psycopg.Error:
        return False
