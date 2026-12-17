"""MCP tools for the Jobs API."""

from typing import Any

from mcp.server.fastmcp import FastMCP

from ngs360_mcp_server.client import NGS360Client


def register_jobs_tools(mcp: FastMCP, client: NGS360Client) -> None:
    """Register all batch-job-related tools with the MCP server."""

    @mcp.tool()
    async def list_jobs(
        skip: int = 0,
        limit: int = 20,
        user: list[str] | None = None,
        status_filter: str | None = None,
        project_id: str | None = None,
        sequencing_run_id: str | None = None,
        search: str | None = None,
        sort_by: str = "created_on",
        sort_order: str = "desc",
    ) -> dict:
        """List batch jobs with optional filters.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            user: Optional list of submitting usernames to filter by
            status_filter: Optional job status to filter by
            project_id: Optional project identifier to filter by
            sequencing_run_id: Optional run identifier to filter by
            search: Optional text search
            sort_by: Field to sort by
            sort_order: Sort order (asc or desc)
        """
        params: dict[str, Any] = {
            "skip": skip,
            "limit": limit,
            "sort_by": sort_by,
            "sort_order": sort_order,
        }
        if user:
            params["user"] = user
        if status_filter is not None:
            params["status_filter"] = status_filter
        if project_id is not None:
            params["project_id"] = project_id
        if sequencing_run_id is not None:
            params["sequencing_run_id"] = sequencing_run_id
        if search is not None:
            params["search"] = search
        return await client.get("/jobs", params=params)

    @mcp.tool()
    async def get_job_submitters(
        project_id: str | None = None,
        sequencing_run_id: str | None = None,
        username: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> dict:
        """Get per-submitter job statistics, optionally scoped to a project or run.

        Args:
            project_id: Optional project identifier
            sequencing_run_id: Optional run identifier
            username: Optional submitter username
            skip: Number of records to skip
            limit: Maximum number of records to return
        """
        params: dict[str, Any] = {"skip": skip, "limit": limit}
        if project_id is not None:
            params["project_id"] = project_id
        if sequencing_run_id is not None:
            params["sequencing_run_id"] = sequencing_run_id
        if username is not None:
            params["username"] = username
        return await client.get("/jobs/stats/submitters", params=params)

    @mcp.tool()
    async def get_job(job_id: str) -> dict:
        """Get details of a specific batch job.

        Args:
            job_id: The job identifier
        """
        return await client.get(f"/jobs/{job_id}")

    @mcp.tool()
    async def submit_job(
        job_name: str,
        job_definition: str,
        job_queue: str,
        command: str,
        user: str,
        environment: list[dict[str, str]] | None = None,
        project_id: str | None = None,
        sequencing_run_id: str | None = None,
    ) -> dict:
        """Submit a batch job to AWS Batch through NGS360.

        Args:
            job_name: Name for the job
            job_definition: AWS Batch job definition
            job_queue: AWS Batch job queue
            command: Command to run in the container
            user: Username the job is submitted on behalf of
            environment: Optional environment variables
                         [{"name": "FOO", "value": "bar"}]
            project_id: Optional project identifier the job belongs to
            sequencing_run_id: Optional run identifier the job belongs to
        """
        body: dict[str, Any] = {
            "job_name": job_name,
            "job_definition": job_definition,
            "job_queue": job_queue,
            "command": command,
            "user": user,
        }
        if environment is not None:
            body["environment"] = environment
        if project_id is not None:
            body["project_id"] = project_id
        if sequencing_run_id is not None:
            body["sequencing_run_id"] = sequencing_run_id
        return await client.post("/jobs", json=body)

    @mcp.tool()
    async def update_job(
        job_id: str,
        log_stream_name: str | None = None,
        status: str | None = None,
        viewed: bool | None = None,
    ) -> dict:
        """Update a batch job's log stream, status, or viewed flag.

        Args:
            job_id: The job identifier
            log_stream_name: Optional CloudWatch log stream name
            status: Optional new job status
            viewed: Optional viewed flag
        """
        body: dict[str, Any] = {}
        if log_stream_name is not None:
            body["log_stream_name"] = log_stream_name
        if status is not None:
            body["status"] = status
        if viewed is not None:
            body["viewed"] = viewed
        return await client.put(f"/jobs/{job_id}", json=body)

    @mcp.tool()
    async def get_job_log(job_id: str) -> dict:
        """Get the full log of a batch job.

        Args:
            job_id: The job identifier
        """
        return await client.get(f"/jobs/{job_id}/log")

    @mcp.tool()
    async def get_job_log_paginated(
        job_id: str,
        limit: int = 100,
        next_token: str | None = None,
        start_from_head: bool = True,
    ) -> dict:
        """Get a page of a batch job's log.

        Pass the returned next_token back to fetch the following page.

        Args:
            job_id: The job identifier
            limit: Number of log lines per page
            next_token: Token from the previous page, if any
            start_from_head: True to read from the start of the log, False for the end
        """
        params: dict[str, Any] = {"limit": limit, "start_from_head": start_from_head}
        if next_token is not None:
            params["next_token"] = next_token
        return await client.get(f"/jobs/{job_id}/log/paginated", params=params)
