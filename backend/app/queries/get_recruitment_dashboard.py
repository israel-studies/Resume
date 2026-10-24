"""
Reads the Recruiter's owned Jobs with active-applicant counts in one grouped query.

Withdrawn Applications are not counted. Jobs with zero applicants are kept.
No candidate data is selected.
"""

from sqlalchemy import and_, func

from backend.app.applications.status import ACTIVE_APPLICANT_STATUSES
from backend.app.extensions import db
from backend.app.models.application import Application
from backend.app.models.job import Job
from backend.app.queries.base import Query


class GetRecruitmentDashboardQuery(Query):
    def execute(self, owner_user_id):
        return (
            db.session.query(Job, func.count(Application.id))
            .outerjoin(
                Application,
                and_(
                    Application.job_id == Job.id,
                    Application.status.in_(ACTIVE_APPLICANT_STATUSES),
                ),
            )
            .filter(Job.owner_user_id == owner_user_id)
            .group_by(Job.id)
            .order_by(Job.updated_at.desc(), Job.id.desc())
            .all()
        )
