"""
Reads a User account without modifying application state.
"""

from backend.app.extensions import db
from backend.app.models.user import User
from backend.app.queries.base import Query


class GetUserQuery(Query):
    def execute(self, user_id):
        return db.session.get(User, user_id)
