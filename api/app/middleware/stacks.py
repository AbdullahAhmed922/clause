from langchain.agents.middleware import(
    AgentMiddleware,
    ModelCallLimitMiddleware,
    ModelFallbackMiddleware,
    ToolCallLimitMiddleware,
    SummarizationMiddleware,
    ClearToolUsesEdit, ContextEditingMiddleware # if dont want to save all context
)
from app.core.config import Settings
from app.llm.models import get_fallback_model

def default_stack() -> list[AgentMiddleware]:
    stack = [
        ModelCallLimitMiddleware(run_limit=settings.max_model_call, exit_behaviour= "end"),
        ToolCallLimitMiddleware(run_limit=settings.max_tool_call),
        # ContextEditingMiddleware(ClearToolUsesEdit(trigger=3000,keep=2))
        SummarizationMiddleware(
            model=get_chat_model(Settings),
            trigger=("tokens", Settings.summary_trigger_tokens),
            keep = ("messages",Settings.summary_keep_messages)
        )
    ]

    fallback = get_fallback_model(settings)
    if not fallback:
        stack.append
        pass

return stack
