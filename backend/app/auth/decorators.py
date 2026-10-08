"""
Provides reusable login and session-mode authorization decorators.
"""

from functools import wraps

from flask import jsonify, session


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            return jsonify(error="unauthenticated"), 401
        return view(*args, **kwargs)

    return wrapped


def mode_required(*allowed_modes):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("user_id") is None:
                return jsonify(error="unauthenticated"), 401
            if session.get("mode") not in allowed_modes:
                return jsonify(error="forbidden"), 403
            return view(*args, **kwargs)

        return wrapped

    return decorator
