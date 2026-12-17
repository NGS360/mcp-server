"""MCP tools for the Auth, RBAC and user-lookup API."""

from mcp.server.fastmcp import FastMCP

from ngs360_mcp_server.client import NGS360Client


def register_auth_tools(mcp: FastMCP, client: NGS360Client) -> None:
    """Register all auth, access-control and user tools with the MCP server."""

    @mcp.tool()
    async def get_current_user() -> dict:
        """Get the profile of the authenticated user (whoami).

        Returns the user the current credential resolves to, including
        username, email, full name, and flags such as is_active,
        is_verified, and is_superuser. Useful for verifying that a token
        is valid and to see who a call will be attributed to.
        """
        return await client.get("/auth/me")

    @mcp.tool()
    async def get_my_access() -> dict:
        """Get the calling user's own effective roles and permissions.

        Use this to see what NGS360 will allow the current user to do before
        attempting an action.
        """
        return await client.get("/rbac/me")

    @mcp.tool()
    async def list_permissions() -> dict:
        """List the catalog of RBAC permissions NGS360 knows about."""
        return await client.get("/rbac/permissions")

    @mcp.tool()
    async def list_roles() -> dict:
        """List all RBAC roles (built-in and custom)."""
        return await client.get("/rbac/roles")

    @mcp.tool()
    async def get_role(name: str) -> dict:
        """Get one RBAC role and its permissions.

        Args:
            name: Role name
        """
        return await client.get(f"/rbac/roles/{name}")

    @mcp.tool()
    async def list_users(
        skip: int = 0,
        limit: int = 100,
        q: str | None = None,
        role: str | None = None,
        is_active: bool | None = None,
        sort_by: str = "username",
        sort_order: str = "asc",
    ) -> dict:
        """List users in the NGS360 user roster.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            q: Optional text filter on username or name
            role: Optional role name to filter by
            is_active: Optional filter on active status
            sort_by: Field to sort by
            sort_order: Sort order (asc or desc)
        """
        params: dict = {
            "skip": skip,
            "limit": limit,
            "sort_by": sort_by,
            "sort_order": sort_order,
        }
        if q is not None:
            params["q"] = q
        if role is not None:
            params["role"] = role
        if is_active is not None:
            params["is_active"] = is_active
        return await client.get("/rbac/users", params=params)

    @mcp.tool()
    async def get_user_access(username: str) -> dict:
        """Get one user's effective roles and permissions.

        Args:
            username: NGS360 username
        """
        return await client.get(f"/rbac/users/{username}/access")

    @mcp.tool()
    async def list_user_roles(username: str) -> dict:
        """List a user's global roles.

        Args:
            username: NGS360 username
        """
        return await client.get(f"/rbac/users/{username}/roles")

    @mcp.tool()
    async def search_users(q: str, limit: int = 10) -> dict:
        """Search NGS360 users by username or name.

        Args:
            q: Search text
            limit: Maximum number of matches to return
        """
        return await client.get("/users/search", params={"q": q, "limit": limit})
