import psycopg
from fastmcp import FastMCP

from app.core.config import get_settings

mcp = FastMCP(name="orders-server")
settings = get_settings()


@mcp.tool
def get_orders(order_id: str) -> dict[str, str] | dict[str, any]:
    "Get status of one order by its order number , like Scom20261001"
    with psycopg.connect(conninfo=settings.database_uri) as conn:
        row = conn.execute(
            query="SELECT * FROM orders WHERE id = %s", params=(order_id,)
        ).fetchone()
    if row is None:
        return {"error": "order not found"}
    return {"order_id": row[0], "order_status": row[1]}


@mcp.tool
def cancel_order() -> None:
    pass


if __name__ == "__main__":
    mcp.run()
