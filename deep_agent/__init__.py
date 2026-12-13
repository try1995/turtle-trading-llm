"""Deep Agents-based A-share analysis pipeline."""
from .context import AnalysisResult, RunContext
from .delivery import compose_report, deliver, send_email
from .runner import DeepAnalysisRunner

__all__ = [
    "AnalysisResult",
    "DeepAnalysisRunner",
    "RunContext",
    "compose_report",
    "deliver",
    "send_email",
]
