"""Public entry point for the Deep Agents trading pipeline."""
from __future__ import annotations

from loguru import logger

from tools.cache import read_reports, write_report

from .context import AnalysisResult, RunContext
from .middleware import last_ai_text
from .orchestrator import SUBAGENT_NAMES, build_orchestrator
from .tools.visual import analyze_kline_chart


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

        agent = build_orchestrator(ctx, model_factory=self.model_factory)
        result = agent.invoke(
            {"messages": [{"role": "user", "content": build_user_input(ctx, question)}]},
            config={"recursion_limit": 150},
        )

        final_text = last_ai_text(result.get("messages", []))
        reports = read_reports(ctx.date, ctx.symbol)
        logger.info(
            "DeepAnalysisRunner finished: "
            + ", ".join(f"{k}={'ok' if v != '无结果' else 'missing'}" for k, v in reports.items())
        )
        return AnalysisResult(context=ctx, final_text=final_text, reports=reports)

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
        ctx = RunContext.build(symbol, symbol_name, use_cache=False)
        try:
            text = analyze_kline_chart(ctx.symbol, ctx)
        except Exception as e:
            logger.error(f"visual analysis failed for {ctx.symbol}: {e}")
            text = f"K 线图分析失败：{e}"
        write_report(ctx.date, ctx.symbol, "visualAgent", text)
        return text
