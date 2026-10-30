"""
Deep Agent tool that retrieves RAG evidence for one Application snapshot version.
"""

from backend.app.model.rag.cv_evidence_retrieval_model import retrieve_cv_evidence as retrieve


def make_retrieve_tool(application_id, snapshot_version):
    def retrieve_cv_evidence(query: str) -> list:
        """Retrieve relevant CV snapshot chunks for the Job requirements query."""
        return retrieve(application_id, snapshot_version, query, top_k=5)

    return retrieve_cv_evidence
