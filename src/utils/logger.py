"""Structured rotating-file logging helpers."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from src.core.constants import LOG_BACKUP_COUNT, LOG_MAX_BYTES

_CONFIGURED = False


def setup_logging(log_file: Path, level: str = "INFO") -> logging.Logger:
    """Configure root application logging once."""
    global _CONFIGURED

    logger = logging.getLogger("reaction_paper")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.propagate = False

    if _CONFIGURED and logger.handlers:
        return logger

    log_file.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.handlers.clear()
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    _CONFIGURED = True
    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a child logger under the reaction_paper namespace."""
    if name:
        return logging.getLogger(f"reaction_paper.{name}")
    return logging.getLogger("reaction_paper")
