"""
Creates or replaces the Candidate's current CV and records CvStored or CvReplaced.
"""

from datetime import datetime, timezone

from backend.app.commands.base import Command
from backend.app.cvs.extraction import CvValidationError, extract_file_text, normalize_pasted_text
from backend.app.cvs.object_storage import best_effort_delete, get_cv_storage, new_storage_path
from backend.app.cvs.sources import SOURCE_FILE, SOURCE_TEXT
from backend.app.events.store import append_event
from backend.app.github.consent import parse_github_analysis_consent
from backend.app.extensions import db
from backend.app.models.cv import CV
from backend.app.queries.get_current_cv import GetCurrentCvQuery


class SaveCvCommand(Command):
    def execute(
        self,
        owner_user_id,
        file_bytes=None,
        filename=None,
        text=None,
        github_analysis_consent=False,
    ):
        has_file = file_bytes is not None and filename
        has_text = text is not None
        if has_file and has_text and str(text).strip():
            raise CvValidationError("provide either a file or pasted text")
        if has_file:
            extracted_text, content_type = extract_file_text(file_bytes, filename)
            source = SOURCE_FILE
        elif has_text:
            extracted_text = normalize_pasted_text(text)
            source = SOURCE_TEXT
            content_type = None
            filename = None
        else:
            raise CvValidationError("file or text is required")
        consent = parse_github_analysis_consent(github_analysis_consent)

        existing = GetCurrentCvQuery().execute(owner_user_id)
        old_path = existing.storage_path if existing is not None else None
        previous_source = existing.source if existing is not None else None
        replacing = existing is not None
        new_path = None
        if source == SOURCE_FILE:
            new_path = new_storage_path(owner_user_id, filename)
            get_cv_storage().put(new_path, file_bytes, content_type)

        now = datetime.now(timezone.utc)
        if existing is None:
            cv = CV(
                owner_user_id=owner_user_id,
                source=source,
                original_filename=filename,
                content_type=content_type,
                storage_path=new_path,
                extracted_text=extracted_text,
                github_analysis_consent=consent,
                created_at=now,
                updated_at=now,
            )
            db.session.add(cv)
        else:
            cv = existing
            cv.source = source
            cv.original_filename = filename
            cv.content_type = content_type
            cv.storage_path = new_path
            cv.extracted_text = extracted_text
            cv.github_analysis_consent = consent
            cv.updated_at = now

        db.session.flush()
        append_event(
            event_type="CvReplaced" if replacing else "CvStored",
            aggregate_type="CV",
            aggregate_id=cv.id,
            payload={
                "owner_user_id": owner_user_id,
                "source": source,
                "original_filename": filename,
                "github_analysis_consent": consent,
                **({"previous_source": previous_source} if replacing else {}),
            },
        )
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            best_effort_delete(new_path)
            raise

        if old_path and old_path != new_path:
            best_effort_delete(old_path)
        return cv, replacing
