"""MCP tools for the Projects API."""

import os
from typing import Any

from mcp.server.fastmcp import FastMCP

from ngs360_mcp_server.client import NGS360Client


def register_projects_tools(mcp: FastMCP, client: NGS360Client) -> None:
    """Register all project-related tools with the MCP server."""

    @mcp.tool()
    async def list_projects(
        page: int = 1,
        per_page: int = 20,
        sort_by: str = "project_id",
        sort_order: str = "asc",
    ) -> dict:
        """List projects with pagination and sorting.

        Args:
            page: Page number (1-indexed)
            per_page: Number of items per page
            sort_by: Field to sort by
            sort_order: Sort order (asc or desc)
        """
        params = {
            "page": page,
            "per_page": per_page,
            "sort_by": sort_by,
            "sort_order": sort_order,
        }
        return await client.get("/projects", params=params)

    @mcp.tool()
    async def get_project(project_id: str) -> dict:
        """Get details of a specific project.

        Args:
            project_id: The project identifier (e.g., 'P-1234')
        """
        return await client.get(f"/projects/{project_id}")

    @mcp.tool()
    async def get_project_attributes() -> dict:
        """List the attribute keys in use across projects."""
        return await client.get("/projects/attributes")

    @mcp.tool()
    async def create_project(
        name: str,
        attributes: list[dict[str, str]] | None = None,
        restricted: bool = False,
    ) -> dict:
        """Create a new project.

        Args:
            name: Project name
            attributes: Optional list of key-value attributes
                        [{"key": "type", "value": "RNA-Seq"}]
            restricted: If true, only project members can see the project
        """
        body: dict[str, Any] = {"name": name, "restricted": restricted}
        if attributes:
            body["attributes"] = attributes
        return await client.post("/projects", json=body)

    @mcp.tool()
    async def update_project(
        project_id: str,
        name: str | None = None,
        attributes: list[dict[str, str]] | None = None,
        restricted: bool | None = None,
    ) -> dict:
        """Full replacement update of a project (PUT semantics).

        Attributes provided here replace all existing attributes.

        Args:
            project_id: The project identifier
            name: Optional new name
            attributes: Optional list of attributes (replaces all existing)
            restricted: Optional restricted flag
        """
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if attributes is not None:
            body["attributes"] = attributes
        if restricted is not None:
            body["restricted"] = restricted
        return await client.put(f"/projects/{project_id}", json=body)

    @mcp.tool()
    async def patch_project(
        project_id: str,
        name: str | None = None,
        attributes: list[dict[str, str]] | None = None,
        restricted: bool | None = None,
    ) -> dict:
        """Partially update a project (merge/upsert semantics).

        Unlike update_project, this does NOT remove attributes absent
        from the request.

        Args:
            project_id: The project identifier
            name: Optional new name
            attributes: Optional attributes to upsert
            restricted: Optional restricted flag
        """
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if attributes is not None:
            body["attributes"] = attributes
        if restricted is not None:
            body["restricted"] = restricted
        return await client.patch(f"/projects/{project_id}", json=body)

    @mcp.tool()
    async def search_projects(
        query: str,
        page: int = 1,
        per_page: int = 20,
        sort_by: str | None = None,
        sort_order: str | None = None,
    ) -> dict:
        """Search projects by project_id or name.

        Args:
            query: Search query string
            page: Page number (1-indexed)
            per_page: Number of items per page
            sort_by: Optional field to sort by (project_id or name)
            sort_order: Optional sort order (asc or desc)
        """
        params: dict[str, Any] = {"query": query, "page": page, "per_page": per_page}
        if sort_by is not None:
            params["sort_by"] = sort_by
        if sort_order is not None:
            params["sort_order"] = sort_order
        return await client.get("/projects/search", params=params)

    @mcp.tool()
    async def list_project_members(project_id: str) -> dict:
        """List the members of a project and their roles.

        Args:
            project_id: The project identifier
        """
        return await client.get(f"/projects/{project_id}/members")

    @mcp.tool()
    async def add_project_member(project_id: str, username: str, role: str) -> dict:
        """Add a user to a project with a role.

        Args:
            project_id: The project identifier
            username: NGS360 username to add
            role: Project role to grant
        """
        return await client.post(
            f"/projects/{project_id}/members",
            json={"username": username, "role": role},
        )

    @mcp.tool()
    async def remove_project_member(project_id: str, username: str) -> dict:
        """Remove a user from a project.

        Args:
            project_id: The project identifier
            username: NGS360 username to remove
        """
        return await client.delete(f"/projects/{project_id}/members/{username}")

    @mcp.tool()
    async def add_sample_to_project(
        project_id: str,
        sample_id: str,
        attributes: list[dict[str, str]] | None = None,
        run_id: str | None = None,
    ) -> dict:
        """Add a sample to a project.

        Args:
            project_id: The project identifier
            sample_id: Sample identifier string
            attributes: Optional sample attributes
            run_id: Optional run_id to associate the sample with
        """
        body: dict[str, Any] = {"sample_id": sample_id}
        if attributes:
            body["attributes"] = attributes
        if run_id:
            body["run_id"] = run_id
        return await client.post(f"/projects/{project_id}/samples", json=body)

    @mcp.tool()
    async def bulk_create_samples(project_id: str, samples: list[dict[str, Any]]) -> dict:
        """Add many samples to a project in one call.

        Args:
            project_id: The project identifier
            samples: List of sample objects. Each needs sample_id and may
                     include attributes, run_id and files, e.g.
                     [{"sample_id": "S-1", "attributes": [{"key": "tissue", "value": "liver"}]}]
        """
        return await client.post(
            f"/projects/{project_id}/samples/bulk", json={"samples": samples}
        )

    @mcp.tool()
    async def upload_samples_file(project_id: str, local_path: str) -> dict:
        """Upload a samples file from the MCP server's filesystem to a project.

        Path is on the MCP server's local filesystem. Under stdio transport
        that is the user's own machine. Under remote transport it is the
        server host, so this only works for files that exist there.

        Args:
            project_id: The project identifier
            local_path: Path to the samples file
        """
        if not os.path.isfile(local_path):
            raise ValueError(f"local file not found: {local_path}")
        name = os.path.basename(local_path)
        with open(local_path, "rb") as fh:
            content = fh.read()
        return await client.post_form(
            f"/projects/{project_id}/samples/upload",
            files={"file": (name, content)},
        )

    @mcp.tool()
    async def get_project_samples(
        project_id: str,
        skip: int = 0,
        limit: int = 100,
        sort_by: str = "sample_id",
        sort_order: str = "asc",
        include: list[str] | None = None,
        file_versions: str | None = None,
    ) -> dict:
        """List the samples in a project.

        Args:
            project_id: The project identifier
            skip: Number of records to skip
            limit: Maximum number of records to return
            sort_by: Field to sort by
            sort_order: Sort order (asc or desc)
            include: Optional extra sections to include in each sample
            file_versions: Optional file-version selector passed to the API
        """
        params: dict[str, Any] = {
            "skip": skip,
            "limit": limit,
            "sort_by": sort_by,
            "sort_order": sort_order,
        }
        if include:
            params["include"] = include
        if file_versions is not None:
            params["file_versions"] = file_versions
        return await client.get(f"/projects/{project_id}/samples", params=params)

    @mcp.tool()
    async def update_sample_in_project(
        project_id: str, sample_id: str, key: str, value: str
    ) -> dict:
        """Set one attribute on a sample in a project.

        Args:
            project_id: The project identifier
            sample_id: The sample identifier
            key: Attribute key
            value: Attribute value
        """
        return await client.put(
            f"/projects/{project_id}/samples/{sample_id}",
            json={"key": key, "value": value},
        )

    @mcp.tool()
    async def delete_sample_from_project(project_id: str, sample_id: str) -> None:
        """Remove a sample from a project.

        Args:
            project_id: The project identifier
            sample_id: The sample identifier
        """
        await client.delete(f"/projects/{project_id}/samples/{sample_id}")

    @mcp.tool()
    async def submit_pipeline_job(
        project_id: str,
        action: str,
        platform: str,
        project_type: str,
        reference: str | None = None,
        auto_release: bool | None = None,
    ) -> dict:
        """Submit a pipeline job for a project.

        Use get_action_options and get_action_platforms to find valid
        action and platform values.

        Args:
            project_id: The project identifier
            action: Action to run (e.g., a pipeline action name)
            platform: Execution platform for the action
            project_type: Project type the action applies to
            reference: Optional reference genome or build
            auto_release: Optional flag to release results automatically
        """
        body: dict[str, Any] = {
            "action": action,
            "platform": platform,
            "project_type": project_type,
        }
        if reference is not None:
            body["reference"] = reference
        if auto_release is not None:
            body["auto_release"] = auto_release
        return await client.post(f"/projects/{project_id}/actions/submit", json=body)

    @mcp.tool()
    async def ingest_vendor_data(project_id: str, files_uri: str, manifest_uri: str) -> dict:
        """Ingest vendor data for a project from a manifest.

        Args:
            project_id: The project identifier
            files_uri: S3 URI of the vendor files
            manifest_uri: S3 URI of the manifest describing the files
        """
        return await client.post(
            f"/projects/{project_id}/actions/ingest",
            params={"files_uri": files_uri, "manifest_uri": manifest_uri},
        )
