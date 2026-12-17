"""MCP tools for the Files API."""

import os
from typing import Any

from mcp.server.fastmcp import FastMCP

from ngs360_mcp_server.client import NGS360Client


def register_files_tools(mcp: FastMCP, client: NGS360Client) -> None:
    """Register all file-related tools with the MCP server."""

    @mcp.tool()
    async def create_file_record(
        uri: str,
        original_filename: str | None = None,
        size: int | None = None,
        created_on: str | None = None,
        source: str | None = None,
        created_by: str | None = None,
        storage_backend: str | None = None,
        project_id: str | None = None,
        sequencing_run_id: str | None = None,
        qcrecord_id: str | None = None,
        samples: list[dict[str, Any]] | None = None,
        hashes: dict[str, str] | None = None,
        tags: dict[str, Any] | None = None,
    ) -> dict:
        """Create a file record for a file that already exists in storage.

        Use upload_file instead if the bytes still need to be sent to NGS360.

        Args:
            uri: Storage URI of the file (e.g., s3://bucket/path/file.bam)
            original_filename: Optional original file name
            size: Optional size in bytes
            created_on: Optional creation timestamp
            source: Optional source label
            created_by: Optional creator username
            storage_backend: Optional storage backend name
            project_id: Optional project the file belongs to
            sequencing_run_id: Optional run the file belongs to
            qcrecord_id: Optional QC record the file belongs to
            samples: Optional list of sample objects the file is associated with
            hashes: Optional mapping of hash algorithm to digest
            tags: Optional tags
        """
        optional: dict[str, Any] = {
            "original_filename": original_filename,
            "size": size,
            "created_on": created_on,
            "source": source,
            "created_by": created_by,
            "storage_backend": storage_backend,
            "project_id": project_id,
            "sequencing_run_id": sequencing_run_id,
            "qcrecord_id": qcrecord_id,
            "samples": samples,
            "hashes": hashes,
            "tags": tags,
        }
        body: dict[str, Any] = {"uri": uri}
        body.update({k: v for k, v in optional.items() if v is not None})
        return await client.post("/files", json=body)

    @mcp.tool()
    async def get_file(file_id: str) -> dict:
        """Get a file record by its UUID.

        Args:
            file_id: The file UUID
        """
        return await client.get(f"/files/{file_id}")

    @mcp.tool()
    async def list_files(
        uri: str | None = None,
        entity_type: str | None = None,
        entity_id: str | None = None,
        include_archived: bool = False,
        page: int = 1,
        per_page: int = 20,
    ) -> dict:
        """List or search file records.

        Args:
            uri: Optional exact storage URI to match
            entity_type: Optional type of the entity the file belongs to
                         (e.g., project, sequencing_run)
            entity_id: Optional identifier of that entity
            include_archived: Whether to include archived files
            page: Page number (1-indexed)
            per_page: Number of items per page
        """
        params: dict[str, Any] = {
            "include_archived": include_archived,
            "page": page,
            "per_page": per_page,
        }
        if uri is not None:
            params["uri"] = uri
        if entity_type is not None:
            params["entity_type"] = entity_type
        if entity_id is not None:
            params["entity_id"] = entity_id
        return await client.get("/files", params=params)

    @mcp.tool()
    async def get_file_versions(file_id: str) -> dict:
        """Get all versions of a file.

        Args:
            file_id: The file UUID
        """
        return await client.get(f"/files/{file_id}/versions")

    @mcp.tool()
    async def update_file(
        file_id: str,
        uri: str | None = None,
        original_filename: str | None = None,
        size: int | None = None,
        source: str | None = None,
        storage_backend: str | None = None,
    ) -> dict:
        """Update a file record. Superuser only.

        Args:
            file_id: The file UUID
            uri: Optional new storage URI
            original_filename: Optional new original file name
            size: Optional new size in bytes
            source: Optional new source label
            storage_backend: Optional new storage backend name
        """
        body: dict[str, Any] = {
            "uri": uri,
            "original_filename": original_filename,
            "size": size,
            "source": source,
            "storage_backend": storage_backend,
        }
        body = {k: v for k, v in body.items() if v is not None}
        return await client.patch(f"/files/{file_id}", json=body)

    @mcp.tool()
    async def delete_file(file_id: str) -> None:
        """Delete a file record. Superuser only.

        Args:
            file_id: The file UUID
        """
        await client.delete(f"/files/{file_id}")

    @mcp.tool()
    async def browse_s3(uri: str) -> dict:
        """Browse an S3 bucket or folder.

        Args:
            uri: S3 URI to list (e.g., s3://bucket/folder/)
        """
        return await client.get("/files/list", params={"uri": uri})

    @mcp.tool()
    async def upload_file(
        local_path: str,
        project_id: str,
        relative_path: str,
        filename: str | None = None,
        description: str | None = None,
        overwrite: bool = False,
        is_public: bool = False,
    ) -> dict:
        """Upload a local file to NGS360 and create its file record.

        POSTs multipart/form-data to /files/upload. The API server writes
        the bytes to its configured storage backend, then creates a
        File row and returns it (including the new file id).

        Path is on the MCP server's local filesystem. Under stdio transport
        that is the user's own machine. Under remote transport (streamable-http)
        it is the server host, so this tool cannot upload the caller's files.

        Args:
            local_path: Path to the file on the MCP server's filesystem.
            project_id: Project business key (e.g. "P-XXXXXXXX-XXXX")
                that scopes the upload.
            relative_path: Path prefix within the project.
            filename: Name to record on the server side. Defaults to
                ``basename(local_path)``.
            description: Optional description
            overwrite: Whether to replace an existing file at the same path
            is_public: Whether the file is publicly readable
        """
        if not os.path.isfile(local_path):
            raise ValueError(f"local file not found: {local_path}")
        upload_name = filename or os.path.basename(local_path)
        with open(local_path, "rb") as fh:
            content = fh.read()
        data: dict[str, Any] = {
            "filename": upload_name,
            "relative_path": relative_path,
            "project_id": project_id,
            "overwrite": overwrite,
            "is_public": is_public,
        }
        if description is not None:
            data["description"] = description
        return await client.post_form(
            "/files/upload",
            data=data,
            files={"content": (upload_name, content)},
        )

    @mcp.tool()
    async def get_file_download_url(path: str) -> dict:
        """Get a temporary presigned URL to download a file from S3.

        Returns a time-limited URL that the caller can use to download the file
        directly from S3 (the API does not stream file bytes). The URL is a
        bearer credential — treat it as secret and use it before it expires.

        Args:
            path: S3 URI of the file (e.g., s3://bucket/path/file.bam)
        """
        return await client.get("/files/download-url", params={"path": path})
