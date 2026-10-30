"""
Extracts one approved public GitHub profile URL from CV text.

Never searches GitHub by name and never fetches the extracted URL.
Ambiguous, malformed, or mixed-identity links are skipped.
"""

import re
from urllib.parse import urlparse

GITHUB_HOSTS = frozenset({"github.com", "www.github.com"})
USERNAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
REPO_NAME_RE = re.compile(r"^[A-Za-z0-9._][A-Za-z0-9._-]{0,99}$")
LINK_RE = re.compile(r"(?i)(?:https?://)?(?:www\.)?github\.com/([^\s)\]>'\"<]+)")
RESERVED_PATHS = frozenset(
    {
        "about",
        "account",
        "apps",
        "codespaces",
        "collections",
        "copilot",
        "customer-stories",
        "enterprise",
        "enterprises",
        "events",
        "explore",
        "features",
        "issues",
        "join",
        "login",
        "logout",
        "marketplace",
        "new",
        "notifications",
        "organizations",
        "orgs",
        "pricing",
        "pulls",
        "search",
        "security",
        "settings",
        "signup",
        "site",
        "sponsors",
        "stars",
        "topics",
        "trending",
        "watch",
    }
)


def normalize_github_username(value):
    username = (value or "").strip().lstrip("@")
    if not USERNAME_RE.fullmatch(username):
        return None
    if username.lower() in RESERVED_PATHS:
        return None
    return username


def canonical_github_profile_url(username):
    normalized = normalize_github_username(username)
    if normalized is None:
        return None
    return f"https://github.com/{normalized}"


def username_from_profile_url(value):
    parsed = _parse_github_link(value)
    if parsed is None or parsed["kind"] != "profile":
        return None
    return parsed["username"]


def parse_github_profile_url(value):
    """Return a canonical profile URL, or None for repository and unsafe URLs."""
    username = username_from_profile_url(value)
    if username is None:
        return None
    return canonical_github_profile_url(username)


def parse_github_repository_ref(value, approved_username):
    """Return (owner, repo) only when the ref belongs to the approved profile."""
    approved = normalize_github_username(approved_username)
    if approved is None:
        return None
    raw = (value or "").strip()
    if not raw or any(char in raw for char in "\r\n\t\\"):
        return None
    if "://" in raw or raw.lower().startswith("github.com/"):
        parsed = _parse_github_link(raw)
        if parsed is None or parsed["kind"] != "repository":
            return None
        if parsed["username"].lower() != approved.lower():
            return None
        return parsed["username"], parsed["repo"]
    if "/" in raw:
        owner, repo = raw.split("/", 1)
        owner = normalize_github_username(owner)
        if owner is None or owner.lower() != approved.lower():
            return None
        if not _valid_repo_name(repo):
            return None
        return owner, repo
    if not _valid_repo_name(raw):
        return None
    return approved, raw


def extract_approved_github_profile(text):
    """Return one canonical profile URL, or None when identity is not unique."""
    profiles = []
    seen = set()
    repo_owners = set()
    for match in LINK_RE.finditer(text or ""):
        parsed = _parse_github_link(match.group(0))
        if parsed is None:
            continue
        key = parsed["username"].lower()
        if parsed["kind"] == "profile":
            if key not in seen:
                profiles.append(parsed)
                seen.add(key)
        elif parsed["kind"] == "repository":
            repo_owners.add(key)
    if len(profiles) != 1:
        return None
    profile = profiles[0]
    if repo_owners - {profile["username"].lower()}:
        return None
    return canonical_github_profile_url(profile["username"])


def _valid_repo_name(value):
    return bool(value) and ".." not in value and REPO_NAME_RE.fullmatch(value) is not None


def _parse_github_link(value):
    raw = (value or "").strip()
    if not raw:
        return None
    lowered = raw.lower()
    if lowered.startswith(("javascript:", "file:", "data:")):
        return None
    if "://" not in raw:
        raw = "https://" + raw.lstrip("/")
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if host not in GITHUB_HOSTS:
        return None
    if parsed.scheme not in {"http", "https"}:
        return None
    if parsed.username or parsed.password or parsed.port:
        return None
    parts = [part for part in parsed.path.split("/") if part]
    if not parts:
        return None
    username = normalize_github_username(parts[0])
    if username is None:
        return None
    if len(parts) == 1:
        return {"kind": "profile", "username": username, "repo": None}
    repo = parts[1]
    if repo.lower() in {"blob", "tree"} or not _valid_repo_name(repo):
        return None
    return {"kind": "repository", "username": username, "repo": repo}
