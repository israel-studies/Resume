"""
Deep Agent tool for professional/technical context. Never searches personal data.
"""

from backend.app.model.search.internet_search_model import get_internet_search


def search_professional_context(query: str) -> list:
    """Search professional or technical documentation about Job tools and skills."""
    return get_internet_search().search(query)
