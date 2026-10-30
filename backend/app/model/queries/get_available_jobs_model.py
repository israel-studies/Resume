"""
Reads open Jobs for Candidate discovery, optionally filtered by a text query.
"""

from sqlalchemy import func, or_

from backend.app.extensions import db
from backend.app.model.jobs.job_status_model import STATUS_OPEN
from backend.app.model.entities.job_model import Job
from backend.app.model.queries.query_base_model import Query


def _search_term(q):
    term = (q or "").strip().replace("%", "").replace("_", "")
    return term.lower()


class GetAvailableJobsQuery(Query):
    def execute(self, q=None):
        jobs = db.session.query(Job).filter_by(status=STATUS_OPEN)
        term = _search_term(q)
        if term:
            pattern = f"%{term}%"
            jobs = jobs.filter(
                or_(
                    func.lower(Job.title).like(pattern),
                    func.lower(Job.location).like(pattern),
                    func.lower(Job.description).like(pattern),
                    func.lower(Job.requirements).like(pattern),
                )
            )
        return jobs.order_by(Job.updated_at.desc(), Job.id.desc()).all()
