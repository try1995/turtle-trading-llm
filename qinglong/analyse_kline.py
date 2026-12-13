# 每日 K 线图分析，可每周/每天跑
import os
import sys

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(project_root)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from datetime import datetime

from loguru import logger

from deep_agent import DeepAnalysisRunner, deliver
from deep_agent.delivery import kline_image
from deep_agent.logging_config import setup_logging
from tools.all_types import Tenant
from tools.aktools import get_trade_date
from tools.daily_stock_analysis import analysis_stock

setup_logging()


def analysis_task(tenant: Tenant):
    runner = DeepAnalysisRunner()
    for symbol in tenant.position_symbol.split("|"):
        try:
            text = runner.run_visual(symbol)
            md = kline_image(symbol) + "\n\n" + text
            deliver(
                md,
                subject=f"持仓盘中分析-{symbol}",
                recipients=tenant.toaddrs.split("|"),
                dear=tenant.name,
            )
            analysis_stock(symbol)
        except Exception as e:
            logger.error(f"分析{symbol}失败: {e}")


def daily_task(tenant: Tenant):
    now = datetime.now().strftime("%Y%m%d")
    if now not in get_trade_date():
        logger.info("未在交易日，跳过")
        return
    analysis_task(tenant)


def run_tenant(tenant_raw: str):
    tenant = Tenant.model_validate_json(tenant_raw)
    daily_task(tenant)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        arg1 = sys.argv[1]
        logger.info(f"tenant参数：{arg1}")
        tenant_raw = os.environ.get(arg1, "")
        if tenant_raw:
            run_tenant(tenant_raw)
        else:
            logger.error(f"未定义环境变量{arg1}")
    else:
        logger.error("未定义tenant")
