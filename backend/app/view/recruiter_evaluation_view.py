"""
Builds the read-only, advisory AI evaluation payload shown to the owning Recruiter.

Only allow-listed fields leave the server. Failure messages, snapshot text,
model provenance, and unknown evidence keys are never returned.
"""

from backend.app.model.evaluations.gemini_chat_fallback_model import CHAT_MODEL_EVIDENCE_SOURCE
from backend.app.model.evaluations.ai_evaluation_status_model import STATUS_COMPLETED

MAX_LIST_ITEMS = 20
MAX_LIST_ITEM_CHARS = 500
MAX_SUMMARY_CHARS = 4000
MAX_TEXT_CHARS = 600
MAX_TITLE_CHARS = 200
MAX_NOTE_CHARS = 300
MAX_URL_CHARS = 300

SOURCE_ALIASES = {
    "rag": "cv",
    "cv": "cv",
    "internet_search": "internet_search",
    "tavily": "internet_search",
    "web": "internet_search",
    "github_mcp": "github_mcp",
    "github": "github_mcp",
    "model": "model",
}
TEXT_KEYS = ("text", "chunk_text", "content", "excerpt", "description", "detail", "quote", "finding")
TITLE_KEYS = ("title", "name", "path", "repository")
NOTE_KEYS = ("note", "uncertainty")
URL_KEYS = ("url", "source_url", "repository_url", "profile_url")


def recruiter_evaluation_payload(evaluation):
    if evaluation is None:
        return None
    completed = evaluation.status == STATUS_COMPLETED
    evidence = _evidence(evaluation.evidence) if completed else []
    return {
        "status": evaluation.status,
        "snapshot_version": evaluation.snapshot_version,
        "score": _score(evaluation.score) if completed else None,
        "summary": (_short(evaluation.summary, MAX_SUMMARY_CHARS) or None) if completed else None,
        "strengths": _string_list(evaluation.strengths) if completed else [],
        "gaps": _string_list(evaluation.gaps) if completed else [],
        "evidence": evidence,
        "github_analysis": _github_analysis(evaluation, evidence) if completed else None,
        "updated_at": evaluation.updated_at.isoformat() if evaluation.updated_at else None,
        "advisory": True,
    }


def _github_analysis(evaluation, evidence):
    """Explain why GitHub evidence is present or absent for this snapshot."""
    if not evaluation.github_analysis_consent:
        return "not_consented"
    if not evaluation.github_profile_url:
        return "no_profile"
    if any(item["source"] == "github_mcp" for item in evidence):
        return "used"
    return "no_findings"


def _score(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value < 0 or value > 100:
        return None
    return float(value)


def _short(value, limit):
    if not isinstance(value, str):
        return ""
    compact = " ".join(value.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1] + "…"


def _string_list(value):
    if not isinstance(value, list):
        return []
    items = []
    for item in value:
        text = _short(item, MAX_LIST_ITEM_CHARS)
        if text:
            items.append(text)
        if len(items) >= MAX_LIST_ITEMS:
            break
    return items


def _evidence(value):
    if not isinstance(value, list):
        return []
    items = []
    for item in value:
        mapped = _evidence_item(item)
        if mapped is not None:
            items.append(mapped)
        if len(items) >= MAX_LIST_ITEMS:
            break
    return items


def _evidence_item(item):
    if not isinstance(item, dict):
        return None
    raw_source = item.get("source")
    if raw_source == CHAT_MODEL_EVIDENCE_SOURCE:
        return None
    source = SOURCE_ALIASES.get(raw_source.strip().lower(), "other") if isinstance(raw_source, str) else "other"
    mapped = {
        "source": source,
        "title": _first(item, TITLE_KEYS, MAX_TITLE_CHARS),
        "text": _first(item, TEXT_KEYS, MAX_TEXT_CHARS),
        "note": _first(item, NOTE_KEYS, MAX_NOTE_CHARS),
        "url": _first_url(item),
    }
    if not any(mapped[key] for key in ("title", "text", "note", "url")):
        return None
    return mapped


def _first(item, keys, limit):
    for key in keys:
        text = _short(item.get(key), limit)
        if text:
            return text
    return None


def _first_url(item):
    for key in URL_KEYS:
        value = item.get(key)
        if (
            isinstance(value, str)
            and value.startswith("https://")
            and len(value) <= MAX_URL_CHARS
            and not any(char.isspace() for char in value)
        ):
            return value
    return None
