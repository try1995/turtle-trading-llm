"""Tools for the investmentAgent sub-agent."""
from langchain_core.tools import tool

from tools.aktools import (
    stock_atr_value,
    stock_donchian_channel,
    stock_risk_metrics,
    stock_trend_template,
    stock_volume_breakout,
)
from tools.cache import read_report

from ..context import RunContext
from ._utils import normalize_symbol

_REPORT_SECTIONS = (
    ("dataAgent", "行情及技术指标解析"),
    ("reportAgent", "研报解析"),
    ("publicOptionAgent", "舆情解析"),
    ("visualAgent", "K 线图解析"),
)


def build_investment_tools(ctx: RunContext) -> list:
    @tool
    def read_analysis_reports(symbol: str) -> str:
        """读取 dataAgent、reportAgent、publicOptionAgent、visualAgent 的分析报告。"""
        symbol = normalize_symbol(symbol, ctx)
        parts = []
        for agent_name, title in _REPORT_SECTIONS:
            parts.append(f"## {title}（{agent_name}）\n\n{read_report(ctx.date, symbol, agent_name)}")
        return "\n\n".join(parts)

    def _framework(fn, symbol: str) -> str:
        try:
            return fn(normalize_symbol(symbol, ctx), ctx.date)
        except Exception as e:
            return f"工具执行失败：{e}"

    @tool
    def get_donchian_channel(symbol: str) -> str:
        """计算 20 日唐奇安通道、10/55 日止损位，用于海龟交易法突破与止损判断。"""
        return _framework(stock_donchian_channel, symbol)

    @tool
    def get_atr_value(symbol: str) -> str:
        """计算 14 日 ATR、1/1.5/2 倍 ATR 止损位和波动率，用于仓位与风控。"""
        return _framework(stock_atr_value, symbol)

    @tool
    def get_trend_template(symbol: str) -> str:
        """执行马克·米勒维尼 SEPA 趋势模板 6 条规则检查。"""
        return _framework(stock_trend_template, symbol)

    @tool
    def get_volume_breakout(symbol: str) -> str:
        """检测成交量是否放量突破 50 日均量，计算量比和近 5 日量能趋势。"""
        return _framework(stock_volume_breakout, symbol)

    @tool
    def get_risk_metrics(symbol: str) -> str:
        """计算格雷厄姆价值检查、ROE、PEG、毛利率、盈利增长和风险收益比。"""
        return _framework(stock_risk_metrics, symbol)

    return [
        read_analysis_reports,
        get_donchian_channel,
        get_atr_value,
        get_trend_template,
        get_volume_breakout,
        get_risk_metrics,
    ]
