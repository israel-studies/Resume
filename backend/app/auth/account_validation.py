"""
Validates shared account email and password rules for registration.
"""

import re

MIN_PASSWORD_LENGTH = 8
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(email):
    if email is None:
        return ""
    return str(email).strip().lower()


def validate_registration(email, password):
    normalized = normalize_email(email)
    if not normalized or _EMAIL_PATTERN.match(normalized) is None:
        raise ValueError("invalid email")
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError("password must be at least 8 characters")
    return normalized
