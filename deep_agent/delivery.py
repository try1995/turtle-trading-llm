"""Deterministic report composition and delivery (email / Server酱)."""
from __future__ import annotations

import time

from loguru import logger
from markdown import markdown

from tools.common import get_market, push_server_jio
from tools.send_email import send_message

from .context import AnalysisResult

_CSS = """
<style>
table { border-collapse: collapse; }
th, td { border: 1px solid #555; padding: 4px 8px; }
</style>
"""


def kline_image(symbol: str, symbol_name: str = "") -> str:
    symbol_full = get_market(symbol) + symbol
    return (
        f"![{symbol_name}](http://image.sinajs.cn/newchart/min/n/{symbol_full}.gif "
        f"'{symbol_name}')"
    )


def compose_report(result: AnalysisResult) -> str:
    """Assemble the full report in the same section order as the old email."""
    reports = result.reports
    ctx = result.context
    return (
        "\n\n# 投资建议：\n" + reports.get("investmentAgent", "无结果")
        + "\n\n# 行情及技术指标解析：\n" + reports.get("dataAgent", "无结果")
        + "\n\n# k线图解析：\n" + kline_image(ctx.symbol, ctx.symbol_name)
        + "\n\n" + reports.get("visualAgent", "无结果")
        + "\n\n# 研报解析：\n" + reports.get("reportAgent", "无结果")
        + "\n\n# 舆情解析：\n" + reports.get("publicOptionAgent", "无结果")
    )


def _to_html(markdown_text: str, table: bool = True) -> str:
    html = markdown(
        markdown_text,
        extensions=[
            "markdown.extensions.tables",
            "markdown.extensions.toc",
            "markdown.extensions.codehilite",
        ],
    )
    return html + (_CSS if table else "")


def send_email(
    markdown_text: str,
    subject: str,
    recipients: list[str],
    dear: str = "总裁",
) -> bool:
    """Send the report as an HTML email to each recipient."""
    html = _to_html(markdown_text)
    recipients = [r.strip() for r in (recipients or []) if r and r.strip()]
    sent = False
    for recipient in recipients:
        for attempt in range(3):
            try:
                send_message(
                    toaddrs=recipient, subject=subject, content=html, dear=dear
                )
                sent = True
                break
            except Exception as e:
                logger.error(f"send_email failed ({recipient}, attempt {attempt + 1}): {e}")
                time.sleep(3)
    return sent


def deliver(
    markdown_text: str,
    subject: str,
    recipients: list[str] | None = None,
    dear: str = "总裁",
    use_push: bool = True,
) -> str:
    """Push via Server酱 first, then fall back to email.

    Returns ``"push"``, ``"email"`` or ``"skipped"``.
    """
    recipients = [r.strip() for r in (recipients or []) if r and r.strip()]

    if use_push:
        try:
            if push_server_jio(subject, markdown_text):
                logger.info(f"deliver: pushed via Server酱: {subject}")
                return "push"
        except Exception as e:
            logger.error(f"deliver: Server酱 push failed: {e}")

    if recipients:
        if send_email(markdown_text, subject, recipients, dear=dear):
            logger.info(f"deliver: sent email: {subject}")
            return "email"

    logger.warning(f"deliver: skipped (no push and no recipients): {subject}")
    return "skipped"
