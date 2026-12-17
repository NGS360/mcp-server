"""HTTP client for communicating with the NGS360 API.

Auth is resolved **per request**, not at construction. The server runs stateless
behind a load balancer and one client instance serves concurrent callers, so the
credential cannot be baked into a shared httpx.AsyncClient.

Resolution order for every call:

1. The ``Authorization`` header on the inbound MCP request, when there is one.
   This is how a caller acts as a specific NGS360 user — the agent forwards the
   logged-in user's bearer token and the API's own per-user authorization decides
   what the call may do.
2. ``NGS360_API_TOKEN`` from the environment. Used by the stdio transport, which
   has no inbound HTTP request at all.
3. Nothing. No ``Authorization`` header is sent and the API answers as it does
   for any unauthenticated caller.
"""

import os
from typing import Any

import httpx

from ngs360_mcp_server.auth import get_caller_authorization


def _inbound_authorization() -> str | None:
    """Return the Authorization header of the MCP request being handled.

    None when there is no inbound HTTP request — the stdio transport, direct
    in-process use, or a call made outside a request handler. The MCP request
    context is a ContextVar set per request, so this is safe under concurrency.
    """
    try:
        from mcp.server.lowlevel.server import request_ctx

        request = request_ctx.get().request
    except (ImportError, LookupError, AttributeError):
        return None

    headers = getattr(request, "headers", None)
    if headers is None:
        return None
    return headers.get("authorization") or None


class NGS360AccessDenied(Exception):
    """NGS360 refused the call: 401 (no valid credential) or 403 (not allowed).

    Both are final for this caller. The API decides per user, so the same call
    with the same credential gets the same answer, and a model left to read a
    raw HTTPStatusError traceback will retry it or go looking for another tool
    that does the same thing. FastMCP returns the message as the tool error, so
    it is written for the model: what was refused, why, and to stop.
    """

    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        if status_code == 401:
            message = (
                f"Not authenticated: {detail}. Not retryable: the caller's "
                "NGS360 credential is missing, invalid or expired. Do not retry "
                "this or any other NGS360 tool; ask the user to sign in again "
                "or supply a valid API key."
            )
        else:
            message = (
                f"Permission denied: {detail}. Not retryable: NGS360 will "
                "refuse this call again for this user. Do not retry it or try "
                "another tool to get around it. Tell the user what was refused; "
                "they can ask the project's owner or an NGS360 administrator "
                "for access."
            )
        super().__init__(message)


def _detail(resp: httpx.Response) -> str:
    """The API's own explanation: FastAPI's `detail`, else the body text."""
    try:
        body = resp.json()
    except ValueError:
        body = None
    if isinstance(body, dict) and body.get("detail"):
        detail = body["detail"]
        return detail if isinstance(detail, str) else str(detail)
    text = resp.text.strip()
    return text[:500] if text else f"HTTP {resp.status_code}"


def _raise_for_status(resp: httpx.Response) -> None:
    """raise_for_status, with 401 and 403 turned into NGS360AccessDenied."""
    if resp.status_code in (401, 403):
        raise NGS360AccessDenied(resp.status_code, _detail(resp))
    resp.raise_for_status()


class NGS360Client:
    """HTTP client wrapper for the NGS360 REST API."""

    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
        path_prefix: str = "/api/v1",
    ):
        self.base_url = (
            base_url or os.environ.get("NGS360_API_URL", "http://localhost:8000")
        ).rstrip("/")
        # Fallback credential, used only when the request carries none of its
        # own -- i.e. under stdio, where the process serves a single user.
        self.token = token or os.environ.get("NGS360_API_TOKEN", "")
        self.path_prefix = path_prefix
        self._client: httpx.AsyncClient | None = None

    @property
    def _headers(self) -> dict[str, str]:
        # Deliberately no Authorization here: the cached AsyncClient is shared
        # by every caller, so baking a credential in would send one user's
        # token on another user's request. Auth is resolved per request in
        # _auth_headers() and passed at call time instead.
        return {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _auth_headers(self) -> dict[str, str]:
        """Resolve the Authorization header for the call being made.

        Prefers the caller's own header, so downstream NGS360 calls are
        attributed to the real user rather than to a shared service principal.
        Falls back to NGS360_API_TOKEN for the stdio transport. If neither is
        present the header is omitted and the API decides how to respond.
        """
        caller = get_caller_authorization()
        if caller:
            return {"Authorization": caller}
        if self.token:
            return {"Authorization": f"Bearer {self.token}"}
        return {}

    async def _get_client(self) -> httpx.AsyncClient:
        # Deliberately no auth here: the client is shared across callers, so
        # credentials are passed per call instead.
        # Content-Type is intentionally not defaulted — httpx sets it per
        # request based on the body type (json/data/files), and a shared
        # default would win over that via setdefault(), breaking form posts.
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={"Accept": "application/json"},
                timeout=60.0,
            )
        return self._client

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def get(
        self, path: str, params: dict[str, Any] | None = None
    ) -> dict | list | str:
        client = await self._get_client()
        resp = await client.get(
            f"{self.path_prefix}{path}", params=params, headers=self._auth_headers()
        )
        _raise_for_status(resp)
        if resp.headers.get("content-type", "").startswith("application/json"):
            return resp.json()
        return resp.text

    async def post(
        self,
        path: str,
        json: dict[str, Any] | list | None = None,
        data: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict | list | str:
        client = await self._get_client()
        resp = await client.post(
            f"{self.path_prefix}{path}",
            json=json,
            data=data,
            params=params,
            headers=self._auth_headers(),
        )
        _raise_for_status(resp)
        if resp.headers.get("content-type", "").startswith("application/json"):
            return resp.json()
        return resp.text

    async def post_form(
        self,
        path: str,
        data: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict | list | str:
        """POST as form data.

        Sends ``application/x-www-form-urlencoded`` when only ``data`` is
        given, and ``multipart/form-data`` when ``files`` are attached.
        Values in ``data`` that are ``None`` are dropped so optional fields
        do not become empty strings on the wire. Nested structures must be
        JSON-serialized by the caller — the WES /runs endpoint expects
        ``workflow_params``, ``tags``, and ``workflow_engine_parameters``
        as JSON strings, not as form-encoded nested objects.
        """
        client = await self._get_client()
        clean = {k: v for k, v in (data or {}).items() if v is not None}
        resp = await client.post(
            f"{self.path_prefix}{path}",
            data=clean or None,
            files=files,
            params=params,
            headers=self._auth_headers(),
        )
        _raise_for_status(resp)
        if resp.headers.get("content-type", "").startswith("application/json"):
            return resp.json()
        return resp.text

    async def put(
        self,
        path: str,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict | list | str:
        client = await self._get_client()
        resp = await client.put(
            f"{self.path_prefix}{path}",
            json=json,
            params=params,
            headers=self._auth_headers(),
        )
        _raise_for_status(resp)
        if resp.headers.get("content-type", "").startswith("application/json"):
            return resp.json()
        return resp.text

    async def patch(
        self,
        path: str,
        json: dict[str, Any] | None = None,
    ) -> dict | list | str:
        client = await self._get_client()
        resp = await client.patch(
            f"{self.path_prefix}{path}", json=json, headers=self._auth_headers()
        )
        _raise_for_status(resp)
        if resp.headers.get("content-type", "").startswith("application/json"):
            return resp.json()
        return resp.text

    async def delete(
        self, path: str, params: dict[str, Any] | None = None
    ) -> dict | str | None:
        client = await self._get_client()
        resp = await client.delete(
            f"{self.path_prefix}{path}", params=params, headers=self._auth_headers()
        )
        _raise_for_status(resp)
        if resp.status_code == 204:
            return None
        if resp.headers.get("content-type", "").startswith("application/json"):
            return resp.json()
        return resp.text
