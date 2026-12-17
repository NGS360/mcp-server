"""MCP tools for the Platforms API."""

from mcp.server.fastmcp import FastMCP

from ngs360_mcp_server.client import NGS360Client


def register_platforms_tools(mcp: FastMCP, client: NGS360Client) -> None:
    """Register all platform-registry tools with the MCP server."""

    @mcp.tool()
    async def list_platforms() -> dict:
        """List the workflow execution platforms registered with NGS360."""
        return await client.get("/platforms")

    @mcp.tool()
    async def get_platform(name: str) -> dict:
        """Get a registered platform by name.

        Args:
            name: Platform name
        """
        return await client.get(f"/platforms/{name}")

    @mcp.tool()
    async def create_platform(name: str) -> dict:
        """Register a new workflow execution platform.

        Args:
            name: Platform name
        """
        return await client.post("/platforms", json={"name": name})
