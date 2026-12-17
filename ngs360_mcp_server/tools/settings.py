"""MCP tools for the Settings API."""

from typing import Any

from mcp.server.fastmcp import FastMCP

from ngs360_mcp_server.client import NGS360Client


def register_settings_tools(mcp: FastMCP, client: NGS360Client) -> None:
    """Register all settings-related tools with the MCP server."""

    @mcp.tool()
    async def get_settings_by_tag(tag_key: str, tag_value: str) -> dict:
        """Get all settings that carry a given tag.

        Args:
            tag_key: Tag key to match
            tag_value: Tag value to match
        """
        return await client.get(
            "/settings", params={"tag_key": tag_key, "tag_value": tag_value}
        )

    @mcp.tool()
    async def get_setting(key: str) -> dict:
        """Get a setting by its key.

        Args:
            key: The setting key
        """
        return await client.get(f"/settings/{key}")

    @mcp.tool()
    async def update_setting(
        key: str,
        value: str | None = None,
        name: str | None = None,
        description: str | None = None,
        tags: list[dict[str, Any]] | None = None,
    ) -> dict:
        """Update a setting. Only the fields provided are changed.

        Args:
            key: The setting key
            value: Optional new value
            name: Optional new display name
            description: Optional new description
            tags: Optional list of tag objects
        """
        body: dict[str, Any] = {}
        if value is not None:
            body["value"] = value
        if name is not None:
            body["name"] = name
        if description is not None:
            body["description"] = description
        if tags is not None:
            body["tags"] = tags
        return await client.put(f"/settings/{key}", json=body)
