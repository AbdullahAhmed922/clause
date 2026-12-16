# import sqlite3
# import uuid

# from langchain.agents import create_agent
# from langchain.messages import HumanMessage
# from langchain.tools import tool
# from langgraph.checkpoint.sqlite import SqliteSaver
# from pydantic import BaseModel, Field

# from app.core.config import get_settings
# from app.prompts.loaders import get_prompt
# from app.llm.models import get_chat_model
# from app.rag.vector_store import get_vector_store
# from app.tools.knowledge.handbook import file_search
# from app.middleware.stacks import default_stack


# class Source(BaseModel):
#     source: str = "unknown"
#     page: int | None = None
#     score: float = 0.0


# class AgentReply(BaseModel):
#     thread_id: str
#     answer: str
#     searches: int = 0
#     sources: list[Source] = Field(default_factory=list)

# conn = sqlite3.connect("memory.db", check_same_thread=False)
# checkpointer = SqliteSaver(conn)

# class ClauseAgent:
#     def __init__(self) -> None:
#         self.settings = get_settings()
#         self.store = get_vector_store(settings=self.settings)

#         # @tool(response_format="content_and_artifact")
#         # def search_handbook(query: str):
#         #     """Search the Clause Shop handbook for policies on orders, shipping,
#         #     returns, refunds, payments and warranties.

#         #     Args:
#         #         query: Short keyword query, e.g. "return window electronics".
#         #     """
#         #     results = self.store.similarity_search_with_score(
#         #         query=query, k=self.settings.top_k
#         #     )
#         #     if not results:
#         #         return "Nothing found", []

#         #     texts = []
#         #     sources = []

#         #     for doc, score in results:
#         #         texts.append(doc.page_content)
#         #         sources.append({"source": doc.metadata.get("source"),
#         #                         "page": doc.metadata.get("page"),
#         #                         "score": round(score, 4)})

#         #     text = "\n\n".join(texts)

#         #     return text, sources

#         # Agentic loop
#         self.agent = create_agent(
#             model=get_chat_model(self.settings),
#             tools=[
#                 file_search(store=self.store, top_k= self.settings.top_k)
#             ],
#             system_prompt=get_prompt(
#                 name="support/system",
#                 version=self.settings.system_prompt_version
#             ),
#             middleware=default_stack(settings=self.settings),
#             checkpointer=checkpointer
#         )

#     def ask(self, question, thread_id: str | None = None):
#         # Create a new thread id if one wasn't provided
#         if thread_id is None:
#             thread_id = uuid.uuid4().hex

#         # Conversation thread
#         config = {"configurable": {"thread_id": thread_id}}

#         result = self.agent.invoke(
#             {"messages": [HumanMessage(question)]},
#             config=config
#         )
#         messages = result["messages"]

#         # Collect sources from tool messages (if any)
#         sources = []
#         search_count = 0
#         for msg in messages:
#             if hasattr(msg, "type") and msg.type == "tool":
#                 search_count += 1
#                 if hasattr(msg, "artifact") and msg.artifact:
#                     for s in msg.artifact:
#                         sources.append(Source(
#                             source=s.get("source", "unknown"),
#                             page=s.get("page"),
#                             score=s.get("score", 0.0),
#                         ))

#         answer = messages[-1].text
#         return AgentReply(
#             thread_id=thread_id,
#             answer=answer,
#             searches=search_count,
#             sources=sources,
#         )

#     def close(self):
#         self.store.client.close()

import aiosqlite
# import sqlite3
from uuid import uuid4

from langchain.agents import create_agent
from langchain.messages import AIMessage, HumanMessage, ToolMessage
# from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from app.core.config import get_settings
from app.llm.models import get_chat_model
from app.middleware.stacks import default_stack
from app.prompts.loaders import get_prompt
from app.rag.vector_store import get_vector_store
from app.schemas import AgentReply, Source, ToolCall
from app.tools.knowledge.handbook import file_search
from app.tools.mcp.orders import orders_mcp

class ClauseAgent:
    def __init__(self, checkpointer: AsyncSqliteSaver,orders_tools: list) -> None:
        self.checkpointer = checkpointer
        self.settings = get_settings()
        self.store = get_vector_store(settings=self.settings)

        self.agent = create_agent(
            model=get_chat_model(settings=self.settings),
            tools=[
                file_search(store=self.store, top_k=self.settings.top_k),
                *orders_tools
            ],
            system_prompt=get_prompt(
                name="support/system", version=self.settings.system_prompt_version
            ),
            middleware=default_stack(self.settings),
            checkpointer=checkpointer,
        )
    @classmethod
    async def create(cls):
        conn = await aiosqlite.connect("memory.db", check_same_thread=False)
        # MCP Client
        async with orders_mcp() as mcp:
            orders_mcp_tools = await mcp.list_tools()

        return cls(checkpointer=AsyncSqliteSaver(conn), orders_tools=orders_mcp_tools)

    # Instance Method
    async def ask(self, question: str, thread_id: str | None = None) -> AgentReply:
        thread_id = thread_id or str(uuid4())  # no id = new conversation

        result = await self.agent.ainvoke(
            {"messages": [HumanMessage(question)]},
            config={"configurable": {"thread_id": thread_id}},
        )
        messages = result["messages"]
        last_human = max(
            (i for i, m in enumerate(messages) if isinstance(m, HumanMessage)),
            default=0,
        )
        tool_calls: list[ToolCall] = []
        sources: list[Source] = []
        # Extract tool calls and sources from AI messages
        for message in messages[last_human:]:
            if isinstance(message, AIMessage):
                tool_calls.extend(
                    ToolCall(name=call["name"], args=call["args"])
                    for call in message.tool_calls
                )
            if isinstance(message, ToolMessage) and message.name == "search_handbook" and message.artifact:
                sources.extend(message.artifact)

        return AgentReply(
            answer=messages[-1].text,
            thread_id=thread_id,
            tool_calls=tool_calls,
            sources=sources,
        )

    async def close(self):
        await self.checkpointer.conn.close()
        self.store.client.close()
