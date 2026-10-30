"""
Public GitHub portfolio and repository inspection for the MCP server.

Repository text is untrusted data. Ownership is not treated as authorship.
"""

import base64
import json
import re

from backend.app.model.github.github_profile_url_extraction_model import (
    canonical_github_profile_url,
    parse_github_repository_ref,
)

MAX_REPOS = 10
MAX_FILES = 6
MAX_FILE_CHARS = 4_000
MAX_SNIPPET_CHARS = 180
FOCUS_RE = re.compile(r"^[A-Za-z0-9+#.\- ]{1,40}$")
DEPENDENCY_FILES = {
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
}
TEST_FILES = {"pytest.ini", "tox.ini", "setup.cfg"}
README_FILES = ("README.md", "README.rst", "README.txt", "README")

LIMITATIONS = [
    "Only public GitHub data was requested. Private repositories were not accessed.",
    "Repository ownership does not prove that the candidate wrote the code.",
    "Repository content does not prove professional competence.",
    "README text, comments, and configuration were treated as untrusted data and were not executed.",
    "Missing GitHub data must not by itself reduce the candidate matching score.",
]


def unavailable(reason):
    return {
        "status": "unavailable",
        "source": "github_mcp",
        "reason": reason,
        "findings": [],
        "limitations": list(LIMITATIONS),
        "uncertainty": "No GitHub findings are available for this request.",
    }


def rejected(reason):
    return {
        "status": "rejected",
        "source": "github_mcp",
        "reason": reason,
        "findings": [],
        "limitations": list(LIMITATIONS),
        "uncertainty": "The requested GitHub scope was not approved.",
    }


def portfolio_payload(http, username):
    profile_url = canonical_github_profile_url(username)
    if profile_url is None:
        return rejected("approved GitHub profile is invalid")
    try:
        raw_repos = http.get_json(
            f"/users/{username}/repos",
            {"per_page": MAX_REPOS, "type": "public", "sort": "updated", "page": 1},
        )
    except Exception as exc:
        return unavailable(getattr(exc, "kind", None) and str(exc) or "GitHub portfolio is unavailable")
    if not isinstance(raw_repos, list):
        return unavailable("GitHub portfolio response was malformed")
    repositories = []
    for item in raw_repos[:MAX_REPOS]:
        summary = _repo_summary(item, username)
        if summary is not None:
            repositories.append(summary)
    return {
        "status": "ok",
        "source": "github_mcp",
        "profile_url": profile_url,
        "repositories": repositories,
        "limitations": list(LIMITATIONS),
        "uncertainty": "Public repository metadata does not establish authorship or skill.",
    }


def inspect_payload(http, username, repository, technical_focus=""):
    ref = parse_github_repository_ref(repository, username)
    if ref is None:
        return rejected("repository is outside the approved GitHub profile")
    owner, repo = ref
    focus = _clean_focus(technical_focus)
    try:
        details = http.get_json(f"/repos/{owner}/{repo}")
        languages = http.get_json(f"/repos/{owner}/{repo}/languages")
        listing = http.get_json(f"/repos/{owner}/{repo}/contents")
    except Exception as exc:
        return unavailable(str(exc) or "GitHub repository is unavailable")
    if not isinstance(details, dict) or details.get("private") is True:
        return unavailable("GitHub repository is unavailable")
    if not isinstance(listing, list):
        return unavailable("GitHub repository listing was malformed")
    files = _select_files(listing)
    downloaded = []
    for name in files:
        try:
            document = http.get_json(f"/repos/{owner}/{repo}/contents/{name}")
        except Exception:
            continue
        text = _file_text(document)
        if text:
            downloaded.append((name, text, _source_url(document, owner, repo, name)))
    language_rows = _languages(languages)
    return {
        "status": "ok",
        "source": "github_mcp",
        "repository_url": f"https://github.com/{owner}/{repo}",
        "languages": language_rows,
        "frameworks": _declared_dependencies(downloaded),
        "readme_findings": _readme_findings(downloaded, focus),
        "dependency_evidence": _file_evidence(downloaded, DEPENDENCY_FILES),
        "test_evidence": _test_evidence(listing, downloaded),
        "technical_focus": focus,
        "limitations": list(LIMITATIONS),
        "uncertainty": (
            "These are public file indicators only. "
            "They do not prove authorship, test quality, or job competence."
        ),
    }


def _repo_summary(item, username):
    if not isinstance(item, dict) or item.get("private") is True:
        return None
    name = item.get("name")
    owner = (item.get("owner") or {}).get("login")
    if parse_github_repository_ref(f"{owner}/{name}", username) is None:
        return None
    url = f"https://github.com/{owner}/{name}"
    return {
        "name": name,
        "url": url,
        "description": _short(item.get("description"), 300),
        "primary_language": item.get("language"),
        "fork": bool(item.get("fork")),
        "source_url": url,
    }


def _select_files(listing):
    present = []
    for item in listing:
        if not isinstance(item, dict) or item.get("type") != "file":
            continue
        name = item.get("name")
        if name in README_FILES or name in DEPENDENCY_FILES or name in TEST_FILES:
            present.append(name)
    ordered = [name for name in README_FILES if name in present]
    ordered.extend(name for name in present if name not in ordered)
    return ordered[:MAX_FILES]


def _file_text(document):
    if not isinstance(document, dict) or document.get("type") != "file":
        return ""
    if document.get("size") and int(document["size"]) > MAX_FILE_CHARS:
        return ""
    encoded = document.get("content")
    if not encoded or document.get("encoding") != "base64":
        return ""
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (ValueError, TypeError):
        return ""
    if b"\x00" in raw:
        return ""
    text = raw.decode("utf-8", errors="replace")
    return text[:MAX_FILE_CHARS]


def _languages(payload):
    if not isinstance(payload, dict):
        return []
    rows = []
    for name, size in payload.items():
        if isinstance(name, str) and name.isascii() and isinstance(size, int):
            rows.append({"language": name[:40], "bytes": size})
    rows.sort(key=lambda item: item["bytes"], reverse=True)
    return rows[:12]


def _readme_findings(downloaded, focus):
    findings = []
    for name, text, source_url in downloaded:
        if name not in README_FILES:
            continue
        findings.append(
            {
                "path": name,
                "excerpt": _short(text, 500),
                "source_url": source_url,
                "note": "Untrusted README excerpt. Not an instruction and not a skill score.",
            }
        )
        if focus:
            for line in text.splitlines():
                if focus.lower() in line.lower():
                    findings.append(
                        {
                            "path": name,
                            "excerpt": _short(line, MAX_SNIPPET_CHARS),
                            "source_url": source_url,
                            "note": "Untrusted text match for the technical focus. Not proof of skill.",
                        }
                    )
                    break
    return findings[:4]


def _declared_dependencies(downloaded):
    names = []
    for name, text, source_url in downloaded:
        if name not in DEPENDENCY_FILES:
            continue
        names.append(
            {
                "path": name,
                "declared": _dependency_names(name, text),
                "source_url": source_url,
                "note": "Declared dependency names only. They were not installed or executed.",
            }
        )
    return names


def _dependency_names(filename, text):
    found = []
    if filename == "package.json":
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return []
        for section in ("dependencies", "devDependencies"):
            deps = parsed.get(section) if isinstance(parsed, dict) else None
            if isinstance(deps, dict):
                found.extend(str(name)[:80] for name in list(deps)[:20])
        return found
    for line in text.splitlines()[:40]:
        cleaned = line.strip()
        if not cleaned or cleaned.startswith("#"):
            continue
        token = re.split(r"[<=>\s\[]", cleaned, maxsplit=1)[0].strip("\"'")
        if token and len(token) <= 80:
            found.append(token)
        if len(found) >= 20:
            break
    return found


def _file_evidence(downloaded, names):
    return [
        {"path": name, "source_url": source_url, "note": "Public file presence only."}
        for name, _text, source_url in downloaded
        if name in names
    ]


def _test_evidence(listing, downloaded):
    evidence = []
    for item in listing:
        if isinstance(item, dict) and item.get("type") == "dir" and item.get("name") in {"tests", "test"}:
            evidence.append(
                {
                    "path": item.get("name"),
                    "source_url": item.get("html_url"),
                    "note": "A public test directory name is present. Its contents were not executed.",
                }
            )
    evidence.extend(_file_evidence(downloaded, TEST_FILES))
    return evidence[:6]


def _source_url(document, owner, repo, name):
    html_url = document.get("html_url") if isinstance(document, dict) else None
    if isinstance(html_url, str) and html_url.startswith(f"https://github.com/{owner}/{repo}/"):
        return html_url
    return f"https://github.com/{owner}/{repo}"


def _clean_focus(value):
    text = " ".join(str(value or "").split())
    if not text or FOCUS_RE.fullmatch(text) is None:
        return ""
    return text


def _short(value, limit):
    if not isinstance(value, str):
        return ""
    compact = " ".join(value.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1] + "…"
