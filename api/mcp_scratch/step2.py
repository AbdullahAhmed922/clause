import asyncio
from pathlib import Path

from langchain.mcp import MCPAdapter

# SERVER = {"mcpServers": {"postgres": {
#     "command": "uvx",
#     "args": ["--override","fix.txt","postgres-mcp@0.3.0"],
#     "env": {"DATABASE_URI": "postgresql://postgres:Abdullah%40123@localhost:5432/test"}
# }}}


async def main():
    async with MCPAdapter(target=Path("math_server.py")) as mcp:
        for tool in await mcp.list_tools():
            print(tool.name)


if __name__ == "__main__":
    asyncio.run(main())
