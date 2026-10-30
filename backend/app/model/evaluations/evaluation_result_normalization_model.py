"""
Normalizes Deep Agent message content into the advisory evaluation schema.

LangChain text blocks are unwrapped. Valid evaluation JSON is mapped onto
score, summary, strengths, gaps, and evidence. Malformed output is stored as
cleaned summary text only. Scores and evidence are never invented.
"""

import json
import re

from backend.app.model.evaluations.gemini_chat_fallback_model import chat_model_evidence

EVALUATION_KEYS = ("score", "summary", "strengths", "gaps", "evidence")
_FENCE = re.compile(r"```(?:json)?\s*\n?(.*?)\n?```", re.IGNORECASE | re.DOTALL)


def extract_message_text(content):
    """Return concatenated text from a string or LangChain content blocks."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = [_block_text(item) for item in content]
        return "\n".join(part for part in parts if part).strip()
    if isinstance(content, dict):
        return _block_text(content).strip()
    text = getattr(content, "text", None)
    if isinstance(text, str):
        return text.strip()
    return str(content).strip()


def normalize_evaluation_result(content, model_id):
    """Map model content to the worker result dict. Always includes provenance."""
    cleaned = extract_message_text(content)
    payload = _parse_evaluation_json(cleaned)
    provenance = chat_model_evidence(model_id)
    if payload is None:
        return {
            "score": None,
            "summary": cleaned,
            "strengths": [],
            "gaps": [],
            "evidence": [provenance],
            "chat_model": model_id,
        }
    evidence = _evidence_items(payload.get("evidence"))
    if not any(
        isinstance(item, dict) and item.get("chat_model") == model_id
        for item in evidence
    ):
        evidence.append(provenance)
    summary = _optional_string(payload.get("summary"))
    if not summary:
        summary = cleaned if not _has_structured_fields(payload) else ""
    return {
        "score": _optional_score(payload.get("score")) if "score" in payload else None,
        "summary": summary,
        "strengths": _string_list(payload.get("strengths")),
        "gaps": _string_list(payload.get("gaps")),
        "evidence": evidence,
        "chat_model": model_id,
    }


def _block_text(item):
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        item_type = item.get("type")
        if item_type in (None, "text") and item.get("text") is not None:
            return str(item["text"])
        return ""
    item_type = getattr(item, "type", None)
    text = getattr(item, "text", None)
    if item_type in (None, "text") and text is not None:
        return str(text)
    return ""


def _parse_evaluation_json(text):
    if not text:
        return None
    candidates = []
    fenced = _FENCE.search(text)
    if fenced:
        candidates.append(fenced.group(1).strip())
    candidates.append(text.strip())
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        candidates.append(text[start : end + 1])
    seen = set()
    for candidate in candidates:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        try:
            payload = json.loads(candidate)
        except (TypeError, ValueError):
            continue
        if isinstance(payload, dict) and any(key in payload for key in EVALUATION_KEYS):
            return payload
    return None


def _has_structured_fields(payload):
    return (
        _optional_score(payload.get("score")) is not None
        or _string_list(payload.get("strengths"))
        or _string_list(payload.get("gaps"))
        or _evidence_items(payload.get("evidence"))
    )


def _optional_score(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    score = float(value)
    if score < 0 or score > 100:
        return None
    return score


def _optional_string(value):
    if not isinstance(value, str):
        return ""
    return value.strip()


def _string_list(value):
    if isinstance(value, str):
        item = value.strip()
        return [item] if item else []
    if not isinstance(value, list):
        return []
    items = []
    for item in value:
        if isinstance(item, str) and item.strip():
            items.append(item.strip())
    return items


def _evidence_items(value):
    if not isinstance(value, list):
        return []
    items = []
    for item in value:
        if isinstance(item, dict):
            items.append(item)
        elif isinstance(item, str) and item.strip():
            items.append({"source": "model", "text": item.strip()})
    return items
