"""Public entry point for the Deep Agents trading pipeline."""
from __future__ import annotations

import os

from langchain_core.messages import AIMessageChunk, ToolMessage
from loguru import logger

from tools.cache import read_reports, write_report

from .context import AnalysisResult, RunContext
from .logging_config import log_model_summary, truncate
from .middleware import last_ai_text, message_text
from .orchestrator import SUBAGENT_NAMES, build_orchestrator
from .tools.visual import analyze_kline_chart


def stream_enabled() -> bool:
    """Streaming is on by default; set DEEP_AGENT_STREAM=0 to use invoke()."""
    return os.environ.get("DEEP_AGENT_STREAM", "1").lower() not in (
        "0",
        "false",
        "no",
        "off",
    )


def build_user_input(ctx: RunContext, question: str) -> str:
    exists = ctx.cache_status() if ctx.use_cache else {name: False for name in SUBAGENT_NAMES}
    status_lines = "\n".join(
        f"- {name}: {'已存在' if exists[name] else '不存在'}" for name in SUBAGENT_NAMES
    )
    return (
        f"{ctx.date_desc}\n"
        f"股票：{ctx.symbol} {ctx.symbol_name}\n"
        f"缓存状态（use_cache={ctx.use_cache}）：\n{status_lines}\n\n"
        f"用户请求：{question}"
    )


class DeepAnalysisRunner:
    """Runs one symbol through the orchestrator and reads back the reports."""

    def __init__(self, model_factory=None):
        if model_factory is None:
            from llm_factory import create_model

            model_factory = create_model
        self.model_factory = model_factory
        self._stream_key = None

    def run(
        self,
        symbol: str,
        question: str,
        *,
        symbol_name: str = "",
        use_cache: bool = True,
    ) -> AnalysisResult:
        ctx = RunContext.build(symbol, symbol_name, use_cache=use_cache)
        logger.info(
            f"DeepAnalysisRunner: {ctx.symbol} {ctx.symbol_name} "
            f"date={ctx.date} use_cache={ctx.use_cache}"
        )
        log_model_summary()

        agent = build_orchestrator(ctx, model_factory=self.model_factory)
        input_state = {
            "messages": [{"role": "user", "content": build_user_input(ctx, question)}]
        }
        config = {"recursion_limit": 150}
        if stream_enabled():
            result = self._stream(agent, input_state, config)
        else:
            result = agent.invoke(input_state, config=config)

        final_text = last_ai_text(result.get("messages", []))
        reports = read_reports(ctx.date, ctx.symbol)
        logger.info(
            "DeepAnalysisRunner finished: "
            + ", ".join(f"{k}={'ok' if v != '无结果' else 'missing'}" for k, v in reports.items())
        )
        return AnalysisResult(context=ctx, final_text=final_text, reports=reports)

    def _stream(self, agent, input_state: dict, config: dict) -> dict:
        """Stream graph updates, LLM tokens and tool results to the console."""
        final_state: dict = {}
        self._stream_key = None
        logger.info("[stream] start (set DEEP_AGENT_STREAM=0 to disable)")
        try:
            for mode, data in agent.stream(
                input_state,
                config=config,
                stream_mode=["messages", "updates", "values"],
            ):
                if mode == "messages":
                    chunk, metadata = data
                    self._handle_chunk(chunk, metadata)
                elif mode == "updates":
                    nodes = [name for name in data if name != "__start__"]
                    if nodes:
                        logger.info(f"[graph] step: {', '.join(nodes)}")
                elif mode == "values":
                    final_state = data
        except Exception as e:
            logger.exception(
                f"[stream] failed: {e}; set DEEP_AGENT_STREAM=0 to disable streaming"
            )
            raise
        finally:
            print("\n", flush=True)

        if not final_state:
            raise RuntimeError("streaming completed without a final state")
        return final_state

    def _handle_chunk(self, chunk, metadata: dict) -> None:
        node = (
            metadata.get("lc_agent_name")
            or metadata.get("langgraph_node")
            or "agent"
        )
        model = (
            metadata.get("ls_model_name")
            or metadata.get("model_name")
            or metadata.get("model")
            or "?"
        )
        if isinstance(chunk, AIMessageChunk):
            key = (node, model)
            if key != self._stream_key:
                print(f"\n\n──── [{node}] model={model} ────\n", flush=True)
                self._stream_key = key
            text = message_text(chunk)
            if text:
                print(text, end="", flush=True)
            for tool_call in getattr(chunk, "tool_call_chunks", None) or []:
                if tool_call.get("name"):
                    logger.info(f"[tool-call] {node} -> {tool_call['name']}")
        elif isinstance(chunk, ToolMessage):
            logger.info(
                f"[tool-result] {node} {chunk.name}: {truncate(chunk.content, 300)}"
            )

    def run_many(
        self,
        symbols: list[str],
        question_template: str,
        **kwargs,
    ) -> list[AnalysisResult]:
        return [
            self.run(symbol, question_template.format(symbol=symbol), **kwargs)
            for symbol in symbols
        ]

    def run_visual(self, symbol: str, symbol_name: str = "") -> str:
        """Lightweight visual-only analysis used by ``qinglong/analyse_kline.py``."""
        from llm_factory import vl_model_name

        ctx = RunContext.build(symbol, symbol_name, use_cache=False)
        logger.info(f"model | visual tool: {vl_model_name('visualAgent')}")
        try:
            text = analyze_kline_chart(ctx.symbol, ctx)
        except Exception as e:
            logger.error(f"visual analysis failed for {ctx.symbol}: {e}")
            text = f"K 线图分析失败：{e}"
        write_report(ctx.date, ctx.symbol, "visualAgent", text)
        return text
