"""
Parses explicit GitHub-analysis consent. Missing or ambiguous values are false.
"""


def parse_github_analysis_consent(value):
    """Return True only for an explicit affirmative consent value."""
    if value is True:
        return True
    if isinstance(value, str) and value.strip().lower() in {"true", "1", "on", "yes"}:
        return True
    return False
