"""Manual qinglong smoke test.

Set a tenant environment variable (JSON) first, e.g.:
    export tenant_test='{"name":"总裁","toaddrs":"a@b.com","exclude_symbol":"",
                          "position_symbol":"601601","ignore_trade_day":true}'
    python test_qionglong_task.py
"""
import os

from dotenv import load_dotenv

from qinglong.position_symbol import run_tenant

load_dotenv()

if __name__ == "__main__":
    env_name = os.environ.get("TENANT_ENV", "tenant_test")
    tenant_raw = os.environ.get(env_name, "")
    if not tenant_raw:
        raise SystemExit(f"未定义环境变量 {env_name}")
    run_tenant(tenant_raw)
