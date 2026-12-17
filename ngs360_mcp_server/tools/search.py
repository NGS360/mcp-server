"""MCP tools for the Search API."""

from typing import Any

from mcp.server.fastmcp import FastMCP

from ngs360_mcp_server.client import NGS360Client


def register_search_tools(mcp: FastMCP, client: NGS360Client) -> None:
    """Register all search-related tools with the MCP server."""

    @mcp.tool()
    async def search(query: str, n_results: int = 5) -> dict:
        """Search across all indices (projects, runs, samples) using OpenSearch.

        Args:
            query: Search query string
            n_results: Number of results to return per index
        """
        params = {"query": query, "n_results": n_results}
        return await client.get("/search", params=params)

    @mcp.tool()
    async def search_samples(
        filter_on: dict[str, Any],
        page: int = 1,
        per_page: int = 20,
    ) -> dict:
        """Search samples by field filters.

        Args:
            filter_on: Field-to-value filter mapping (e.g., {"project_id": "P-1234"})
            page: Page number (1-indexed)
            per_page: Number of items per page
        """
        body = {"filter_on": filter_on, "page": page, "per_page": per_page}
        return await client.post("/samples/search", json=body)
