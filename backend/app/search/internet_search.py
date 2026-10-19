"""
Looks up professional or technical context. Never searches personal Candidate data.
"""

from flask import current_app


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

        type(self).live_calls += 1
        client = TavilyClient(api_key=current_app.config.get("TAVILY_API_KEY"))
        result = client.search(query, max_results=3, topic="general")
        return [
            {
                "title": item.get("title"),
                "url": item.get("url"),
                "content": item.get("content"),
            }
            for item in result.get("results", [])
        ]


def get_internet_search():
    configured = current_app.config.get("INTERNET_SEARCH")
    if configured is not None:
        return configured
    return TavilyInternetSearch()
