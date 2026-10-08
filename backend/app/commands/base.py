"""
Defines the Command base type for state-changing operations.
"""


class Command:
    def execute(self, *args, **kwargs):
        raise NotImplementedError
