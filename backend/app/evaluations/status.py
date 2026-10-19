"""
Defines AI evaluation lifecycle statuses. Evaluations are advisory only.
"""

STATUS_PENDING = "pending"
STATUS_PROCESSING = "processing"
STATUS_COMPLETED = "completed"
STATUS_FAILED = "failed"
STATUS_CANCELLED = "cancelled"

OPEN_STATUSES = (STATUS_PENDING, STATUS_PROCESSING)
