"""
Creates the Flask application using the application factory.
"""

import logging

from flask import Flask

from backend.app.config import load_config
from backend.app.controllers.auth import bp as auth_bp
from backend.app.controllers.candidate import bp as candidate_bp
from backend.app.controllers.health import bp as health_bp
from backend.app.controllers.recruiter import bp as recruiter_bp
from backend.app.extensions import db, migrate


def create_app(config=None):
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s:%(name)s:%(message)s",
    )

    app = Flask(__name__)
    app.config.from_mapping(load_config())
    if config:
        app.config.update(config)

    db.init_app(app)
    migrate.init_app(app, db, directory="migrations")

    from backend.app import models as _models  # noqa: F401

    if app.config.get("TESTING") and app.config.get("CV_OBJECT_STORAGE") is None:
        from backend.app.cvs.object_storage import InMemoryObjectStorage

        app.config["CV_OBJECT_STORAGE"] = InMemoryObjectStorage()

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(candidate_bp)
    app.register_blueprint(recruiter_bp)
    return app
