"""
Records explicit GitHub-analysis consent on the Candidate's current CV.

Consent does not depend on a GitHub URL, and existing Application snapshots stay unchanged.
"""

from datetime import datetime, timezone

from backend.app.model.commands.command_base_model import Command
from backend.app.model.commands.delete_cv_model import CvNotFoundError
from backend.app.model.events.domain_event_store_model import append_event
from backend.app.extensions import db
from backend.app.model.github.github_analysis_consent_model import parse_github_analysis_consent
from backend.app.model.queries.get_current_cv_model import GetCurrentCvQuery


class UpdateGithubAnalysisConsentCommand(Command):
    def execute(self, owner_user_id, github_analysis_consent):
        cv = GetCurrentCvQuery().execute(owner_user_id)
        if cv is None:
            raise CvNotFoundError()
        consent = parse_github_analysis_consent(github_analysis_consent)
        if bool(cv.github_analysis_consent) == consent:
            return cv
        cv.github_analysis_consent = consent
        cv.updated_at = datetime.now(timezone.utc)
        append_event(
            event_type="GithubAnalysisConsentUpdated",
            aggregate_type="CV",
            aggregate_id=cv.id,
            payload={
                "owner_user_id": owner_user_id,
                "github_analysis_consent": consent,
            },
        )
        db.session.commit()
        return cv
