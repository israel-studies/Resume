"""
Allowlisted public GitHub REST reads. No tokens, redirects, or arbitrary hosts.
"""

from urllib.parse import urlparse

import httpx

from backend.app.model.evaluations.evaluation_run_budget_model import KIND_GITHUB, record_request
from backend.app.model.github.github_profile_url_extraction_model import (
    REPO_NAME_RE,
    normalize_github_username,
)

API_HOST = "api.github.com"
MAX_RESPONSE_BYTES = 256_000
DEFAULT_TIMEOUT_SECONDS = 10
MAX_REPOS = 10


class GithubHttpError(Exception):
    """GitHub read failed or was rejected before a request was sent."""

    def __init__(self, kind, message):
        super().__init__(message)
        self.kind = kind


class GithubRejected(GithubHttpError):
    def __init__(self, message):
        super().__init__("rejected", message)


class GithubUnavailable(GithubHttpError):
    def __init__(self, message):
        super().__init__("unavailable", message)


class GithubApiClient:
    """GET https://api.github.com paths that belong to one approved username."""

    def __init__(self, approved_username, timeout_seconds=DEFAULT_TIMEOUT_SECONDS):
        username = normalize_github_username(approved_username)
        if username is None:
            raise GithubRejected("approved GitHub username is invalid")
        self.approved_username = username
        self.timeout_seconds = timeout_seconds
        self.calls = []

    def get_json(self, path, params=None):
        url = _api_url(path, self.approved_username)
        safe_params = _safe_params(params)
        record_request(KIND_GITHUB)
        self.calls.append(path)
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "recruitment-evaluation",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        try:
            with httpx.Client(timeout=self.timeout_seconds, follow_redirects=False) as client:
                response = client.get(url, params=safe_params, headers=headers)
        except httpx.TimeoutException as exc:
            raise GithubUnavailable("GitHub request timed out") from exc
        except httpx.HTTPError as exc:
            raise GithubUnavailable("GitHub request failed") from exc
        if response.status_code in {301, 302, 303, 307, 308}:
            raise GithubUnavailable("GitHub redirect was not followed")
        if response.status_code in {403, 429}:
            raise GithubUnavailable("GitHub rate limit or access denial")
        if response.status_code == 404:
            raise GithubUnavailable("GitHub resource is unavailable")
        if response.status_code != 200:
            raise GithubUnavailable("GitHub request failed")
        if len(response.content) > MAX_RESPONSE_BYTES:
            raise GithubUnavailable("GitHub response is too large")
        try:
            return response.json()
        except ValueError as exc:
            raise GithubUnavailable("GitHub response was malformed") from exc


class FakeGithubHttp:
    """Records GitHub paths and returns canned JSON. Makes no network calls."""

    def __init__(self, approved_username="octocat"):
        self.approved_username = approved_username
        self.calls = []
        self.routes = {}
        self.error = None

    def get_json(self, path, params=None):
        _api_url(path, self.approved_username)
        _safe_params(params)
        record_request(KIND_GITHUB)
        self.calls.append(path)
        if self.error is not None:
            raise self.error
        route = self.routes.get(path)
        if route is None:
            raise GithubUnavailable("GitHub resource is unavailable")
        status = route.get("status", 200)
        if status in {403, 429}:
            raise GithubUnavailable("GitHub rate limit or access denial")
        if status == 404:
            raise GithubUnavailable("GitHub resource is unavailable")
        if status != 200:
            raise GithubUnavailable("GitHub request failed")
        body = route.get("body")
        if body == "malformed":
            raise GithubUnavailable("GitHub response was malformed")
        return body


def _api_url(path, approved_username):
    if not isinstance(path, str) or not path.startswith("/") or path.startswith("//"):
        raise GithubRejected("GitHub path is not allowlisted")
    if any(token in path for token in ("..", "\\", "?", "#", "@", " ")):
        raise GithubRejected("GitHub path is not allowlisted")
    if not _path_allowed(path, approved_username):
        raise GithubRejected("GitHub path is outside the approved profile")
    url = f"https://{API_HOST}{path}"
    parsed = urlparse(url)
    if parsed.scheme != "https" or (parsed.hostname or "").lower() != API_HOST:
        raise GithubRejected("GitHub host is not allowlisted")
    if parsed.username or parsed.password or parsed.port:
        raise GithubRejected("GitHub host is not allowlisted")
    return url


def _path_allowed(path, approved_username):
    username = normalize_github_username(approved_username)
    if username is None:
        return False
    parts = [part for part in path.split("/") if part]
    if len(parts) == 2 and parts[0] == "users" and parts[1] == username:
        return True
    if len(parts) == 3 and parts[:2] == ["users", username] and parts[2] == "repos":
        return True
    if len(parts) >= 3 and parts[0] == "repos" and parts[1] == username:
        if not REPO_NAME_RE.fullmatch(parts[2]) or ".." in parts[2]:
            return False
        if len(parts) == 3:
            return True
        if len(parts) == 4 and parts[3] == "languages":
            return True
        if len(parts) == 4 and parts[3] == "contents":
            return True
        if len(parts) == 5 and parts[3] == "contents" and _allowlisted_filename(parts[4]):
            return True
    return False


def _allowlisted_filename(name):
    allowed = {
        "README",
        "README.md",
        "README.rst",
        "README.txt",
        "requirements.txt",
        "pyproject.toml",
        "Pipfile",
        "package.json",
        "go.mod",
        "Cargo.toml",
        "pom.xml",
        "build.gradle",
        "Gemfile",
        "composer.json",
        "pytest.ini",
        "setup.cfg",
        "tox.ini",
    }
    return name in allowed


def _safe_params(params):
    if not params:
        return {}
    allowed = {}
    for key, value in params.items():
        if key not in {"per_page", "type", "sort", "page"}:
            raise GithubRejected("GitHub query is not allowlisted")
        allowed[key] = value
    if "type" in allowed and allowed["type"] != "public":
        raise GithubRejected("GitHub query is not allowlisted")
    if "per_page" in allowed and int(allowed["per_page"]) > MAX_REPOS:
        raise GithubRejected("GitHub query is not allowlisted")
    if "page" in allowed and int(allowed["page"]) != 1:
        raise GithubRejected("GitHub query is not allowlisted")
    if "sort" in allowed and allowed["sort"] != "updated":
        raise GithubRejected("GitHub query is not allowlisted")
    return allowed
