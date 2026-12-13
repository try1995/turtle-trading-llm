"""Report and helper caches.

The analysis reports live under ``{cache_dir}/{date}/{symbol}/{agent}.md`` so
that sub-agents, the investment agent and the delivery layer can share them via
the filesystem.  ``tradeData`` in the cache root is managed separately by
``qinglong/update_trade_date.py``.
"""
import os
from hashlib import md5

import config

CACHE_ROOT = os.path.abspath(config.cache_dir)

REPORT_AGENTS = (
    "dataAgent",
    "reportAgent",
    "publicOptionAgent",
    "visualAgent",
    "investmentAgent",
)


def report_dir(date: str, symbol: str) -> str:
    return os.path.join(CACHE_ROOT, date, symbol)


def report_path(date: str, symbol: str, agent_name: str) -> str:
    return os.path.join(report_dir(date, symbol), f"{agent_name}.md")


def write_report(date: str, symbol: str, agent_name: str, content: str) -> str:
    path = report_path(date, symbol, agent_name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path


def read_report(date: str, symbol: str, agent_name: str) -> str:
    path = report_path(date, symbol, agent_name)
    if not os.path.exists(path):
        return "无结果"
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def read_reports(date: str, symbol: str, agent_names=REPORT_AGENTS) -> dict[str, str]:
    return {name: read_report(date, symbol, name) for name in agent_names}


def list_existing_reports(date: str, symbol: str) -> list[str]:
    return [name for name in REPORT_AGENTS if os.path.exists(report_path(date, symbol, name))]


# ── MD5 helper cache (used by PDF research-report conversion) ──────────────

def _md5_path(params: str) -> str:
    key = md5(params.encode("utf-8")).hexdigest()
    return os.path.join(CACHE_ROOT, "cache", key)


def save_func_response(params: str, ret: str) -> None:
    path = _md5_path(params)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(ret)


def get_func_response(params: str) -> str | None:
    path = _md5_path(params)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return f.read()
