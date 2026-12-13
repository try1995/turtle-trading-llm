"""Build the Deep Agents orchestrator and its declarative sub-agents."""
from __future__ import annotations

import os

from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend

import config
from llm_factory import create_model

from .context import RunContext
from .middleware import (
    OrderedTaskMiddleware,
    SaveReportMiddleware,
    ToolLoggingMiddleware,
)
from .prompts import (
    data_agent_prompt,
    investment_agent_prompt,
    orchestrator_prompt,
    public_option_agent_prompt,
    report_agent_prompt,
    visual_agent_prompt,
)
from .tools.investment import build_investment_tools
from .tools.market import build_market_tools
from .tools.research import build_research_tools
from .tools.sentiment import build_sentiment_tools
from .tools.symbol import resolve_stock_symbol
from .tools.visual import build_visual_tools

SUBAGENT_NAMES = (
    "dataAgent",
    "reportAgent",
    "publicOptionAgent",
    "visualAgent",
    "investmentAgent",
)


def build_subagents(ctx: RunContext, model_factory=create_model) -> list[dict]:
    """Return the five declarative Deep Agents sub-agent specs."""
    return [
        {
            "name": "dataAgent",
            "description": "获取并分析基本面、技术面、同行对比数据，输出数据与指标分析报告。",
            "system_prompt": data_agent_prompt(ctx),
            "tools": build_market_tools(ctx),
            "model": model_factory("dataAgent"),
            "middleware": [
                ToolLoggingMiddleware("dataAgent/"),
                SaveReportMiddleware("dataAgent", ctx),
            ],
        },
        {
            "name": "reportAgent",
            "description": "获取并分析个股研报，提取评级、盈利预测、目标价和风险提示。",
            "system_prompt": report_agent_prompt(ctx),
            "tools": build_research_tools(ctx),
            "model": model_factory("reportAgent"),
            "middleware": [
                ToolLoggingMiddleware("reportAgent/"),
                SaveReportMiddleware("reportAgent", ctx),
            ],
        },
        {
            "name": "publicOptionAgent",
            "description": "获取并分析个股新闻与网络舆情，判断情绪倾向和潜在影响。",
            "system_prompt": public_option_agent_prompt(ctx),
            "tools": build_sentiment_tools(ctx),
            "model": model_factory("publicOptionAgent"),
            "middleware": [
                ToolLoggingMiddleware("publicOptionAgent/"),
                SaveReportMiddleware("publicOptionAgent", ctx),
            ],
        },
        {
            "name": "visualAgent",
            "description": "分析分时、日线、周线 K 线图，判断趋势、支撑压力和量价关系。",
            "system_prompt": visual_agent_prompt(ctx),
            "tools": build_visual_tools(ctx),
            "model": model_factory("visualAgent"),
            "middleware": [
                ToolLoggingMiddleware("visualAgent/"),
                SaveReportMiddleware("visualAgent", ctx),
            ],
        },
        {
            "name": "investmentAgent",
            "description": (
                "读取 dataAgent/reportAgent/publicOptionAgent/visualAgent 的报告，"
                "按 8 套框架给出综合评分和投资建议。必须最后执行。"
            ),
            "system_prompt": investment_agent_prompt(ctx),
            "tools": build_investment_tools(ctx),
            "model": model_factory("investmentAgent"),
            "middleware": [
                ToolLoggingMiddleware("investmentAgent/"),
                SaveReportMiddleware("investmentAgent", ctx),
            ],
        },
    ]


def build_orchestrator(ctx: RunContext, model_factory=create_model):
    """Create the compiled Deep Agents graph for one analysis run."""
    return create_deep_agent(
        model=model_factory("planAgent"),
        tools=[resolve_stock_symbol],
        system_prompt=orchestrator_prompt(ctx),
        subagents=build_subagents(ctx, model_factory=model_factory),
        middleware=[
            ToolLoggingMiddleware("orchestrator/"),
            OrderedTaskMiddleware(ctx),
        ],
        backend=FilesystemBackend(
            root_dir=os.path.abspath(config.cache_dir), virtual_mode=True
        ),
        name="turtle-deep-agent",
    )
