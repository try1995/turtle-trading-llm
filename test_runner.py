"""Smoke test / CLI for the Deep Agents runner.

Examples:
    python test_runner.py --symbol 601601 --no-cache
    python test_runner.py --symbol 601601 --use-cache
"""
import argparse
import os
import sys

project_root = os.path.abspath(os.path.dirname(__file__))
os.chdir(project_root)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from dotenv import load_dotenv

load_dotenv()

from loguru import logger

from deep_agent import DeepAnalysisRunner, compose_report
from deep_agent.logging_config import setup_logging


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--symbol", default="601601")
    parser.add_argument("--name", default="")
    parser.add_argument(
        "--question",
        default="详细分析{symbol}行情情况，提供交易建议",
        help="支持 {symbol} 占位符",
    )
    cache_group = parser.add_mutually_exclusive_group()
    cache_group.add_argument(
        "--no-cache", action="store_true", help="忽略已有报告，强制重跑"
    )
    cache_group.add_argument(
        "--use-cache", action="store_true", help="复用已有报告（默认行为）"
    )
    parser.add_argument("--debug", action="store_true", help="输出 DEBUG 日志")
    parser.add_argument(
        "--no-stream", action="store_true", help="关闭模型流式输出，改用 invoke"
    )
    args = parser.parse_args()

    setup_logging("DEBUG" if args.debug else None)
    if args.no_stream:
        os.environ["DEEP_AGENT_STREAM"] = "0"

    logger.info(
        f"runner smoke test: symbol={args.symbol} "
        f"use_cache={not args.no_cache} stream={not args.no_stream}"
    )
    runner = DeepAnalysisRunner()
    result = runner.run(
        args.symbol,
        args.question.format(symbol=args.symbol),
        symbol_name=args.name,
        use_cache=not args.no_cache,
    )

    print("\n" + "=" * 80)
    print(f"reports dir: {result.context.report_dir}")
    for name, content in result.reports.items():
        print(f"{name}: {'ok' if content != '无结果' else 'missing'}")
    print("=" * 80 + "\n")
    print(compose_report(result))


if __name__ == "__main__":
    main()
