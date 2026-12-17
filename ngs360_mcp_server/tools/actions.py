"""MCP tools for the Actions API (pipeline action catalog and configs)."""

from mcp.server.fastmcp import FastMCP

from ngs360_mcp_server.client import NGS360Client


def register_actions_tools(mcp: FastMCP, client: NGS360Client) -> None:
    """Register all action-catalog tools with the MCP server."""

    @mcp.tool()
    async def list_action_configs() -> dict:
        """List all action configurations known to NGS360."""
        return await client.get("/actions/configs")

    @mcp.tool()
    async def get_action_options() -> dict:
        """List the actions that can be submitted to a project pipeline."""
        return await client.get("/actions/options")

    @mcp.tool()
    async def get_action_platforms() -> dict:
        """List the platforms that actions can run on."""
        return await client.get("/actions/platforms")

    @mcp.tool()
    async def get_action_types(action: str, platform: str) -> dict:
        """Get the project types supported by an action on a platform.

        Args:
            action: Action option (from get_action_options)
            platform: Platform (from get_action_platforms)
        """
        return await client.get(
            "/actions/types", params={"action": action, "platform": platform}
        )

    @mcp.tool()
    async def validate_action_config(s3_path: str) -> dict:
        """Validate an action configuration stored at an S3 path.

        Args:
            s3_path: S3 path of the action configuration file
        """
        return await client.post(
            "/actions/config/validate", params={"s3_path": s3_path}
        )
