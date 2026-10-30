"""
Runs the GitHub MCP server over stdio for MCP Inspector.

GITHUB_MCP_PROFILE_URL may name the approved public profile. Without it,
tools/list still works and tool calls stay rejected. This module does not
read or write the project .env file.
"""

import os

from agent.mcp.github_http import GithubApiClient
from agent.mcp.server import build_github_mcp_server
from backend.app.model.github.github_profile_url_extraction_model import username_from_profile_url


def main():
    username = username_from_profile_url(os.environ.get("GITHUB_MCP_PROFILE_URL"))
    http_client = GithubApiClient(username) if username else None
    build_github_mcp_server(username, http_client).run(transport="stdio")


if __name__ == "__main__":
    main()
