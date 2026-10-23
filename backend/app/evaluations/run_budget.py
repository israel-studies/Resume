"""
Enforces per-evaluation API request caps in the worker process.

Caps cover Gemini, Tavily, public GitHub reads, and MCP tool calls.
Failed attempts count toward each cap. Recording is a no-op outside a run.
"""

from contextvars import ContextVar

from flask import current_app

KIND_GEMINI_CHAT = "gemini_chat"
KIND_GEMINI_EMBEDDINGS = "gemini_embeddings"
KIND_TAVILY = "tavily"
KIND_GITHUB = "github"
KIND_MCP = "mcp"

DEFAULT_MAX_GEMINI_CHAT = 8
DEFAULT_MAX_GEMINI_EMBEDDINGS = 4
DEFAULT_MAX_TAVILY = 2
DEFAULT_MAX_GITHUB = 8
DEFAULT_MAX_MCP = 4

_KINDS = (KIND_GEMINI_CHAT, KIND_GEMINI_EMBEDDINGS, KIND_TAVILY, KIND_GITHUB, KIND_MCP)

_current_budget = ContextVar("evaluation_run_budget", default=None)


class EvaluationRunBudget:
    """Mutable per-run counters for Gemini, Tavily, GitHub, and MCP calls."""

    def __init__(self, gemini_chat, gemini_embeddings, tavily, github=None, mcp=None):
        self.limits = {
            KIND_GEMINI_CHAT: int(gemini_chat),
            KIND_GEMINI_EMBEDDINGS: int(gemini_embeddings),
            KIND_TAVILY: int(tavily),
            KIND_GITHUB: int(DEFAULT_MAX_GITHUB if github is None else github),
            KIND_MCP: int(DEFAULT_MAX_MCP if mcp is None else mcp),
        }
        for kind, limit in self.limits.items():
            if limit <= 0:
                raise RuntimeError(f"{kind} request limit must be positive")
        self.counts = {kind: 0 for kind in _KINDS}

    @classmethod
    def from_app_config(cls):
        return cls(
            gemini_chat=_positive_int(
                current_app.config.get("AI_EVALUATION_MAX_GEMINI_CHAT"),
                DEFAULT_MAX_GEMINI_CHAT,
                "AI_EVALUATION_MAX_GEMINI_CHAT",
            ),
            gemini_embeddings=_positive_int(
                current_app.config.get("AI_EVALUATION_MAX_GEMINI_EMBEDDINGS"),
                DEFAULT_MAX_GEMINI_EMBEDDINGS,
                "AI_EVALUATION_MAX_GEMINI_EMBEDDINGS",
            ),
            tavily=_positive_int(
                current_app.config.get("AI_EVALUATION_MAX_TAVILY"),
                DEFAULT_MAX_TAVILY,
                "AI_EVALUATION_MAX_TAVILY",
            ),
            github=_positive_int(
                current_app.config.get("AI_EVALUATION_MAX_GITHUB"),
                DEFAULT_MAX_GITHUB,
                "AI_EVALUATION_MAX_GITHUB",
            ),
            mcp=_positive_int(
                current_app.config.get("AI_EVALUATION_MAX_MCP"),
                DEFAULT_MAX_MCP,
                "AI_EVALUATION_MAX_MCP",
            ),
        )

    def record(self, kind):
        if kind not in self.limits:
            raise ValueError(f"Unknown evaluation request kind: {kind}")
        self.counts[kind] += 1
        limit = self.limits[kind]
        if self.counts[kind] > limit:
            raise RuntimeError(
                f"{kind} request limit exceeded ({limit} per evaluation)"
            )


def begin_evaluation_run(budget=None):
    """Activate a per-run budget. Returns a reset token."""
    if budget is None:
        budget = EvaluationRunBudget.from_app_config()
    return _current_budget.set(budget)


def reset_evaluation_run(token):
    _current_budget.reset(token)


def current_evaluation_run_budget():
    return _current_budget.get()


def record_request(kind):
    budget = _current_budget.get()
    if budget is None:
        return
    budget.record(kind)


def _positive_int(raw, default, name):
    if raw is None or raw == "":
        value = default
    else:
        value = int(raw)
    if value <= 0:
        raise RuntimeError(f"{name} must be positive")
    return value
