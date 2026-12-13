"""LLM factory for the Deep Agents architecture.

Model selection:
- orchestrator: ``deepAgentModel`` -> ``model`` -> ``qwen-plus-latest``
- sub-agent:    ``{role}Model`` -> ``model`` -> ``qwen-plus-latest``
- visual agent: ``{role}Model`` -> ``vlAgentModel`` -> ``qwen-vl-plus``

Only a single OpenAI-compatible API key is used; multi-key rotation is not part
of the new architecture.
"""
import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

DEFAULT_BASE_URL = os.environ.get(
    "base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1"
)
# If an old .env still contains multiple keys separated by ``|``, use the
# first one. Multi-key rotation has been removed from the new architecture.
DEFAULT_API_KEY = os.environ.get("api_key", "").split("|")[0].strip()
DEFAULT_MODEL = os.environ.get("model", "qwen-plus-latest")
DEFAULT_TIMEOUT = float(os.environ.get("llmTimeout", "180"))


def model_name(role: str = "planAgent") -> str:
    """Return the configured model identifier for *role* without instantiating it."""
    if role == "planAgent":
        return os.environ.get("deepAgentModel", DEFAULT_MODEL)
    return os.environ.get(role + "Model", DEFAULT_MODEL)


def create_model(role: str = "planAgent", streaming: bool = False) -> ChatOpenAI:
    """Create a ChatOpenAI instance for the given agent role."""
    return ChatOpenAI(
        base_url=DEFAULT_BASE_URL,
        api_key=DEFAULT_API_KEY,
        model=model_name(role),
        streaming=streaming,
        timeout=DEFAULT_TIMEOUT,
    )


def create_vl_model(role: str = "visualAgent", streaming: bool = False) -> ChatOpenAI:
    """Create a vision-language ChatOpenAI instance for chart analysis."""
    model = (
        os.environ.get(role + "Model")
        or os.environ.get("vlAgentModel")
        or "qwen-vl-plus"
    )
    return ChatOpenAI(
        base_url=DEFAULT_BASE_URL,
        api_key=DEFAULT_API_KEY,
        model=model,
        streaming=streaming,
        timeout=DEFAULT_TIMEOUT,
    )
