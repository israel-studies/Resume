"""
Looks up professional or technical context. Never searches personal Candidate data.

Live Tavily requests use a configurable SDK timeout and are not retried.
"""

from flask import current_app

from backend.app.model.evaluations.evaluation_run_budget_model import KIND_TAVILY, record_request

DEFAULT_TAVILY_TIMEOUT_SECONDS = 30


class FakeInternetSearch:
    """Returns canned technical context for automated tests."""

    def search(self, query):
        return [
            {
                "title": "Technical context",
                "url": "https://example.test/tech",
                "content": f"Professional documentation related to: {query}",
            }
        ]


class TavilyInternetSearch:
    """Tavily search used only by the live worker."""

    live_calls = 0

    def search(self, query):
        from tavily import TavilyClient

        record_request(KIND_TAVILY)
        type(self).live_calls += 1
        client = TavilyClient(api_key=current_app.config.get("TAVILY_API_KEY"))
        try:
            result = client.search(
                query,
                max_results=3,
                topic="general",
                timeout=_tavily_timeout_seconds(),
            )
        except Exception as exc:
            if _is_tavily_timeout(exc):
                raise RuntimeError("Tavily search request timed out") from exc
            raise
        return [
            {
                "title": item.get("title"),
                "url": item.get("url"),
                "content": item.get("content"),
            }
            for item in result.get("results", [])
        ]


def _tavily_timeout_seconds():
    raw = current_app.config.get("TAVILY_TIMEOUT_SECONDS")
    if raw is None or raw == "":
        seconds = DEFAULT_TAVILY_TIMEOUT_SECONDS
    else:
        seconds = float(raw)
    if seconds <= 0:
        raise RuntimeError("TAVILY_TIMEOUT_SECONDS must be positive")
    return seconds


def _is_tavily_timeout(exc):
    try:
        from tavily.errors import TimeoutError as TavilyTimeoutError
    except ImportError:
        TavilyTimeoutError = ()
    try:
        import requests
    except ImportError:
        requests = None
    if isinstance(exc, TavilyTimeoutError):
        return True
    return requests is not None and isinstance(exc, requests.Timeout)


def get_internet_search():
    configured = current_app.config.get("INTERNET_SEARCH")
    if configured is not None:
        return configured
    return TavilyInternetSearch()
