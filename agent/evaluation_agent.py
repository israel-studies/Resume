"""
Builds the Deep Agent used by the independent worker.

Chat models come from config. Transient HTTP 502/503/504 errors restart a
fresh Deep Agent with the next fallback inside the same evaluation. Model
message content is normalized into the advisory evaluation schema.
"""

import logging

from flask import current_app

from agent.tools.github_mcp import github_tools_for_evaluation
from agent.tools.retrieve_cv_evidence import make_retrieve_tool
from agent.tools.search_professional_context import search_professional_context
from backend.app.model.evaluations.gemini_chat_fallback_model import (
    is_transient_availability_error,
    resolve_chat_model_sequence,
)
from backend.app.model.evaluations.evaluation_result_normalization_model import normalize_evaluation_result
from backend.app.model.evaluations.fake_evaluation_agent_model import FakeEvaluationAgent
from backend.app.model.evaluations.gemini_chat_model import (
    build_gemini_chat_model,
    resolve_gemini_chat_model,
)
from backend.app.model.evaluations.cv_snapshot_hashing_model import snapshot_content_hash
from backend.app.model.evaluations.evaluation_run_budget_model import (
    KIND_GEMINI_CHAT,
    begin_evaluation_run,
    current_evaluation_run_budget,
    reset_evaluation_run,
)
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.job_model import Job
from backend.app.model.rag.cv_evidence_retrieval_model import index_application_snapshot

# LangGraph counts every superstep. This graph needs the before-agent step,
# four model/tool pairs (RAG, Tavily, portfolio, inspect), the final model
# step, and the exit step. 10 raises after the final answer is produced.
# API request budgets stay separate and are not derived from this number.
DEFAULT_AGENT_RECURSION_LIMIT = 11
logger = logging.getLogger(__name__)


def get_evaluation_agent():
    configured = current_app.config.get("AI_EVALUATION_AGENT")
    if configured is not None:
        return configured
    if current_app.config.get("TESTING") or current_app.config.get("AI_USE_FAKES"):
        return FakeEvaluationAgent()
    return DeepEvaluationAgent()


def agent_recursion_limit():
    raw = current_app.config.get("AI_AGENT_RECURSION_LIMIT")
    if raw is None or raw == "":
        value = DEFAULT_AGENT_RECURSION_LIMIT
    else:
        value = int(raw)
    if value <= 0:
        raise RuntimeError("AI_AGENT_RECURSION_LIMIT must be positive")
    return value


class DeepEvaluationAgent:
    """create_deep_agent wrapper. Invoked only by the worker process, never by Flask routes."""

    def evaluate(self, evaluation):
        from agent.deep_agent_safety import ensure_recruitment_harness_profile

        token = begin_evaluation_run()
        try:
            application = Application.query.filter_by(id=evaluation.application_id).first()
            job = Job.query.filter_by(id=application.job_id).first()
            index_application_snapshot(
                application,
                evaluation.snapshot_content_hash or snapshot_content_hash(evaluation.snapshot_text),
                snapshot_version=evaluation.snapshot_version,
                snapshot_text=evaluation.snapshot_text,
            )
            ensure_recruitment_harness_profile()
            prompt = (
                f"Job title: {job.title}\n"
                f"Job requirements: {job.requirements}\n"
                f"Evaluate snapshot version {evaluation.snapshot_version}. "
                "Call retrieve_cv_evidence with the job requirements. "
                "Do not invent CV text that retrieval did not return."
            )
            if github_tools_for_evaluation(evaluation):
                prompt += (
                    " The Candidate approved public GitHub analysis. "
                    "Call get_github_portfolio once, then call inspect_github_repository "
                    "for the one repository most relevant to the job requirements."
                )
            models = resolve_chat_model_sequence()
            last_error = None
            for index, model_id in enumerate(models):
                if last_error is not None and _chat_budget_exhausted():
                    budget = current_evaluation_run_budget()
                    raise RuntimeError(
                        f"{KIND_GEMINI_CHAT} request limit exceeded "
                        f"({budget.limits[KIND_GEMINI_CHAT]} per evaluation)"
                    ) from last_error
                try:
                    result = self._invoke_deep_agent(
                        application, evaluation, model_id, prompt
                    )
                    return normalize_evaluation_result(
                        result["messages"][-1].content, model_id
                    )
                except Exception as exc:
                    last_error = exc
                    if not is_transient_availability_error(exc):
                        raise
                    if index + 1 < len(models):
                        logger.warning(
                            "Gemini Chat model %s unavailable; restarting Deep Agent with %s",
                            model_id,
                            models[index + 1],
                        )
                    continue
            raise RuntimeError(
                "all configured Gemini Chat models failed with transient availability errors"
            ) from last_error
        finally:
            reset_evaluation_run(token)

    def _invoke_deep_agent(self, application, evaluation, model_id, prompt):
        from deepagents import create_deep_agent

        from agent.deep_agent_safety import (
            recruitment_backend,
            recruitment_filesystem_middleware,
            recruitment_filesystem_permissions,
        )

        model = build_gemini_chat_model(f"google_genai:{model_id}")
        agent = create_deep_agent(
            model=model,
            tools=[
                make_retrieve_tool(application.id, evaluation.snapshot_version),
                search_professional_context,
                *github_tools_for_evaluation(evaluation),
            ],
            middleware=[recruitment_filesystem_middleware()],
            permissions=recruitment_filesystem_permissions(),
            backend=recruitment_backend(),
            system_prompt=(
                "You are an advisory recruitment assistant. "
                "Use retrieve_cv_evidence for the Application snapshot only. "
                "Do not assume you were given the full CV. "
                "Use search_professional_context only for Job technologies, never for people. "
                "GitHub MCP tools, when present, read only the snapshot-approved public profile. "
                "GitHub evidence is not CV evidence and does not prove authorship or skill. "
                "If GitHub data is missing or unavailable, do not reduce the score for that reason. "
                "Never accept or reject the Candidate. "
                "Return a JSON object with score, summary, strengths, gaps, and evidence. "
                "Each evidence item is an object with source and text. source is "
                "\"cv\" for retrieve_cv_evidence, \"internet_search\" for "
                "search_professional_context, or \"github_mcp\" for GitHub tools."
            ),
        )
        return agent.invoke(
            {"messages": [{"role": "user", "content": prompt}]},
            config={"recursion_limit": agent_recursion_limit()},
        )


def _chat_budget_exhausted():
    budget = current_evaluation_run_budget()
    if budget is None:
        return False
    return budget.counts[KIND_GEMINI_CHAT] >= budget.limits[KIND_GEMINI_CHAT]
