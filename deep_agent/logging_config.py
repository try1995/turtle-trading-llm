"""Logging setup and model-summary helpers for the Deep Agents pipeline."""
from __future__ import annotations

import logging
import os
import sys
from typing import Any

from loguru import logger

_LOG_LEVELS = {"TRACE", "DEBUG", "INFO", "SUCCESS", "WARNING", "ERROR", "CRITICAL"}


def setup_logging(level: str | None = None) -> str:
    """Configure loguru and stdlib logging (used by LangChain/Deep Agents).

    Returns the effective level name.
    """
    level = (level or os.environ.get("LOG_LEVEL", "INFO")).upper()
    if level not in _LOG_LEVELS:
        level = "INFO"

    # Application logs (loguru)
    logger.remove()
    logger.add(
        sys.stderr,
        level=level,
        format=(
            "<green>{time:HH:mm:ss}</green> | <level>{level: <7}</level> | "
            "<cyan>{name}</cyan> - {message}"
        ),
        colorize=True,
    )

    # Library logs (stdlib logging: deepagents / langchain / langgraph)
    std_level = getattr(logging, level, logging.INFO)
    logging.basicConfig(
        level=std_level,
        format="%(asctime)s | %(levelname)-7s | %(name)s - %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stderr,
        force=True,
    )
    logging.getLogger("deepagents").setLevel(std_level)
    library_level = std_level if level == "DEBUG" else logging.WARNING
    for name in ("langchain", "langgraph"):
        logging.getLogger(name).setLevel(library_level)
    for name in ("httpx", "httpcore", "openai", "urllib3"):
        logging.getLogger(name).setLevel(logging.WARNING)

    return level


def log_model_summary() -> None:
    """Print the configured model for the orchestrator and every sub-agent."""
    from llm_factory import model_name, vl_model_name

    logger.info(f"model | orchestrator(planAgent): {model_name('planAgent')}")
    for role in (
        "dataAgent",
        "reportAgent",
        "publicOptionAgent",
        "visualAgent",
        "investmentAgent",
    ):
        logger.info(f"model | {role}: {model_name(role)}")
    logger.info(f"model | visual tool: {vl_model_name('visualAgent')}")


def truncate(value: Any, limit: int = 600) -> str:
    """Return a short string representation for logs."""
    if hasattr(value, "content"):
        value = value.content
    text = str(value).replace("\n", " ")
    return text if len(text) <= limit else text[:limit] + "…"
