"""
session.py — database engine and session wiring.

Import `get_db` as a FastAPI dependency in your route handlers, and
`Base` in every ORM model so SQLAlchemy knows about the table.
"""

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# SQLite needs check_same_thread=False because FastAPI handles requests
# on multiple threads. For Postgres/MySQL this dict stays empty.
connect_args = (
    {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
)

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False,
)


# WAL mode lets readers and writers work at the same time in SQLite,
# which avoids "database is locked" errors under concurrent load.
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, _connection_record):
    if settings.DATABASE_URL.startswith("sqlite"):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """All ORM models inherit from this so they share the same metadata."""
    pass


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that yields a DB session and closes it when done.

    Usage in a route:
        db: Session = Depends(get_db)
    """
    db: Session = SessionLocal()
    try:
        logger.debug("DB session opened")
        yield db
    finally:
        db.close()
        logger.debug("DB session closed")
