"""
Deletes the Candidate's current CV from PostgreSQL, then best-effort storage cleanup.
"""

from backend.app.commands.base import Command
from backend.app.cvs.object_storage import best_effort_delete
from backend.app.events.store import append_event
from backend.app.extensions import db
from backend.app.queries.get_current_cv import GetCurrentCvQuery


class CvNotFoundError(ValueError):
    def __init__(self):
        super().__init__("cv not found")


class DeleteCvCommand(Command):
    def execute(self, owner_user_id):
        cv = GetCurrentCvQuery().execute(owner_user_id)
        if cv is None:
            raise CvNotFoundError()

        storage_path = cv.storage_path
        source = cv.source
        cv_id = cv.id
        db.session.delete(cv)
        append_event(
            event_type="CvDeleted",
            aggregate_type="CV",
            aggregate_id=cv_id,
            payload={"owner_user_id": owner_user_id, "source": source},
        )
        db.session.commit()
        best_effort_delete(storage_path)
        return True
