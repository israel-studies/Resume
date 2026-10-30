"""
Reads a User account without modifying application state.
"""

from backend.app.extensions import db
from backend.app.model.entities.user_model import User
from backend.app.model.queries.query_base_model import Query


class GetUserQuery(Query):
    def execute(self, user_id):
        return db.session.get(User, user_id)
