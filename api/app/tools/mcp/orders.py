import sys
from pathlib import Path

from langchain.mcp import MCPAdapter

from app.core.config import get_settings

ORDERS_MCP_SERVER_DIR = (
    Path(__file__).resolve().parents[3] / "mcp_servers" / "orders_servers.py"
)
settings = get_settings()
SERVER = {
    "mcpServers": {
        "orders": {
            "command": sys.executable,
            # "args": [str(object=ORDERS_MCP_SERVER_DIR)],
            "args": ["-m", "mcp_servers.orders_server"],
            "env": {"DATABASE_URI": settings.database_uri},
        }
    }
}


def orders_mcp() -> None:
    "Start orders MCP Server"
    return MCPAdapter(target=SERVER)


if __name__ == "__main__":
    import asyncio

    async def check() -> None:
        async with orders_mcp() as mcp:
            tools = {tool.name: tool for tool in await mcp.list_tools()}
            result = await tools["get_orders"].ainvoke(
                input={"order_id": "Scom20261001"}
            )
            print(result)

    asyncio.run(main=check())
