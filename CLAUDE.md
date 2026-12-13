# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A multi-agent A-share analysis system built on **LangChain Deep Agents** (`deepagents.create_deep_agent`). An orchestrator plans with the built-in `write_todos` tool and delegates to five declarative sub-agents via the built-in `task` tool. Reports are written to `.pyturtlecache/{date}/{symbol}/{agent}.md`; email/Server酱 delivery happens deterministically after the agent run.

## Architecture

```
DeepAnalysisRunner (deep_agent/runner.py)
    └── create_deep_agent (deep_agent/orchestrator.py)
          ├── write_todos (built-in)
          ├── task → dataAgent
          ├── task → reportAgent
          ├── task → publicOptionAgent
          ├── task → visualAgent
          ├── task → investmentAgent  (must run last)
          └── SaveReportMiddleware × 5 → .pyturtlecache/{date}/{symbol}/{agent}.md
```

### Key modules

- **deep_agent/runner.py**: `DeepAnalysisRunner` — the only public entry point. `run()`, `run_many()`, `run_visual()`.
- **deep_agent/context.py**: `RunContext` (date, symbol, cache status, report paths) and `AnalysisResult`.
- **deep_agent/orchestrator.py**: builds the orchestrator and five declarative `SubAgent` specs.
- **deep_agent/middleware.py**: `SaveReportMiddleware` saves each sub-agent's final AI message to disk.
- **deep_agent/prompts.py**: orchestrator and sub-agent prompts (including the 8-framework investment scoring rules).
- **deep_agent/tools/**: LangChain tools grouped by domain:
  - `market.py` — fundamentals, technicals, peer comparison (dates bound via `RunContext`)
  - `research.py` — research reports
  - `sentiment.py` — news + Tavily
  - `visual.py` — K-line chart analysis (calls the VL model internally)
  - `investment.py` — read reports + Donchian/ATR/SEPA/volume/risk tools
  - `symbol.py` — code/name lookup
- **deep_agent/delivery.py**: `compose_report`, `send_email`, `deliver` (Server酱 first, email fallback).
- **tools/**: data-source infrastructure (`aktools.py`, `zttools.py`, `search.py`, `sql_utils.py`, `send_email.py`, `common.py`, `cache.py`).

### Tool registration

Tools are LangChain `@tool` functions. Per-run tools are created by `build_*_tools(ctx)` factories so the trade date and symbol context are bound via closures; the model only passes the 6-digit stock code (and optional lookback days).

## Environment Setup

Requires **Python 3.11+** (`deepagents` requirement).

```bash
conda create -n turtle-llm311 python=3.11 -y
conda activate turtle-llm311
conda install -c conda-forge ta-lib -y
pip install -r requirements.txt
```

Copy `env_example` to `.env` and configure:

```bash
# Required
api_key="sk-..."
base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
model="qwen-plus-latest"

# Optional per-role overrides
deepAgentModel="qwen-max"       # orchestrator
dataAgentModel="qwen-max"
reportAgentModel="qwen-long-latest"
publicOptionAgentModel="qwen-max"
investmentAgentModel="qwen3-max"
vlAgentModel="qwen-vl-plus"     # vision model for chart analysis

# Database (symbol lookup)
DATABASE_URL="mysql+pymysql://..."

# Delivery
smtp_user / smtp_password / smtp_server / toaddrs
SERVER_JIO_KEY="..."

# Third-party APIs
TAVILY_API_KEY="..."
ZT_TOKEN="..."
```

## Development Commands

### Install dependencies
```bash
pip install -r requirements.txt
```

### Run end-to-end smoke test
```bash
python test_runner.py --symbol 601601 --no-cache
python test_runner.py --symbol 601601 --use-cache
python test_runner.py --symbol 601601 --no-cache --debug   # DEBUG logs
python test_runner.py --symbol 601601 --no-cache --no-stream
```

### Run a single qinglong task
```bash
python qinglong/position_symbol.py tenant_name
python qinglong/analyse_kline.py tenant_name
python qinglong/update_trade_date.py
```

### Syntax check
```bash
python -m compileall deep_agent tools qinglong
```

## Important Design Patterns

### Date handling
`RunContext.build()` calls `get_trade_date()` (which reads `.pyturtlecache/tradeData`) and picks the latest trading day. Before 09:30 on a trading day it uses the previous trading day. `date_desc` is injected into prompts and tool closures.

### Cache / report layout
- Reports: `.pyturtlecache/{date}/{symbol}/{agent}.md`
- Trade calendar: `.pyturtlecache/tradeData` (written by `qinglong/update_trade_date.py`)
- PDF parse cache: `.pyturtlecache/cache/{md5}`

`RunContext.cache_status()` marks a report as reusable when the file exists. `investmentAgent` is only reusable when all four prerequisite reports exist. The orchestrator receives the cache status in its user message and skips cached sub-agents.

### Report persistence
Each sub-agent's final AI message must be the complete Markdown report. `SaveReportMiddleware.after_agent()` writes it to the expected path. The investment agent reads reports with the `read_analysis_reports` tool; `delivery.compose_report()` reads them again for the email/Server酱 payload.

### Orchestration
The orchestrator prompt mandates the order `dataAgent → reportAgent → publicOptionAgent → visualAgent → investmentAgent`, requires each `task` description to include the stock code/name, and forbids the default `general-purpose` sub-agent. `investmentAgent` must run last because it reads the other reports.

### Visual analysis
K-line images cannot be passed reliably through tool messages. The `visualAgent` sub-agent calls `analyze_kline_chart_tool`, which downloads intraday/daily/weekly charts, converts them to base64 and calls `create_vl_model("visualAgent")` internally, returning text.

### Delivery
`deliver()` tries Server酱 (`push_server_jio`) first and falls back to SMTP email. Email uses the existing HTML template in `tools/send_email.py`; tables get CSS via the `markdown` extension.

### Observability
`deep_agent/logging_config.py` configures both loguru and stdlib logging (Deep Agents/LangChain/LangGraph). `DeepAnalysisRunner.run()` prints the orchestrator/sub-agent models via `log_model_summary()`, uses `agent.stream(stream_mode=["messages", "updates", "values"])` to print model tokens, and logs graph steps; `ToolLoggingMiddleware` logs every tool call/result. Set `DEEP_AGENT_STREAM=0` (or `--no-stream`) to use `invoke()` instead; set `LOG_LEVEL=DEBUG` (or `--debug`) for verbose logs.

## Agent-Specific Notes

- **dataAgent**: covers fundamentals, technicals, and peer comparison in one report.
- **reportAgent**: extracts ratings, target prices, earnings forecasts, and risks from research PDFs.
- **publicOptionAgent**: classifies sentiment and key events from news/Tavily.
- **visualAgent**: text-only sub-agent; vision work happens inside its tool.
- **investmentAgent**: applies the 8-framework scoring table defined in `deep_agent/prompts.py` and produces the final recommendation.

## Database

SQLAlchemy via `tools/sql_utils.py`. `AStockInfos` maps symbol → name/exchange; `RunContext.build()` and `resolve_stock_symbol` use it.

## Removed Legacy

The old `PlanAgent`/`baseAgent`/LangGraph `graph/`, `schemas.py`, `tools/langchain_tools.py`, `backtest.py`, and non-retained qinglong scripts have been removed. Do not reintroduce them; extend the Deep Agents sub-agent/tool structure instead.
