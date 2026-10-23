"""
Restricts Deep Agent built-in tools for advisory recruitment evaluation.

create_deep_agent always injects filesystem tools and can add a task/subagent
tool. Those extras are not needed here. This module applies the library's
supported technical restrictions rather than relying on prompt text.
"""

from deepagents import (
    GeneralPurposeSubagentProfile,
    HarnessProfile,
    register_harness_profile,
)
from deepagents.backends import StateBackend
from deepagents.middleware.filesystem import FilesystemMiddleware, FilesystemPermission

RECRUITMENT_EXCLUDED_DEEP_AGENT_TOOLS = frozenset(
    {
        "ls",
        "read_file",
        "write_file",
        "edit_file",
        "delete",
        "glob",
        "grep",
        "execute",
        "task",
    }
)

_REGISTERED = False


def ensure_recruitment_harness_profile():
    """Register google_genai exclusions and disable the default subagent."""
    global _REGISTERED
    if _REGISTERED:
        return
    register_harness_profile(
        "google_genai",
        HarnessProfile(
            excluded_tools=set(RECRUITMENT_EXCLUDED_DEEP_AGENT_TOOLS),
            general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=False),
        ),
    )
    _REGISTERED = True


def recruitment_filesystem_middleware():
    """Keep only the library-required read_file tool; exclude the rest at source.

    Deny permissions are attached here because create_deep_agent applies
    `permissions=` to the default FilesystemMiddleware, which this replacement
    then overwrites.
    """
    return FilesystemMiddleware(
        tools=["read_file"],
        backend=recruitment_backend(),
        _permissions=recruitment_filesystem_permissions(),
    )


def recruitment_filesystem_permissions():
    """Deny leftover filesystem operations if a hidden tool call still runs."""
    return [
        FilesystemPermission(operations=["read", "write"], paths=["/**"], mode="deny"),
    ]


def recruitment_backend():
    """In-memory backend only: no host filesystem and no sandbox execute."""
    return StateBackend()
