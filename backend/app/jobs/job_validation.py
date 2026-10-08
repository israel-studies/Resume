"""
Validates required Job fields for create and update operations.
"""

TITLE_MAX_LENGTH = 200
LOCATION_MAX_LENGTH = 255
REQUIRED_FIELDS = ("title", "description", "requirements", "location")


def _clean_text(value, field_name, max_length=None):
    if not isinstance(value, str):
        raise ValueError(f"{field_name} is required")
    cleaned = value.strip()
    if cleaned == "":
        raise ValueError(f"{field_name} is required")
    if max_length is not None and len(cleaned) > max_length:
        raise ValueError(f"{field_name} is too long")
    return cleaned


def validate_job_fields(data):
    if not isinstance(data, dict):
        raise ValueError("invalid job information")
    return {
        "title": _clean_text(data.get("title"), "title", TITLE_MAX_LENGTH),
        "description": _clean_text(data.get("description"), "description"),
        "requirements": _clean_text(data.get("requirements"), "requirements"),
        "location": _clean_text(data.get("location"), "location", LOCATION_MAX_LENGTH),
    }
