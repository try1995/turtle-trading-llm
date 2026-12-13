"""Run context and result objects for the Deep Agents pipeline."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import datetime

from loguru import logger

from tools.aktools import get_trade_date
from tools.cache import CACHE_ROOT, read_reports
from tools.common import find_symbol_by_name, get_a_symbol_info


def _resolve_trade_date() -> tuple[str, str]:
    """Return ``(date, date_desc)`` for the current analysis run."""
    now = datetime.now()
    today = now.strftime("%Y%m%d")
    try:
        dates = get_trade_date(end_date=today)
    except Exception as e:  # missing tradeData / data-source failure
        logger.warning(f"get_trade_date failed ({e}); falling back to today")
        dates = [today]
    if not dates:
        dates = [today]

    if today in dates:
        # Before the open, use the previous trading day's close.
        if now.hour <= 9 and now.minute < 30 and len(dates) > 1:
            current = dates[-2]
        else:
            current = today
    else:
        current = dates[-1]

    weekday = datetime.strptime(current, "%Y%m%d").weekday() + 1
    return current, f"当前时间是：{current}，星期{weekday}"


@dataclass(frozen=True)
class RunContext:
    date: str
    date_desc: str
    symbol: str
    symbol_name: str
    use_cache: bool = True

    @property
    def report_dir(self) -> str:
        return os.path.join(CACHE_ROOT, self.date, self.symbol)

    def report_path(self, agent_name: str) -> str:
        return os.path.join(self.report_dir, f"{agent_name}.md")

    def has_report(self, agent_name: str) -> bool:
        path = self.report_path(agent_name)
        return os.path.exists(path) and os.path.getsize(path) > 0

    def cache_status(self) -> dict[str, bool]:
        status = {
            name: self.has_report(name)
            for name in (
                "dataAgent",
                "reportAgent",
                "publicOptionAgent",
                "visualAgent",
                "investmentAgent",
            )
        }
        # The investment report is only reusable when every prerequisite
        # report is present; otherwise it must be regenerated.
        prerequisites = ("dataAgent", "reportAgent", "publicOptionAgent", "visualAgent")
        if not all(status[name] for name in prerequisites):
            status["investmentAgent"] = False
        return status

    @classmethod
    def build(
        cls,
        symbol: str,
        symbol_name: str = "",
        *,
        use_cache: bool = True,
        date: str | None = None,
    ) -> "RunContext":
        symbol = (symbol or "").strip().split(".")[0]
        if not symbol:
            raise ValueError("symbol is required")

        # Accept a stock name as input and resolve it to a 6-digit code.
        if not re.fullmatch(r"\d{6}", symbol):
            try:
                matches = find_symbol_by_name(symbol)
            except Exception as e:
                logger.warning(f"name lookup failed for {symbol}: {e}")
                matches = []
            if matches:
                symbol, symbol_name = matches[0]
            else:
                logger.warning(f"could not resolve '{symbol}' to an A-share code")

        if not symbol_name:
            info = None
            try:
                info = get_a_symbol_info(symbol)
            except Exception as e:
                logger.warning(f"symbol lookup failed for {symbol}: {e}")
            if info and info[0]:
                symbol_name = info[0]

        if date:
            date_desc = (
                f"当前时间是：{date}，"
                f"星期{datetime.strptime(date, '%Y%m%d').weekday() + 1}"
            )
        else:
            date, date_desc = _resolve_trade_date()

        return cls(
            date=date,
            date_desc=date_desc,
            symbol=symbol,
            symbol_name=symbol_name,
            use_cache=use_cache,
        )


@dataclass
class AnalysisResult:
    context: RunContext
    final_text: str = ""
    reports: dict[str, str] = field(default_factory=dict)

    def refresh_reports(self) -> "AnalysisResult":
        self.reports = read_reports(self.context.date, self.context.symbol)
        return self
