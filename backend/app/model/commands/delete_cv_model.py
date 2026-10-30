"""
Deletes the Candidate's current CV from PostgreSQL, then best-effort storage cleanup.
"""

from backend.app.model.commands.command_base_model import Command
from backend.app.model.cvs.cv_object_storage_model import best_effort_delete
from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.queries.get_current_cv_model import GetCurrentCvQuery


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
