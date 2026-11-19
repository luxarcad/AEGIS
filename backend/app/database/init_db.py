
from pathlib import Path

from backend.app.database.connection import get_connection
from backend.app.core.logging import (
    configure_logging,
    get_logger
)


configure_logging()

logger = get_logger("DATABASE")


def initialize_database():

    schema_path = Path(__file__).with_name("schema.sql")

    schema = schema_path.read_text(encoding="utf-8")

    with get_connection() as conn:
        conn.execute(schema)

    logger.info(
        "database_initialized",
        status="success"
    )


if __name__ == "__main__":

    initialize_database()
