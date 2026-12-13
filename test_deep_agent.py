"""Offline tests for the Deep Agents pipeline (no network calls)."""
import os
import shutil

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from deep_agent.context import AnalysisResult, RunContext
from deep_agent.delivery import compose_report
from deep_agent.middleware import (
    OrderedTaskMiddleware,
    SaveReportMiddleware,
    last_ai_text,
)

TEST_DATE = "19700101"
TEST_SYMBOL = "999999"


def _ctx() -> RunContext:
    return RunContext(
        date=TEST_DATE,
        date_desc="test",
        symbol=TEST_SYMBOL,
        symbol_name="测试股票",
        use_cache=False,
    )


def test_middleware_saves_report():
    ctx = _ctx()
    state = {
        "messages": [
            HumanMessage(content="task"),
            AIMessage(content="# 数据报告\n\n内容"),
        ]
    }
    SaveReportMiddleware("dataAgent", ctx).after_agent(state, None)
    path = ctx.report_path("dataAgent")
    assert os.path.exists(path)
    assert "数据报告" in open(path, encoding="utf-8").read()
    assert last_ai_text(state["messages"]).startswith("# 数据报告")


def test_cache_status_requires_prerequisites():
    ctx = _ctx()
    os.makedirs(ctx.report_dir, exist_ok=True)
    for name in ("dataAgent", "reportAgent", "publicOptionAgent", "visualAgent"):
        with open(ctx.report_path(name), "w", encoding="utf-8") as f:
            f.write("x")
    with open(ctx.report_path("investmentAgent"), "w", encoding="utf-8") as f:
        f.write("x")
    assert ctx.cache_status()["investmentAgent"] is True

    os.remove(ctx.report_path("reportAgent"))
    assert ctx.cache_status()["investmentAgent"] is False


def test_ordered_task_guard():
    ctx = _ctx()
    middleware = OrderedTaskMiddleware(ctx)

    class Request:
        tool_call = {
            "name": "task",
            "args": {"subagent_type": "investmentAgent"},
            "id": "call-1",
        }

    called = []
    result = middleware.wrap_tool_call(
        Request(), lambda request: called.append(True) or "ok"
    )
    assert isinstance(result, ToolMessage)
    assert result.status == "error"
    assert not called

    for name in ("dataAgent", "reportAgent", "publicOptionAgent", "visualAgent"):
        with open(ctx.report_path(name), "w", encoding="utf-8") as f:
            f.write("x")

    result = middleware.wrap_tool_call(
        Request(), lambda request: called.append(True) or "ok"
    )
    assert result == "ok"
    assert called


def test_compose_report():
    ctx = _ctx()
    result = AnalysisResult(
        context=ctx,
        final_text="summary",
        reports={
            "investmentAgent": "投资建议内容",
            "dataAgent": "数据内容",
            "visualAgent": "K线内容",
            "reportAgent": "研报内容",
            "publicOptionAgent": "舆情内容",
        },
    )
    md = compose_report(result)
    for text in ("投资建议内容", "数据内容", "K线内容", "研报内容", "舆情内容"):
        assert text in md


def _cleanup():
    shutil.rmtree(os.path.join("..", ".pyturtlecache", TEST_DATE), ignore_errors=True)
    shutil.rmtree(os.path.join(".pyturtlecache", TEST_DATE), ignore_errors=True)


if __name__ == "__main__":
    try:
        test_middleware_saves_report()
        test_cache_status_requires_prerequisites()
        test_ordered_task_guard()
        test_compose_report()
        print("test_deep_agent: all tests passed")
    finally:
        _cleanup()
