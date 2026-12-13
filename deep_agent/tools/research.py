"""Research-report tools for the reportAgent sub-agent."""
from langchain_core.tools import tool

from tools.aktools import stock_research_report_ex

from ..context import RunContext
from ._utils import normalize_symbol


def build_research_tools(ctx: RunContext) -> list:
    @tool
    def get_research_reports(symbol: str) -> str:
        """获取个股最近几期研报的 PDF 解析内容，用于分析机构观点和盈利预测。"""
        try:
            return stock_research_report_ex(normalize_symbol(symbol, ctx), ctx.date)
        except Exception as e:
            return f"工具执行失败：{e}"

    return [get_research_reports]
