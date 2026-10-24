"""
Records explicit GitHub-analysis consent on the Candidate's current CV.

Consent does not depend on a GitHub URL, and existing Application snapshots stay unchanged.
"""

from datetime import datetime, timezone

from backend.app.commands.base import Command
from backend.app.commands.delete_cv import CvNotFoundError
from backend.app.events.store import append_event
from backend.app.extensions import db
from backend.app.github.consent import parse_github_analysis_consent
from backend.app.queries.get_current_cv import GetCurrentCvQuery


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
