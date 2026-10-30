"""
Defines the Query base type for read-only operations.
"""


class Query:
    def execute(self, *args, **kwargs):
        raise NotImplementedError
