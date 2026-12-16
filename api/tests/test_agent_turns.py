import pytest
from langchain.messages import AIMessage, HumanMessage, ToolMessage

from app.schemas import Source
from app.services.agent import ClauseAgent


class FakeRunnable:
    def __init__(self, messages):
        self._messages = messages

    async def ainvoke(self, inputs, config=None):
        return {"messages": self._messages}


def make_agent(messages) -> ClauseAgent:
    agent = ClauseAgent.__new__(ClauseAgent)
    agent.agent = FakeRunnable(messages)
    return agent


@pytest.mark.asyncio
async def test_turn2_does_not_leak_turn1_sources():
    """Turn 2 without tool calls should return empty sources and tool_calls."""
    history = [
        # Turn 1
        HumanMessage("What is the return policy?"),
        AIMessage(
            content="",
            tool_calls=[{"name": "search_handbook", "args": {"query": "returns"}, "id": "c1"}],
        ),
        ToolMessage(
            content="14-day return window.",
            name="search_handbook",
            tool_call_id="c1",
            artifact=[Source(source="shop_handbook.pdf", page=2, score=0.91)],
        ),
        AIMessage("You have 14 days to return items."),
        # Turn 2 (no tool calls)
        HumanMessage("Thanks!"),
        AIMessage("You're welcome!"),
    ]

    reply = await make_agent(history).ask("Thanks!", thread_id="t1")

    assert reply.answer == "You're welcome!"
    assert reply.sources == []
    assert reply.tool_calls == []


@pytest.mark.asyncio
async def test_turn2_only_collects_turn2_sources():
    """Turn 2 with its own search should only return Turn 2's sources and tool_calls."""
    history = [
        # Turn 1
        HumanMessage("Return policy?"),
        AIMessage(
            content="",
            tool_calls=[{"name": "search_handbook", "args": {"query": "returns"}, "id": "c1"}],
        ),
        ToolMessage(
            content="14-day return window.",
            name="search_handbook",
            tool_call_id="c1",
            artifact=[Source(source="shop_handbook.pdf", page=2, score=0.91)],
        ),
        AIMessage("14 days."),
        # Turn 2
        HumanMessage("Shipping cost?"),
        AIMessage(
            content="",
            tool_calls=[{"name": "search_handbook", "args": {"query": "shipping"}, "id": "c2"}],
        ),
        ToolMessage(
            content="Free over Rs 3,000.",
            name="search_handbook",
            tool_call_id="c2",
            artifact=[Source(source="shop_handbook.pdf", page=5, score=0.88)],
        ),
        AIMessage("Shipping is free over Rs 3,000."),
    ]

    reply = await make_agent(history).ask("Shipping cost?", thread_id="t1")

    assert reply.searches == ["shipping"]
    assert [s.page for s in reply.sources] == [5]