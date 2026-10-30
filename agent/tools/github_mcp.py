"""
Deep Agent wrappers for the two GitHub MCP tools.

These functions do not call GitHub or the tool handlers directly.
They invoke the MCP client, which performs tools/call.
"""

import json

from agent.mcp.client import call_github_mcp_tool
from backend.app.model.github.github_profile_url_extraction_model import parse_github_profile_url


def github_tools_for_evaluation(evaluation):
    """Return MCP wrappers only when this snapshot has consent and one profile URL."""
    if not getattr(evaluation, "github_analysis_consent", False):
        return []
    profile_url = parse_github_profile_url(getattr(evaluation, "github_profile_url", None))
    if profile_url is None:
        return []
    return make_github_mcp_tools(profile_url)


def make_github_mcp_tools(profile_url):
    """Bind both MCP tools to the snapshot-approved profile URL."""

    def get_github_portfolio() -> str:
        """Read public repositories for the snapshot-approved GitHub profile.

        Missing or unavailable GitHub data must not reduce the matching score.
        Ownership is not proof of authorship or skill.
        """
        payload = call_github_mcp_tool("get_github_portfolio", {}, profile_url)
        return json.dumps(payload)

    def inspect_github_repository(repository: str, technical_focus: str = "") -> str:
        """Inspect one public repository from the snapshot-approved GitHub profile.

        repository is a name or owner/repo. Other owners are rejected.
        Files are not cloned, installed, or executed.
        """
        payload = call_github_mcp_tool(
            "inspect_github_repository",
            {"repository": repository, "technical_focus": technical_focus},
            profile_url,
        )
        return json.dumps(payload)

    return [get_github_portfolio, inspect_github_repository]
