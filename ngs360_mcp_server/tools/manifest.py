"""MCP tools for the Manifest API."""

import os
from typing import Any

from mcp.server.fastmcp import FastMCP

from ngs360_mcp_server.client import NGS360Client


def register_manifest_tools(mcp: FastMCP, client: NGS360Client) -> None:
    """Register all manifest-related tools with the MCP server."""

    @mcp.tool()
    async def get_latest_manifest(s3_path: str) -> dict:
        """Get the latest manifest stored at an S3 path.

        Args:
            s3_path: S3 path of the manifest location
        """
        return await client.get("/manifest", params={"s3_path": s3_path})

    @mcp.tool()
    async def upload_manifest(local_path: str, s3_path: str) -> dict:
        """Upload a manifest from the MCP server's filesystem to an S3 path.

        Path is on the MCP server's local filesystem. Under stdio transport
        that is the user's own machine. Under remote transport it is the
        server host, so this only works for files that exist there.

        Args:
            local_path: Path to the manifest file
            s3_path: S3 path to store the manifest at
        """
        if not os.path.isfile(local_path):
            raise ValueError(f"local file not found: {local_path}")
        name = os.path.basename(local_path)
        with open(local_path, "rb") as fh:
            content = fh.read()
        return await client.post_form(
            "/manifest",
            params={"s3_path": s3_path},
            files={"file": (name, content)},
        )

    @mcp.tool()
    async def validate_manifest(
        manifest_uri: str,
        manifest_version: str | None = None,
        files_uri: str | None = None,
        post_to_api: bool | None = None,
    ) -> dict:
        """Validate a manifest, optionally checking its files and posting it to NGS360.

        Args:
            manifest_uri: S3 URI of the manifest to validate
            manifest_version: Optional manifest format version
            files_uri: Optional S3 URI of the files the manifest refers to
            post_to_api: Optional flag to post the validated manifest to NGS360
        """
        params: dict[str, Any] = {"manifest_uri": manifest_uri}
        if manifest_version is not None:
            params["manifest_version"] = manifest_version
        if files_uri is not None:
            params["files_uri"] = files_uri
        if post_to_api is not None:
            params["post_to_api"] = post_to_api
        return await client.post("/manifest/validate", params=params)
