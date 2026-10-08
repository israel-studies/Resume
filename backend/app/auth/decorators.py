from functools import wraps

from flask import jsonify, session


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            return jsonify(error="unauthenticated"), 401
        return view(*args, **kwargs)

    return wrapped


def role_required(*allowed_roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("user_id") is None:
                return jsonify(error="unauthenticated"), 401
            if session.get("role") not in allowed_roles:
                return jsonify(error="forbidden"), 403
            return view(*args, **kwargs)

        return wrapped

    return decorator
