"""A-share symbol lookup tool."""
from langchain_core.tools import tool


@tool
def resolve_stock_symbol(query: str) -> str:
    """根据股票代码或名称查询 A 股标的，返回「代码 名称 交易所」列表。

    Args:
        query: 6 位股票代码或股票名称（支持模糊匹配）。
    """
    query = (query or "").strip()
    if not query:
        return "请输入股票代码或名称"
    try:
        from sqlalchemy import or_, select

        from tools.sql_utils import AStockInfos, find_record

        smt = (
            select(AStockInfos)
            .where(or_(AStockInfos.symbol == query, AStockInfos.name.contains(query)))
            .limit(10)
        )
        records = find_record(smt)
    except Exception as e:
        return f"查询失败：{e}"

    if not records:
        return f"未找到与「{query}」匹配的 A 股标的"

    rows = []
    for record in records:
        info: AStockInfos = record["AStockInfos"]
        rows.append(f"{info.symbol} {info.name or ''} {info.jys or ''}".strip())
    return "\n".join(rows)
