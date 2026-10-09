"""
Exposes Candidate dashboard, open-Job discovery, and current CV endpoints.
"""

from flask import Blueprint, jsonify, request, session

from backend.app.auth.decorators import mode_required
from backend.app.auth.modes import MODE_CANDIDATE
from backend.app.commands.delete_cv import CvNotFoundError, DeleteCvCommand
from backend.app.commands.save_cv import SaveCvCommand
from backend.app.cvs.extraction import CvValidationError
from backend.app.cvs.object_storage import ObjectStorageError
from backend.app.queries.get_available_jobs import GetAvailableJobsQuery
from backend.app.queries.get_current_cv import GetCurrentCvQuery
from backend.app.queries.get_current_user import GetCurrentUserQuery
from backend.app.queries.get_job_details import GetJobDetailsQuery

bp = Blueprint("candidate", __name__, url_prefix="/candidate")


def _job_payload(job):
    return {
        "id": job.id,
        "title": job.title,
        "description": job.description,
        "requirements": job.requirements,
        "location": job.location,
        "status": job.status,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }


def _cv_payload(cv):
    return {
        "id": cv.id,
        "source": cv.source,
        "original_filename": cv.original_filename,
        "content_type": cv.content_type,
        "extracted_text": cv.extracted_text,
        "created_at": cv.created_at.isoformat() if cv.created_at else None,
        "updated_at": cv.updated_at.isoformat() if cv.updated_at else None,
    }


@bp.get("/dashboard")
@mode_required(MODE_CANDIDATE)
def dashboard():
    user = GetCurrentUserQuery().execute(session.get("user_id"))
    return jsonify(
        title="Candidate Dashboard",
        email=user.email if user is not None else None,
        mode=MODE_CANDIDATE,
    )


@bp.get("/jobs")
@mode_required(MODE_CANDIDATE)
def list_jobs():
    jobs = GetAvailableJobsQuery().execute(request.args.get("q"))
    return jsonify([_job_payload(job) for job in jobs])


@bp.get("/jobs/<int:job_id>")
@mode_required(MODE_CANDIDATE)
def get_job(job_id):
    job = GetJobDetailsQuery().execute(job_id)
    if job is None:
        return jsonify(error="job not found"), 404
    return jsonify(_job_payload(job))


@bp.get("/cv")
@mode_required(MODE_CANDIDATE)
def get_cv():
    cv = GetCurrentCvQuery().execute(session.get("user_id"))
    if cv is None:
        return jsonify(error="cv not found"), 404
    return jsonify(_cv_payload(cv))


@bp.put("/cv")
@mode_required(MODE_CANDIDATE)
def save_cv():
    uploaded = request.files.get("file")
    file_bytes = None
    filename = None
    text = None
    if uploaded is not None and uploaded.filename:
        file_bytes = uploaded.read()
        filename = uploaded.filename
    elif request.is_json:
        text = (request.get_json(silent=True) or {}).get("text")
    else:
        return jsonify(error="file or text is required"), 400

    try:
        cv, replacing = SaveCvCommand().execute(
            session.get("user_id"),
            file_bytes=file_bytes,
            filename=filename,
            text=text,
        )
    except CvValidationError as exc:
        return jsonify(error=str(exc)), 400
    except ObjectStorageError:
        return jsonify(error="cv storage failed"), 503
    return jsonify(_cv_payload(cv)), 200 if replacing else 201


@bp.delete("/cv")
@mode_required(MODE_CANDIDATE)
def delete_cv():
    try:
        DeleteCvCommand().execute(session.get("user_id"))
    except CvNotFoundError as exc:
        return jsonify(error=str(exc)), 404
    return jsonify(status="ok")
