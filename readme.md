## 📈 多智能体股票分析工具

基于 **LangChain Deep Agents** 的多智能体 A 股分析系统。编排器使用内置的 `write_todos` 规划任务，通过 `task` 把工作分派给 5 个专业子 Agent，分析报告落盘到 `.pyturtlecache`，最后自动通过 Server酱或邮件推送。

### 数据来源

| 数据源 | 说明 |
| ---- | ---- |
| AkShare | 实时/历史行情、财务数据、技术指标 |
| 研报平台 | 个股研报 PDF 解析 |
| 新闻资讯 | 公开舆情信息采集 |
| 图智 API | 补充行情数据 |

---

### 🤖 智能体架构

```
DeepAnalysisRunner
    └── create_deep_agent (orchestrator)
          ├── write_todos                         # 内置任务规划
          ├── task → dataAgent                    # 基本面 / 技术面 / 同行对比
          ├── task → reportAgent                  # 研报解析
          ├── task → publicOptionAgent            # 新闻舆情
          ├── task → visualAgent                  # 分时/日线/周线 K 线图
          └── task → investmentAgent              # 8 套框架综合评分（最后执行）
                │
                └── SaveReportMiddleware → .pyturtlecache/{date}/{symbol}/{agent}.md
```

| 子 Agent | 职责 | 输出文件 |
| --- | --- | --- |
| **dataAgent** | 行情、财务、技术指标、同行对比 | `dataAgent.md` |
| **reportAgent** | 研报评级、盈利预测、目标价、风险 | `reportAgent.md` |
| **publicOptionAgent** | 新闻与网络舆情情绪分析 | `publicOptionAgent.md` |
| **visualAgent** | 分时图、日线、周线 K 线图分析 | `visualAgent.md` |
| **investmentAgent** | 读取前四份报告，按 8 套框架综合评分 | `investmentAgent.md` |

---

### 🚀 快速上手

#### 1. 环境要求

- Python **3.11+**（`deepagents` 要求）
- 建议新建 conda 环境：

```bash
conda create -n turtle-llm311 python=3.11 -y
conda activate turtle-llm311
conda install -c conda-forge ta-lib -y
pip install -r requirements.txt
```

#### 2. 配置环境变量

```bash
cp env_example .env
# 编辑 .env 文件，填入必要参数
```

**必需配置：**
```bash
api_key="sk-..."              # OpenAI 兼容接口 API Key
base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
model="qwen-plus-latest"      # 默认模型
```

**可选配置：**
```bash
# 编排模型（默认回退到 model）
deepAgentModel="qwen-max"

# 各子 Agent 专用模型
dataAgentModel="qwen-max"
vlAgentModel="qwen-vl-plus"
reportAgentModel="qwen-long-latest"
publicOptionAgentModel="qwen-max"
investmentAgentModel="qwen3-max"

# 数据库（股票代码/名称解析需要）
DATABASE_URL="mysql+pymysql://user:password@host:3306/dbname"

# 邮件推送
smtp_user="your@email.com"
smtp_password="your_password"
smtp_server="smtp.example.com"
toaddrs="recipient1@email.com|recipient2@email.com"

# 第三方 API
TAVILY_API_KEY="..."
ZT_TOKEN="..."
SERVER_JIO_KEY="..."          # Server酱推送
```

#### 3. 运行分析

```bash
# 首次运行（忽略缓存；默认流式输出）
python test_runner.py --symbol 601601 --no-cache

# 使用缓存
python test_runner.py --symbol 601601 --use-cache

# 输出 DEBUG 日志（包含 LangChain/Deep Agents 的库日志）
python test_runner.py --symbol 601601 --no-cache --debug

# 关闭流式输出，改用 invoke
python test_runner.py --symbol 601601 --no-cache --no-stream
```

运行时会打印：
- 当前编排器与各子 Agent 使用的模型；
- 每个 graph step、`task` 分派和工具调用/结果；
- 模型流式 token（`stream_mode="messages"`）。

环境变量：
```bash
LOG_LEVEL=INFO          # TRACE/DEBUG/INFO/WARNING/ERROR
DEEP_AGENT_STREAM=1     # 0 关闭流式输出
```

**代码调用：**
```python
from deep_agent import DeepAnalysisRunner, compose_report, deliver

runner = DeepAnalysisRunner()
result = runner.run("601601", "详细分析601601行情情况，提供交易建议",
                    symbol_name="中国太保", use_cache=True)
md = compose_report(result)
deliver(md, subject="中国太保分析报告", recipients=["your@email.com"])
```

---

### 📦 青龙定时任务集成

仅保留以下 5 个脚本：

| 脚本 | 功能 |
| ---- | ---- |
| `position_symbol.py` | 持仓股票每日分析（推荐） |
| `analyse_kline.py` | 持仓股票 K 线图分析 |
| `xlsx_symbol.py` | 从 xlsx 读取股票并筛选高分标的深入分析 |
| `update_symbol_infos.py` | 更新 A 股代码/名称表（每年一次） |
| `update_trade_date.py` | 更新交易日历缓存（每年一次） |

示例：
```bash
try1995_turtle-trading-llm/qinglong/position_symbol.py tenant_name
# 每天盘后
# 30 15 * * *
```

租户环境变量（JSON）：
```bash
tenant_tenant_name='{
  "name": "租户名称",
  "toaddrs": "email1@example.com|email2@example.com",
  "exclude_symbol": "",
  "position_symbol": "000001|600000|600036",
  "ignore_trade_day": false
}'
```

推送顺序：优先 Server酱（`SERVER_JIO_KEY`），失败或无配置时回退 SMTP 邮件。

---

### 💾 缓存机制

- **分析报告**：`.pyturtlecache/{交易日期}/{股票代码}/{agent}.md`
  - `dataAgent.md`、`reportAgent.md`、`publicOptionAgent.md`、`visualAgent.md`、`investmentAgent.md`
- **交易日历**：`.pyturtlecache/tradeData`（由 `qinglong/update_trade_date.py` 更新）
- **研报 PDF 解析缓存**：`.pyturtlecache/cache/{md5_hash}`

`use_cache=True` 时会跳过已存在的报告；`investmentAgent` 只有在四份前置报告都存在时才会复用缓存。

---

### 📂 项目结构

```
turtle-trading-llm/
├── deep_agent/                 # Deep Agents 实现
│   ├── runner.py               # DeepAnalysisRunner（唯一入口）
│   ├── context.py              # RunContext / AnalysisResult
│   ├── orchestrator.py         # create_deep_agent + 5 个子 Agent
│   ├── middleware.py           # SaveReportMiddleware
│   ├── prompts.py              # 编排器与子 Agent prompts
│   ├── delivery.py             # compose_report / email / Server酱
│   └── tools/                  # LangChain tools
│       ├── market.py
│       ├── research.py
│       ├── sentiment.py
│       ├── visual.py
│       ├── investment.py
│       └── symbol.py
├── tools/                      # 数据源与基础设施
│   ├── aktools.py
│   ├── zttools.py
│   ├── search.py
│   ├── sql_utils.py
│   ├── common.py
│   ├── cache.py
│   └── send_email.py
├── qinglong/                   # 5 个定时任务脚本
├── test_runner.py              # 端到端冒烟测试
├── llm_factory.py              # 模型工厂
├── config.py
└── requirements.txt
```

---

### ⚠️ 免责声明

> 本项目仅供学习与研究参考，所有分析结果基于公开数据和算法生成，不构成任何投资建议。投资有风险，入市需谨慎。
