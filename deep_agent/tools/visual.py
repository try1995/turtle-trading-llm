"""K-line chart analysis tool.

The sub-agent model is text-only; this tool downloads the charts, calls the
vision-language model internally and returns plain text.
"""
import base64

import requests as req
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from loguru import logger

from llm_factory import create_vl_model
from tools.common import get_market

from ..context import RunContext
from ._utils import normalize_symbol

_VL_SYSTEM_PROMPT = """你是一名股票 K 线图分析专家。
请根据用户提供的分时图、日线和周线图，客观分析以下内容：
1. 当前趋势（上升/下降/震荡）及趋势强度；
2. 关键支撑位和压力位；
3. 量价配合情况；
4. 短期（1-5 个交易日）需要注意的风险或信号。
只做客观分析，不给出投资建议。输出简洁的中文 Markdown。"""


def url_to_base64(image_url: str) -> str:
    """Download an image and return a base64 data URI."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.0"
    }
    response = req.get(image_url, headers=headers, timeout=30)
    response.raise_for_status()
    if not response.content:
        raise ValueError(f"Empty image content from {image_url}")
    content_type = response.headers.get("content-type", "image/jpeg")
    encoded = base64.b64encode(response.content).decode("utf-8")
    return f"data:{content_type};base64,{encoded}"


def analyze_kline_chart(symbol: str, ctx: RunContext) -> str:
    """Analyze the intraday/daily/weekly K-line charts with the VL model."""
    symbol = normalize_symbol(symbol, ctx)
    symbol_full = get_market(symbol) + symbol
    image_urls = [
        f"http://image.sinajs.cn/newchart/min/n/{symbol_full}.gif",
        f"http://image.sinajs.cn/newchart/daily/n/{symbol_full}.gif",
        f"http://image.sinajs.cn/newchart/weekly/n/{symbol_full}.gif",
    ]

    content: list[dict] = []
    loaded = 0
    for url in image_urls:
        try:
            content.append(
                {"type": "image_url", "image_url": {"url": url_to_base64(url)}}
            )
            loaded += 1
        except Exception as e:
            logger.warning(f"Failed to load k-line image {url}: {e}")

    if not loaded:
        return "无法获取 K 线图数据"

    content.append(
        {
            "type": "text",
            "text": (
                f"{ctx.date_desc}，股票：{ctx.symbol_name}({symbol})。\n"
                "请根据以上分时图、日线图、周线图分析趋势、支撑压力和量价关系。"
            ),
        }
    )

    model = create_vl_model("visualAgent")
    response = model.invoke(
        [SystemMessage(content=_VL_SYSTEM_PROMPT), HumanMessage(content=content)]
    )
    text = response.content
    if isinstance(text, list):
        text = "\n".join(
            part.get("text", "") for part in text if isinstance(part, dict)
        )
    return str(text)


def build_visual_tools(ctx: RunContext) -> list:
    @tool
    def analyze_kline_chart_tool(symbol: str) -> str:
        """下载分时、日线、周线 K 线图并调用视觉模型分析趋势、支撑压力与量价关系。"""
        try:
            return analyze_kline_chart(symbol, ctx)
        except Exception as e:
            return f"工具执行失败：{e}"

    return [analyze_kline_chart_tool]
