"""Logging utilities."""

from __future__ import annotations

import logging
import sys
from logging import Logger
from pathlib import Path

from app.config import get_settings


_LOGGERS: dict[str, Logger] = {}


def setup_logger(name: str, log_file: str | None = None) -> Logger:
    """Return a configured logger that writes to stderr and an optional file."""

    if name in _LOGGERS:
        return _LOGGERS[name]

    settings = get_settings()
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))
    logger.propagate = False

    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    stream_handler = logging.StreamHandler(sys.stderr)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    target_file = log_file or settings.log_file
    if target_file:
        try:
            Path(target_file).parent.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(target_file)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except OSError:
            # Fall back to stderr-only logging if the file can't be opened
            pass

    _LOGGERS[name] = logger
    return logger
