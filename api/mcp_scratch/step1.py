import asyncio

from langchain.agents import create_agent
from langchain.mcp import MCPAdapter
from langchain.messages import HumanMessage

from app.core.config import get_settings
from app.llm.models import get_chat_model

SERVER = {
    "mcpServers": {
        "postgres": {
            "command": "uvx",
            "args": [
                "--override",
                "fix.txt",
                "postgres-mcp@0.3.0",
                "--access-mode=restricted",
            ],
            "env": {
                "DATABASE_URI": "postgresql://postgres:Abdullah%40123@localhost:5432/test"
            },
        }
    }
}

# async def main():
#     async with MCPAdapter(target=SERVER) as mcp:
#         for tool in await mcp.list_tools():
#             print(tool.name)

# async def main():
#     async with MCPAdapter(target=SERVER) as mcp:
#         tools = {tool.name:tool for tool in await mcp.list_tools()} #dic comprehension
#         result = await tools["execute_sql"].ainvoke({
#             "sql":"SELECT version()"
#         })
#         print(result)


async def main():
    async with MCPAdapter(target=SERVER) as mcp:
        postgres_mcp_tools = await mcp.list_tools()
        agent = create_agent(
            model=get_chat_model(settings=get_settings()),
            tools=postgres_mcp_tools,
            system_prompt="",
        )

        query = "Where is my order?"
        result = await agent.ainvoke({"messages": [HumanMessage(content=query)]})
        print(result["messages"][-1].text)

        # for message in result["messages"]:
        #     print(message.pretty_print())


if __name__ == "__main__":
    asyncio.run(main())
