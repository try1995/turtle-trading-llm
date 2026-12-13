# 每日持仓分析, 建议设置每天盘后跑
import os
import sys

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(project_root)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from datetime import datetime

from loguru import logger

from deep_agent import DeepAnalysisRunner, compose_report, deliver
from deep_agent.logging_config import setup_logging
from tools.all_types import Tenant
from tools.aktools import get_trade_date
from tools.github_tools import github_stock_analysis

setup_logging()


def position_symbol_task(symbols: list[str], toaddrs: list[str], dear: str = "总裁"):
    runner = DeepAnalysisRunner()
    for symbol in symbols:
        max_retry = 3
        while max_retry:
            try:
                result = runner.run(
                    symbol, f"详细分析{symbol}行情情况，提供交易建议"
                )
                deliver(
                    compose_report(result),
                    subject=f"持仓{symbol}分析",
                    recipients=toaddrs,
                    dear=dear,
                )
                break
            except Exception as e:
                logger.error(f"分析{symbol}失败: {e}")
                max_retry -= 1


def daily_task(tenant: Tenant):
    now = datetime.now().strftime("%Y%m%d")
    if now not in get_trade_date() and not tenant.ignore_trade_day:
        logger.info("未在交易日，跳过")
        return

    # try:
    #     res = github_stock_analysis(tenant.position_symbol)
    #     logger.info(f"github_stock_analysis: {res}")
    # except Exception as e:
    #     logger.error(f"github_stock_analysis 触发失败: {e}")

    position_symbol_task(
        tenant.position_symbol.split("|"),
        tenant.toaddrs.split("|"),
        dear=tenant.name,
    )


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
