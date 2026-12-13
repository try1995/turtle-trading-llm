from pydantic import BaseModel


class Tenant(BaseModel):
    name: str = "总裁"
    toaddrs: str
    exclude_symbol: str
    position_symbol: str
    ignore_trade_day: bool = False
