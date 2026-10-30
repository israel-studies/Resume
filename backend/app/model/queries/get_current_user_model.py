"""
Reads the authenticated User account by session user_id without writing state.
"""

from backend.app.model.queries.get_user_model import GetUserQuery
from backend.app.model.queries.query_base_model import Query


class GetCurrentUserQuery(Query):
    def execute(self, user_id):
        return GetUserQuery().execute(user_id)
