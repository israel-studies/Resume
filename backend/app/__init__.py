"""
Creates the Flask application using the application factory.
"""

import logging

from flask import Flask

from backend.app.config import load_config
from backend.app.controller.auth_controller import bp as auth_bp
from backend.app.controller.candidate_controller import bp as candidate_bp
from backend.app.controller.health_controller import bp as health_bp
from backend.app.controller.recruiter_controller import bp as recruiter_bp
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

    from backend.app.model import entities as _models  # noqa: F401

    if app.config.get("TESTING") and app.config.get("CV_OBJECT_STORAGE") is None:
        from backend.app.model.cvs.cv_object_storage_model import InMemoryObjectStorage

        app.config["CV_OBJECT_STORAGE"] = InMemoryObjectStorage()

    if app.config.get("TESTING") or app.config.get("AI_USE_FAKES"):
        if app.config.get("AI_EMBEDDING_MODEL") is None:
            from backend.app.model.rag.cv_embeddings_model import FakeEmbeddingModel

            app.config["AI_EMBEDDING_MODEL"] = FakeEmbeddingModel()
        if app.config.get("CV_VECTOR_STORE") is None:
            from backend.app.model.rag.cv_vector_store_model import InMemoryVectorStore

            app.config["CV_VECTOR_STORE"] = InMemoryVectorStore()
        if app.config.get("INTERNET_SEARCH") is None:
            from backend.app.model.search.internet_search_model import FakeInternetSearch

            app.config["INTERNET_SEARCH"] = FakeInternetSearch()
        if app.config.get("GITHUB_HTTP") is None:
            from agent.mcp.github_http import FakeGithubHttp

            app.config["GITHUB_HTTP"] = FakeGithubHttp()
        if app.config.get("AI_EVALUATION_AGENT") is None:
            from backend.app.model.evaluations.fake_evaluation_agent_model import FakeEvaluationAgent

            app.config["AI_EVALUATION_AGENT"] = FakeEvaluationAgent()

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(candidate_bp)
    app.register_blueprint(recruiter_bp)
    return app
