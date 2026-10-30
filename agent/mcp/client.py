"""
In-process MCP client. Deep Agent tools call this module, which uses tools/call.

The approved profile URL is supplied by the evaluation snapshot, not by the model.
"""

import asyncio
import json
import threading

from mcp.shared.memory import create_connected_server_and_client_session

from agent.mcp.github_http import FakeGithubHttp, GithubApiClient
from agent.mcp.github_tools import rejected, unavailable
from agent.mcp.server import build_github_mcp_server
from backend.app.model.evaluations.evaluation_run_budget_model import KIND_MCP, record_request
from backend.app.model.github.github_profile_url_extraction_model import username_from_profile_url

GITHUB_TOOL_NAMES = ("get_github_portfolio", "inspect_github_repository")


def call_github_mcp_tool(tool_name, arguments, approved_profile_url, http_client=None):
    """Invoke one GitHub tool through MCP tools/call. Failures stay bounded."""
    if tool_name not in GITHUB_TOOL_NAMES:
        return rejected("MCP tool is not approved")
    username = username_from_profile_url(approved_profile_url)
    if username is None:
        return rejected("approved GitHub profile is invalid")
    safe_arguments = _trusted_arguments(tool_name, arguments)
    try:
        record_request(KIND_MCP)
    except RuntimeError:
        return unavailable("GitHub MCP request limit was reached")
    http = http_client or _default_http(username)
    try:
        return _run_sync(_call(tool_name, safe_arguments, username, http))
    except Exception:
        return unavailable("GitHub MCP call failed")


async def list_github_mcp_tools(approved_username, http_client):
    """Return tool names from MCP tools/list for the approved server."""
    server = build_github_mcp_server(approved_username, http_client)
    async with create_connected_server_and_client_session(server) as session:
        listed = await session.list_tools()
    return [tool.name for tool in listed.tools]


def _default_http(username):
    from flask import current_app

    configured = None
    timeout = 10
    try:
        configured = current_app.config.get("GITHUB_HTTP")
        timeout = int(current_app.config.get("GITHUB_API_TIMEOUT_SECONDS") or 10)
    except RuntimeError:
        configured = None
    if configured is not None:
        if isinstance(configured, FakeGithubHttp):
            configured.approved_username = username
        return configured
    return GithubApiClient(username, timeout_seconds=timeout)


def _trusted_arguments(tool_name, arguments):
    if tool_name == "get_github_portfolio":
        return {}
    payload = arguments or {}
    safe = {"repository": str(payload.get("repository") or "")}
    focus = payload.get("technical_focus")
    if focus:
        safe["technical_focus"] = str(focus)[:40]
    return safe


async def _call(tool_name, arguments, username, http):
    server = build_github_mcp_server(username, http)
    async with create_connected_server_and_client_session(server) as session:
        result = await session.call_tool(tool_name, arguments)
    return _payload_from_result(result)


def _payload_from_result(result):
    if getattr(result, "isError", False):
        return unavailable("GitHub MCP tool returned an error")
    structured = getattr(result, "structuredContent", None)
    if isinstance(structured, dict) and structured.get("status"):
        return structured
    texts = []
    for block in getattr(result, "content", None) or []:
        text = getattr(block, "text", None)
        if text:
            texts.append(text)
    raw = "\n".join(texts).strip()
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return unavailable("GitHub MCP result was malformed")
    if isinstance(parsed, dict) and parsed.get("status"):
        return parsed
    return unavailable("GitHub MCP result was malformed")


def _run_sync(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    box = {}

    def runner():
        box["value"] = asyncio.run(coro)

    thread = threading.Thread(target=runner)
    thread.start()
    thread.join(timeout=20)
    if thread.is_alive() or "value" not in box:
        return unavailable("GitHub MCP call timed out")
    return box["value"]
