"""
Reads the Recruiter's owned Jobs with active-applicant counts in one grouped query.

Withdrawn Applications are not counted. Jobs with zero applicants are kept.
No candidate data is selected.
"""

from sqlalchemy import and_, func

from backend.app.model.applications.application_status_model import ACTIVE_APPLICANT_STATUSES
from backend.app.extensions import db
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.job_model import Job
from backend.app.model.queries.query_base_model import Query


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
