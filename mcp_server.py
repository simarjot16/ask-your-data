"""MCP server that lets AI apps such as Claude query the shop database safely.

Run it with: python mcp_server.py
"""

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel

from askdata import database, schema

server = MCPServer(
    "ask-your-data",
    version="1.0.0",
    instructions="Call describe_database first, and follow its business rules when writing SQL.",
)
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)


class Table(BaseModel):
    columns: list[str]
    rows: list[list[str | int | float | None]]
    truncated: bool


@server.tool(annotations=READ_ONLY)
def describe_database() -> str:
    """List the tables, columns and business rules. Call this before writing a query."""
    return schema.describe()


@server.tool(annotations=READ_ONLY)
def run_query(sql: str) -> Table:
    """Run one read-only SQLite SELECT query. Returns at most 500 rows."""
    try:
        result = database.run_query(sql)
    except database.QueryError as exc:
        raise ToolError(str(exc)) from exc
    return Table(columns=result.columns, rows=[list(row) for row in result.rows], truncated=result.truncated)


if __name__ == "__main__":
    server.run()
