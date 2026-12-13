"""Deep Agents middleware for persisting sub-agent reports."""
from __future__ import annotations

import os
import threading
from typing import Any

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import AIMessage, ToolMessage
from loguru import logger

from .context import RunContext
from .logging_config import truncate


def message_text(message: Any) -> str:
    """Extract plain text from a LangChain message's content."""
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict) and part.get("type") == "text":
                parts.append(part.get("text", ""))
        return "\n".join(p for p in parts if p)
    return str(content or "")


def last_ai_text(messages: list) -> str:
    """Return the last non-empty AI message text."""
    for message in reversed(messages or []):
        if isinstance(message, AIMessage) or getattr(message, "type", "") == "ai":
            text = message_text(message).strip()
            if text:
                return text
    return ""


class ToolLoggingMiddleware(AgentMiddleware):
    """Log every tool call (name, arguments and truncated result)."""

    def __init__(self, label: str = ""):
        super().__init__()
        self.label = label
        self.tools = []

    @property
    def name(self) -> str:
        return f"ToolLoggingMiddleware_{self.label or 'main'}"

    def wrap_tool_call(self, request, handler):
        tool_call = request.tool_call
        tool_name = tool_call.get("name", "?")
        args = tool_call.get("args", {})
        logger.info(f"[tool] {self.label}{tool_name} args={truncate(args, 500)}")
        try:
            result = handler(request)
        except Exception as e:
            logger.error(f"[tool] {self.label}{tool_name} failed: {e}")
            raise
        logger.info(f"[tool] {self.label}{tool_name} -> {truncate(result)}")
        return result


class SaveReportMiddleware(AgentMiddleware):
    """Write the sub-agent's final answer to ``{date}/{symbol}/{agent}.md``."""

    def __init__(self, agent_name: str, ctx: RunContext):
        super().__init__()
        self.agent_name = agent_name
        self.ctx = ctx
        self.tools = []

    @property
    def name(self) -> str:
        # Keep middleware names unique per sub-agent so they never collide
        # when Deep Agents merges middleware by name.
        return f"SaveReportMiddleware_{self.agent_name}"

    def after_agent(self, state, runtime):  # noqa: ARG002
        text = last_ai_text(state.get("messages", []))
        if not text:
            logger.warning(f"{self.agent_name}: no final AI text to save")
            return None

        path = self.ctx.report_path(self.agent_name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        logger.info(f"{self.agent_name}: report saved to {path}")
        return None


class OrderedTaskMiddleware(AgentMiddleware):
    """Serialize ``task`` calls and guard the investmentAgent's prerequisites.

    LangGraph can execute multiple ``task`` tool calls from one model response
    concurrently.  The investment agent must only run after all four source
    reports exist, so this middleware:
    - serializes the actual sub-agent invocations, and
    - returns an error ToolMessage if investmentAgent is requested too early.
    """

    _PREREQUISITES = (
        "dataAgent",
        "reportAgent",
        "publicOptionAgent",
        "visualAgent",
    )

    def __init__(self, ctx: RunContext):
        super().__init__()
        self.ctx = ctx
        self.tools = []
        self._lock = threading.Lock()

    @property
    def name(self) -> str:
        return "OrderedTaskMiddleware"

    def wrap_tool_call(self, request, handler):
        tool_call = request.tool_call
        if tool_call.get("name") != "task":
            return handler(request)

        args = tool_call.get("args", {}) or {}
        subagent = args.get("subagent_type") or args.get("subagent") or ""
        if subagent == "investmentAgent":
            missing = [
                name
                for name in self._PREREQUISITES
                if not self.ctx.has_report(name)
            ]
            if missing:
                return ToolMessage(
                    content=(
                        "前置报告未完成："
                        + ", ".join(missing)
                        + "。请先执行这些子 Agent，再执行 investmentAgent。"
                    ),
                    tool_call_id=tool_call.get("id", ""),
                    name="task",
                    status="error",
                )

        with self._lock:
            return handler(request)
