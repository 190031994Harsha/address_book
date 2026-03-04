"""
logging.py — configure the root logger once at startup.

All modules use get_logger(__name__) to get a named logger that
inherits this config. Keeping it centralised means changing the
format or level in one place affects the whole app.
"""

import logging
import sys

from app.core.config import settings


def configure_logging() -> None:
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    # Timestamp | level (padded) | module name | message
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(log_level)

    # Guard against duplicate handlers when tests call this multiple times
    if not root.handlers:
        root.addHandler(handler)

    # SQLAlchemy echoes every query at DEBUG — too noisy unless we need it
    if log_level > logging.DEBUG:
        logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
        logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Use at the top of each module:  logger = get_logger(__name__)"""
    return logging.getLogger(name)
