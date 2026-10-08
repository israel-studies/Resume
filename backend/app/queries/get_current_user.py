"""
Reads the authenticated User account by session user_id without writing state.
"""

from backend.app.queries.get_user import GetUserQuery
from backend.app.queries.base import Query


class GetCurrentUserQuery(Query):
    def execute(self, user_id):
        return GetUserQuery().execute(user_id)
