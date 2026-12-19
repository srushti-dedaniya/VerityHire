"""Centralized logging configuration for VerityHire Backend."""

import logging


def configure_logging(debug: bool = False) -> None:
    """Configure root application logger with structured timestamped format."""
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
