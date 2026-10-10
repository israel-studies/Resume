"""
Defines Application statuses. Phase 7 writes submitted only.
"""

STATUS_SUBMITTED = "submitted"
STATUS_ACCEPTED = "accepted"
STATUS_REJECTED = "rejected"

EDITABLE_STATUSES = {STATUS_SUBMITTED}
FINAL_STATUSES = {STATUS_ACCEPTED, STATUS_REJECTED}
