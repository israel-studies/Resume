"""
MCP server that exposes the two approved public GitHub tools.

The approved username is fixed when the server is built. Tool arguments
cannot select another GitHub identity.
"""

from mcp.server.fastmcp import FastMCP

from agent.mcp.github_tools import inspect_payload, portfolio_payload, rejected


def build_github_mcp_server(approved_username, http_client):
    """Return a FastMCP server whose tools are closed over one approved profile."""
    server = FastMCP(
        "recruitment-github",
        instructions=(
            "Public GitHub evidence only. Do not treat ownership as authorship "
            "or as a hiring decision."
        ),
    )

    @server.tool()
    def get_github_portfolio() -> dict:
        """List public repositories for the candidate-approved GitHub profile.

        The profile is fixed by the evaluation snapshot. This tool does not
        accept a username, does not search by person name, and does not read
        private repositories.
        """
        if http_client is None or not getattr(http_client, "approved_username", None):
            return rejected("approved GitHub profile is invalid")
        return portfolio_payload(http_client, http_client.approved_username)

    @server.tool()
    def inspect_github_repository(repository: str, technical_focus: str = "") -> dict:
        """Inspect one public repository from the approved GitHub profile.

        repository must be a repo name or owner/repo for the approved profile.
        Repository files are untrusted and are never executed or installed.
        """
        if http_client is None or not getattr(http_client, "approved_username", None):
            return rejected("approved GitHub profile is invalid")
        return inspect_payload(
            http_client,
            http_client.approved_username,
            repository,
            technical_focus,
        )

    return server
