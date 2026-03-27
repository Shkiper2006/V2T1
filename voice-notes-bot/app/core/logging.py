"""Logging configuration."""
import logging
import sys


def configure_logging() -> None:
    """Configure structured-ish logging for app and workers."""

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )
