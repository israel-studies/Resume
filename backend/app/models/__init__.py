"""
Exports persistence models used by the Flask application.
"""

from backend.app.models.cv import CV
from backend.app.models.domain_event import DomainEvent
from backend.app.models.job import Job
from backend.app.models.user import User

__all__ = [
    "CV",
    "DomainEvent",
    "Job",
    "User",
]
