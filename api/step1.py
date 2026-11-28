import asyncio
from langchain.mcp import MCPAdapter

SERVER = {"mcpServers": {"postgres": {
    "command": "uvx",
    "args": ["--override","fix.txt","postgres-mcp@0.3.0"],
    "env": {"DATABASE_URI": "postgresql://postgres:Abdullah%40123@localhost:5432/test"}
}}}

# async def main():
#     async with MCPAdapter(target=SERVER) as mcp:
#         for tool in await mcp.list_tools():
#             print(tool.name)

async def main():
    async with MCPAdapter(target=SERVER) as mcp:
        tools = {tool.name:tool for tool in await mcp.list_tools()} #dic comprehension
        result = await tools["execute_sql"].ainvoke({
            "sql":"SELECT version()"
        })
        print(result)

if __name__ == "__main__":
    asyncio.run(main())
