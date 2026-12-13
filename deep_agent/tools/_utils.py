"""Shared helpers for sub-agent tools."""
import re


def normalize_symbol(symbol: str, ctx) -> str:
    """Return a 6-digit code.

    Models occasionally pass the stock name (or a name/code mix) to a tool even
    though the task is scoped to one symbol.  Fall back to the run context's
    symbol when the argument is not a 6-digit code.
    """
    value = (symbol or "").strip().split(".")[0]
    if re.fullmatch(r"\d{6}", value):
        return value
    ctx_symbol = (getattr(ctx, "symbol", "") or "").strip().split(".")[0]
    if re.fullmatch(r"\d{6}", ctx_symbol):
        return ctx_symbol
    return value
