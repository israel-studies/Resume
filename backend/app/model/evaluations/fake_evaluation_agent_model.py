"""
Runs the Phase 10 foundation evaluation without calling a paid model.
"""

from backend.app.model.evaluations.cv_snapshot_hashing_model import snapshot_content_hash
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.job_model import Job
from backend.app.model.rag.cv_evidence_retrieval_model import index_application_snapshot, retrieve_cv_evidence
from backend.app.model.search.internet_search_model import get_internet_search


class FakeEvaluationAgent:
    """Indexes the snapshot, retrieves versioned evidence, and returns a structured result."""

    def evaluate(self, evaluation):
        application = Application.query.filter_by(id=evaluation.application_id).first()
        job = Job.query.filter_by(id=application.job_id).first()
        content_hash = evaluation.snapshot_content_hash or snapshot_content_hash(
            evaluation.snapshot_text
        )
        index_application_snapshot(
            application,
            content_hash,
            snapshot_version=evaluation.snapshot_version,
            snapshot_text=evaluation.snapshot_text,
        )
        evidence = retrieve_cv_evidence(
            application.id,
            evaluation.snapshot_version,
            job.requirements,
            top_k=5,
        )
        search_hits = get_internet_search().search(job.requirements)
        return {
            "score": 70.0,
            "summary": (
                f"Advisory foundation evaluation for {job.title} "
                f"snapshot version {evaluation.snapshot_version}."
            ),
            "strengths": [item["chunk_text"][:120] for item in evidence[:2]] or ["CV snapshot indexed"],
            "gaps": ["Recruiter review still required"],
            "evidence": [
                {**item, "source": "rag"} for item in evidence
            ] + [
                {**item, "source": "internet_search", "snapshot_version": evaluation.snapshot_version}
                for item in search_hits
            ],
        }
