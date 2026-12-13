"""News and public-opinion tools for the publicOptionAgent sub-agent."""
from langchain_core.tools import tool

from tools.aktools import stock_news_em
from tools.search import symbol_tavily_search

from ..context import RunContext
from ._utils import normalize_symbol


def build_sentiment_tools(ctx: RunContext) -> list:
    @tool
    def get_stock_news(symbol: str) -> str:
        """获取个股相关新闻，包括标题、内容、发布时间和来源。"""
        try:
            return stock_news_em(normalize_symbol(symbol, ctx))
        except Exception as e:
            return f"工具执行失败：{e}"

    @tool
    def search_stock_sentiment(symbol: str, symbol_name: str = "") -> str:
        """搜索雪球、股吧等平台的个股讨论和网络舆情。"""
        try:
            return symbol_tavily_search(
                normalize_symbol(symbol, ctx), symbol_name or ctx.symbol_name
            )
        except Exception as e:
            return f"工具执行失败：{e}"

    return [get_stock_news, search_stock_sentiment]
