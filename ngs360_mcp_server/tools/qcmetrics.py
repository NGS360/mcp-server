"""MCP tools for the QC Metrics API."""

from typing import Any

from mcp.server.fastmcp import FastMCP

from ngs360_mcp_server.client import NGS360Client


def register_qcmetrics_tools(mcp: FastMCP, client: NGS360Client) -> None:
    """Register all QC-metrics tools with the MCP server."""

    @mcp.tool()
    async def create_qcrecord(
        project_id: str | None = None,
        sequencing_run_id: str | None = None,
        workflow_run_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        metrics: list[dict[str, Any]] | None = None,
        output_files: list[dict[str, Any]] | None = None,
    ) -> dict:
        """Create a QC record with metrics and optional output files.

        Args:
            project_id: Optional project identifier
            sequencing_run_id: Optional run identifier
            workflow_run_id: Optional workflow run identifier
            metadata: Optional free-form metadata
            metrics: Optional list of metric objects
            output_files: Optional list of file records produced by the run
        """
        body: dict[str, Any] = {}
        optional = {
            "project_id": project_id,
            "sequencing_run_id": sequencing_run_id,
            "workflow_run_id": workflow_run_id,
            "metadata": metadata,
            "metrics": metrics,
            "output_files": output_files,
        }
        body.update({k: v for k, v in optional.items() if v is not None})
        return await client.post("/qcmetrics", json=body)

    @mcp.tool()
    async def get_qcrecord(qcrecord_id: str) -> dict:
        """Get a QC record by its ID.

        Args:
            qcrecord_id: The QC record identifier
        """
        return await client.get(f"/qcmetrics/{qcrecord_id}")

    @mcp.tool()
    async def search_qcrecords(
        project_id: str | None = None,
        sequencing_run_id: str | None = None,
        workflow_run_id: str | None = None,
        latest: bool = False,
        page: int = 1,
        per_page: int = 20,
    ) -> dict:
        """Search QC records by project, run, or workflow run.

        Args:
            project_id: Optional project identifier
            sequencing_run_id: Optional run identifier
            workflow_run_id: Optional workflow run identifier
            latest: If true, return only the latest record per group
            page: Page number (1-indexed)
            per_page: Number of items per page
        """
        params: dict[str, Any] = {"latest": latest, "page": page, "per_page": per_page}
        if project_id is not None:
            params["project_id"] = project_id
        if sequencing_run_id is not None:
            params["sequencing_run_id"] = sequencing_run_id
        if workflow_run_id is not None:
            params["workflow_run_id"] = workflow_run_id
        return await client.get("/qcmetrics/search", params=params)

    @mcp.tool()
    async def search_qcrecords_advanced(
        filter_on: dict[str, Any],
        page: int = 1,
        per_page: int = 20,
        latest: bool = False,
    ) -> dict:
        """Search QC records with a field-filter object.

        Args:
            filter_on: Field-to-value filter mapping
            page: Page number (1-indexed)
            per_page: Number of items per page
            latest: If true, return only the latest record per group
        """
        body = {
            "filter_on": filter_on,
            "page": page,
            "per_page": per_page,
            "latest": latest,
        }
        return await client.post("/qcmetrics/search", json=body)

    @mcp.tool()
    async def delete_qcrecord(qcrecord_id: str) -> dict:
        """Delete a QC record.

        Args:
            qcrecord_id: The QC record identifier
        """
        return await client.delete(f"/qcmetrics/{qcrecord_id}")
