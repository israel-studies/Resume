"""
Exports persistence models used by the Flask application.
"""

from backend.app.models.ai_evaluation import AiEvaluation
from backend.app.models.application import Application
from backend.app.models.cv import CV
from backend.app.models.domain_event import DomainEvent
from backend.app.models.job import Job
from backend.app.models.user import User

__all__ = [
    "AiEvaluation",
    "Application",
    "CV",
    "DomainEvent",
    "Job",
    "User",
]
