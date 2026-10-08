"""
Exposes the Flask application entrypoint for local and WSGI startup.
"""

from backend.app import create_app

app = create_app()
