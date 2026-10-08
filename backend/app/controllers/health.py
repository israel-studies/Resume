"""
Exposes the health-check endpoint used to verify that Flask is running.
"""

from flask import Blueprint, jsonify

bp = Blueprint("health", __name__)


@bp.get("/health")
def health():
    return jsonify(status="ok")
