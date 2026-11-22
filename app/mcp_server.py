from mcp.server.fastmcp import FastMCP
from app.tools import lookup

server = FastMCP("supplier-read-only")


@server.tool()
def supplier_lookup(supplier_id: str) -> dict:
    """Return versioned fixture ERP evidence for an allowlisted supplier."""
    return lookup(supplier_id)


if __name__ == "__main__":
    server.run(transport="stdio")
