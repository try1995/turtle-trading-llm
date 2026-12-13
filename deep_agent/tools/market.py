"""Market-data tools for the dataAgent sub-agent.

Dates are bound to the current :class:`RunContext`; the model only needs to pass
the stock code (and optional lookback window), which keeps tool calls reliable.
"""
from datetime import datetime, timedelta

from langchain_core.tools import tool

from tools.aktools import (
    get_indicators,
    stock_board_industry_summary_ths,
    stock_financial_report_sina,
    stock_individual_fund_flow,
    stock_value_em,
    stock_zh_growth_comparison_em,
    stock_zh_scale_comparison_em,
    stock_zh_valuation_comparison_em,
)
from tools.zttools import (
    zt_stock_boll,
    zt_stock_hist_price,
    zt_stock_info,
    zt_stock_kdj,
    zt_stock_latest_price,
    zt_stock_ma,
    zt_stock_macd,
)

from ..context import RunContext
from ._utils import normalize_symbol


def build_market_tools(ctx: RunContext) -> list:
    """Build the dataAgent tool list bound to *ctx*."""

    def _call(fn, symbol: str, *args) -> str:
        try:
            return fn(normalize_symbol(symbol, ctx), *args)
        except Exception as e:
            return f"工具执行失败：{e}"

    def start_date(days: int) -> str:
        return (
            datetime.strptime(ctx.date, "%Y%m%d") - timedelta(days=days)
        ).strftime("%Y%m%d")

    @tool
    def get_price_history(symbol: str, days: int = 120) -> str:
        """获取股票日线历史行情，包含开高低收、成交量、涨跌幅等。"""
        return _call(zt_stock_hist_price, symbol, start_date(days), ctx.date)

    @tool
    def get_latest_price(symbol: str) -> str:
        """获取股票最新 5 分钟级别行情。"""
        return _call(zt_stock_latest_price, symbol)

    @tool
    def get_stock_profile(symbol: str) -> str:
        """获取股票基础信息：名称、上市日期、涨跌停价、股本、停牌状态等。"""
        return _call(zt_stock_info, symbol)

    @tool
    def get_kdj(symbol: str, days: int = 120) -> str:
        """获取 KDJ 指标数据，用于判断超买超卖与买卖信号。"""
        return _call(zt_stock_kdj, symbol, start_date(days), ctx.date)

    @tool
    def get_boll(symbol: str, days: int = 120) -> str:
        """获取布林带 BOLL 指标数据，用于判断波动区间与趋势强度。"""
        return _call(zt_stock_boll, symbol, start_date(days), ctx.date)

    @tool
    def get_ma(symbol: str, days: int = 400) -> str:
        """获取 MA5/10/20/30/60/120/250 等多周期均线数据。"""
        return _call(zt_stock_ma, symbol, start_date(days), ctx.date)

    @tool
    def get_macd(symbol: str, days: int = 120) -> str:
        """获取 MACD 指标数据，用于判断趋势与买卖时机。"""
        return _call(zt_stock_macd, symbol, start_date(days), ctx.date)

    @tool
    def get_technical_indicators(symbol: str, days: int = 120) -> str:
        """获取 MA20、RSI14、MACD、ATR14、OBV 等技术指标汇总。"""
        return _call(get_indicators, symbol, ctx.date, days)

    @tool
    def get_fund_flow(symbol: str) -> str:
        """获取个股资金流向：主力/大单/中单/小单净流入。"""
        return _call(stock_individual_fund_flow, symbol, ctx.date)

    @tool
    def get_financial_reports(symbol: str) -> str:
        """获取资产负债表、利润表、现金流量表。"""
        return _call(stock_financial_report_sina, symbol)

    @tool
    def get_valuation(symbol: str) -> str:
        """获取 PE(TTM)、PB、PEG、市值、股息率等估值指标。"""
        return _call(stock_value_em, symbol, ctx.date)

    @tool
    def get_growth_comparison(symbol: str) -> str:
        """获取营收、净利润、毛利率等成长性指标及同行对比。"""
        return _call(stock_zh_growth_comparison_em, symbol)

    @tool
    def get_valuation_comparison(symbol: str) -> str:
        """获取 PE/PB/PS 等估值指标的同行对比。"""
        return _call(stock_zh_valuation_comparison_em, symbol)

    @tool
    def get_scale_comparison(symbol: str) -> str:
        """获取市值、营收、净利润等规模指标的同行对比。"""
        return _call(stock_zh_scale_comparison_em, symbol)

    @tool
    def get_industry_summary(symbol: str) -> str:
        """获取股票所属行业板块的涨跌、资金流、领涨股等概要。"""
        return _call(stock_board_industry_summary_ths, symbol)

    return [
        get_price_history,
        get_latest_price,
        get_stock_profile,
        get_kdj,
        get_boll,
        get_ma,
        get_macd,
        get_technical_indicators,
        get_fund_flow,
        get_financial_reports,
        get_valuation,
        get_growth_comparison,
        get_valuation_comparison,
        get_scale_comparison,
        get_industry_summary,
    ]
