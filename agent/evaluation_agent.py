"""
Builds the Deep Agent used by the independent worker. Chat model comes from config.
"""

from flask import current_app

from agent.tools.retrieve_cv_evidence import make_retrieve_tool
from agent.tools.search_professional_context import search_professional_context
from backend.app.evaluations.fake_agent import FakeEvaluationAgent
from backend.app.evaluations.hashing import snapshot_content_hash
from backend.app.models.application import Application
from backend.app.models.job import Job
from backend.app.rag.retrieve import index_application_snapshot


def resolve_gemini_chat_model(configured):
    if not configured:
        raise RuntimeError("GEMINI_CHAT_MODEL is not configured")
    if ":" not in configured:
        return f"google_genai:{configured}"
    return configured


def get_evaluation_agent():
    configured = current_app.config.get("AI_EVALUATION_AGENT")
    if configured is not None:
        return configured
    if current_app.config.get("TESTING") or current_app.config.get("AI_USE_FAKES"):
        return FakeEvaluationAgent()
    return DeepEvaluationAgent()


class DeepEvaluationAgent:
    """create_deep_agent wrapper. Invoked only by the worker process, never by Flask routes."""

    def evaluate(self, evaluation):
        from deepagents import create_deep_agent

        application = Application.query.filter_by(id=evaluation.application_id).first()
        job = Job.query.filter_by(id=application.job_id).first()
        index_application_snapshot(
            application,
            evaluation.snapshot_content_hash or snapshot_content_hash(evaluation.snapshot_text),
            snapshot_version=evaluation.snapshot_version,
            snapshot_text=evaluation.snapshot_text,
        )
        model = resolve_gemini_chat_model(current_app.config.get("GEMINI_CHAT_MODEL"))
        agent = create_deep_agent(
            model=model,
            tools=[
                make_retrieve_tool(application.id, evaluation.snapshot_version),
                search_professional_context,
            ],
            system_prompt=(
                "You are an advisory recruitment assistant. "
                "Use retrieve_cv_evidence for the Application snapshot only. "
                "Do not assume you were given the full CV. "
                "Use search_professional_context only for Job technologies, never for people. "
                "Never accept or reject the Candidate. "
                "Return a JSON object with score, summary, strengths, gaps, and evidence."
            ),
        )
        prompt = (
            f"Job title: {job.title}\n"
            f"Job requirements: {job.requirements}\n"
            f"Evaluate snapshot version {evaluation.snapshot_version}. "
            "Call retrieve_cv_evidence with the job requirements. "
            "Do not invent CV text that retrieval did not return."
        )
        result = agent.invoke({"messages": [{"role": "user", "content": prompt}]})
        content = result["messages"][-1].content
        return {
            "score": None,
            "summary": content if isinstance(content, str) else str(content),
            "strengths": [],
            "gaps": [],
            "evidence": [],
        }
