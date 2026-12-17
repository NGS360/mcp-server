"""MCP tools for the Workflows API, including project-scoped workflows."""

from typing import Any

from mcp.server.fastmcp import FastMCP

from ngs360_mcp_server.client import NGS360Client


def register_workflows_tools(mcp: FastMCP, client: NGS360Client) -> None:
    """Register all workflow-related tools with the MCP server."""

    @mcp.tool()
    async def get_workflow(workflow_id: str) -> dict:
        """Get a workflow by its identifier.

        Args:
            workflow_id: The workflow identifier
        """
        return await client.get(f"/workflows/{workflow_id}")

    @mcp.tool()
    async def get_workflow_version(workflow_id: str, version: int) -> dict:
        """Get one numbered version of a workflow.

        Args:
            workflow_id: The workflow identifier
            version: Version number
        """
        return await client.get(f"/workflows/{workflow_id}/{version}")

    @mcp.tool()
    async def get_workflow_version_by_id(version_id: str) -> dict:
        """Get a workflow version by its own identifier.

        Args:
            version_id: The workflow version identifier
        """
        return await client.get(f"/workflows/versions/{version_id}")

    @mcp.tool()
    async def get_project_workflows(project_id: str, name: str | None = None) -> dict:
        """List the workflows attached to a project.

        Args:
            project_id: The project identifier
            name: Optional workflow name to filter by
        """
        params = {"name": name} if name is not None else None
        return await client.get(f"/projects/{project_id}/workflows", params=params)

    @mcp.tool()
    async def create_workflow_in_project(
        project_id: str,
        name: str,
        description: str | None = None,
        definition_uri: str | None = None,
        body: str | None = None,
        inputs: list[dict[str, Any]] | None = None,
        outputs: list[dict[str, Any]] | None = None,
        version_attributes: list[dict[str, Any]] | None = None,
        attributes: list[dict[str, Any]] | None = None,
    ) -> dict:
        """Create a new workflow scoped to a project.

        Provide either definition_uri (S3 URI of the workflow definition) or
        body (the definition text).

        Args:
            project_id: The project identifier
            name: Workflow name
            description: Optional description
            definition_uri: Optional S3 URI of the workflow definition
            body: Optional inline workflow definition
            inputs: Optional list of input declarations
            outputs: Optional list of output declarations
            version_attributes: Optional attributes for the first version
            attributes: Optional workflow attributes
        """
        payload: dict[str, Any] = {"name": name}
        optional = {
            "description": description,
            "definition_uri": definition_uri,
            "body": body,
            "inputs": inputs,
            "outputs": outputs,
            "version_attributes": version_attributes,
            "attributes": attributes,
        }
        payload.update({k: v for k, v in optional.items() if v is not None})
        return await client.post(f"/projects/{project_id}/workflows", json=payload)

    @mcp.tool()
    async def copy_workflow_into_project(
        project_id: str, source_workflow_id: str, name: str | None = None
    ) -> dict:
        """Copy an existing workflow into a project.

        Args:
            project_id: The target project identifier
            source_workflow_id: Workflow to copy
            name: Optional name for the copy
        """
        body: dict[str, Any] = {"source_workflow_id": source_workflow_id}
        if name is not None:
            body["name"] = name
        return await client.post(f"/projects/{project_id}/workflows/copy", json=body)

    @mcp.tool()
    async def create_workflow_version_in_project(
        project_id: str,
        workflow_id: str,
        definition_uri: str | None = None,
        body: str | None = None,
        inputs: list[dict[str, Any]] | None = None,
        outputs: list[dict[str, Any]] | None = None,
        version_attributes: list[dict[str, Any]] | None = None,
    ) -> dict:
        """Create a new version of a project workflow.

        Provide either definition_uri or body.

        Args:
            project_id: The project identifier
            workflow_id: The project workflow identifier
            definition_uri: Optional S3 URI of the workflow definition
            body: Optional inline workflow definition
            inputs: Optional list of input declarations
            outputs: Optional list of output declarations
            version_attributes: Optional version attributes
        """
        payload: dict[str, Any] = {}
        optional = {
            "definition_uri": definition_uri,
            "body": body,
            "inputs": inputs,
            "outputs": outputs,
            "version_attributes": version_attributes,
        }
        payload.update({k: v for k, v in optional.items() if v is not None})
        return await client.post(
            f"/projects/{project_id}/workflows/{workflow_id}/versions", json=payload
        )

    @mcp.tool()
    async def update_project_workflow(project_id: str, workflow_id: str) -> dict:
        """Update a project workflow to the latest version of its source.

        Args:
            project_id: The project identifier
            workflow_id: The project workflow identifier
        """
        return await client.post(
            f"/projects/{project_id}/workflows/{workflow_id}/update"
        )

    @mcp.tool()
    async def disconnect_project_workflow(project_id: str, workflow_id: str) -> dict:
        """Disconnect a project workflow from its source workflow.

        Args:
            project_id: The project identifier
            workflow_id: The project workflow identifier
        """
        return await client.post(
            f"/projects/{project_id}/workflows/{workflow_id}/disconnect"
        )
