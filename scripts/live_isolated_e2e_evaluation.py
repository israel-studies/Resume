"""
One isolated live AI evaluation. Creates only fictional records and deletes
exactly those IDs. Does not start the polling worker.

Refuses to start unless ALLOW_LIVE_ISOLATED_E2E and
LIVE_ISOLATED_DATABASE_URL are set. The configured Supabase URL is never
used.
"""

from __future__ import annotations

import inspect
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy import bindparam, text

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app import create_app
from backend.app.model.commands.create_job_model import CreateJobCommand
from backend.app.model.commands.create_user_model import CreateUserCommand
from backend.app.model.commands.save_cv_model import SaveCvCommand
from backend.app.model.commands.submit_application_model import SubmitApplicationCommand
from backend.app.model.evaluations.cv_snapshot_hashing_model import snapshot_content_hash
from backend.app.model.evaluations.ai_evaluation_status_model import STATUS_COMPLETED, STATUS_PENDING
from backend.app.extensions import db
from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from backend.app.model.entities.application_model import Application
from backend.app.model.queries.get_ai_evaluation_model import GetAiEvaluationQuery
from backend.app.model.rag.cv_chunking_model import chunk_cv_text
from backend.app.model.rag.cv_embeddings_model import GeminiEmbeddingModel
from backend.app.model.rag.cv_vector_store_model import PgVectorStore, get_vector_store
from backend.app.model.search.internet_search_model import TavilyInternetSearch
from agent.evaluation_agent import DeepEvaluationAgent, get_evaluation_agent
from agent.worker import process_one

FICTIONAL_CV = (
    "Fictional candidate Jordan Maple builds inventory APIs at Northwind Labs. "
    "Python Flask and SQL experience only. This text is synthetic test data."
)
JOB = {
    "title": "Fictional Flask API Engineer",
    "description": "Build fictional inventory APIs for a course project.",
    "requirements": "Python Flask and SQL experience.",
    "location": "Tel Aviv",
}
PERSONAL_TOKENS = (
    "jordan",
    "maple",
    "northwind",
    "example.test",
    "@",
)
REQUIRED_TABLES = (
    "users",
    "jobs",
    "cvs",
    "applications",
    "ai_evaluations",
    "domain_events",
    "cv_embedding_chunks",
)
EXPECTED_EVENTS = (
    "UserRegistered",
    "JobCreated",
    "CvStored",
    "ApplicationSubmitted",
    "EvaluationRequested",
    "EvaluationStarted",
    "AIEvaluationCompleted",
)


ALLOW_LIVE_ISOLATED_E2E = "ALLOW_LIVE_ISOLATED_E2E"
LIVE_ISOLATED_DATABASE_URL = "LIVE_ISOLATED_DATABASE_URL"


def log(message):
    print(message, flush=True)


def refuse(message):
    """Exit before Flask, database, or AI clients are created."""
    log(f"REFUSED: {message}")
    raise SystemExit(2)


def require_explicit_isolated_target():
    """Refuse the configured app database, including Supabase.

    The script only runs when the caller opts in and supplies a separate
    isolated PostgreSQL URL. That URL is forced into DATABASE_URL so
    create_app cannot fall through to the project .env.
    """
    from dotenv import load_dotenv

    load_dotenv()
    flag = os.environ.get(ALLOW_LIVE_ISOLATED_E2E, "").strip().lower()
    if flag not in {"1", "true", "yes"}:
        refuse(
            "this script does not use the configured application database. "
            f"Set {ALLOW_LIVE_ISOLATED_E2E}=1 and {LIVE_ISOLATED_DATABASE_URL} "
            "to an isolated PostgreSQL URL that is not Supabase."
        )
    isolated = os.environ.get(LIVE_ISOLATED_DATABASE_URL, "").strip()
    if not isolated:
        refuse(f"{LIVE_ISOLATED_DATABASE_URL} is required")
    parsed = urlparse(isolated)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"postgresql", "postgres"} or not host:
        refuse(f"{LIVE_ISOLATED_DATABASE_URL} must be a postgresql URL")
    if "supabase" in host:
        refuse(f"{LIVE_ISOLATED_DATABASE_URL} must not point at Supabase")
    os.environ["DATABASE_URL"] = isolated
    return isolated


def assert_isolated_database(uri):
    parsed = urlparse(uri or "")
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"postgresql", "postgres"} or not host:
        raise RuntimeError("isolated database URL is not postgresql")
    if "supabase" in host:
        raise RuntimeError("isolated database URL must not point at Supabase")


def redact_db_url(uri):
    parsed = urlparse(uri or "")
    database = (parsed.path or "").lstrip("/") or "(none)"
    return {
        "scheme": parsed.scheme or "(none)",
        "host_present": bool(parsed.hostname),
        "database": database.split("?")[0],
    }


def classify_gemini_url(url):
    text_url = str(url or "").lower()
    if "embedcontent" in text_url or "embed" in text_url:
        return "embeddings"
    if "generatecontent" in text_url or "generate" in text_url:
        return "chat"
    return "other"


def collect_ids(sql, params):
    rows = db.session.execute(sql, params).fetchall()
    return [row[0] for row in rows]


def select_in(sql, ids):
    if not ids:
        return []
    statement = text(sql).bindparams(bindparam("ids", expanding=True))
    return db.session.execute(statement, {"ids": list(ids)}).fetchall()


def delete_in(sql, ids):
    if not ids:
        return
    statement = text(sql).bindparams(bindparam("ids", expanding=True))
    db.session.execute(statement, {"ids": list(ids)})


def preflight(app, counters):
    issues = []
    uri = app.config.get("SQLALCHEMY_DATABASE_URI")
    db_info = redact_db_url(uri)
    log(f"PREFLIGHT db {db_info}")
    if db_info["scheme"] != "postgresql":
        issues.append("database is not postgresql")
    try:
        assert_isolated_database(uri)
    except RuntimeError as exc:
        issues.append(str(exc))

    if app.config.get("TESTING"):
        issues.append("TESTING is enabled")
    if app.config.get("AI_USE_FAKES"):
        issues.append("AI_USE_FAKES is enabled")
    if app.config.get("AI_EMBEDDING_MODEL") is not None:
        issues.append("AI_EMBEDDING_MODEL override is set")
    if app.config.get("CV_VECTOR_STORE") is not None:
        issues.append("CV_VECTOR_STORE override is set")
    if app.config.get("INTERNET_SEARCH") is not None:
        issues.append("INTERNET_SEARCH override is set")
    if app.config.get("AI_EVALUATION_AGENT") is not None:
        issues.append("AI_EVALUATION_AGENT override is set")

    for name, expected in (
        ("GEMINI_CHAT_TIMEOUT_SECONDS", "30"),
        ("GEMINI_EMBEDDING_TIMEOUT_SECONDS", "30"),
        ("TAVILY_TIMEOUT_SECONDS", "30"),
        ("AI_EVALUATION_MAX_GEMINI_CHAT", "8"),
        ("AI_EVALUATION_MAX_GEMINI_EMBEDDINGS", "4"),
        ("AI_EVALUATION_MAX_TAVILY", "2"),
    ):
        raw = app.config.get(name)
        value = "30" if raw in (None, "") and name.endswith("SECONDS") else raw
        if str(value) != expected:
            issues.append(f"{name}={raw!r} expected {expected}")

    present = {
        row[0]
        for row in db.session.execute(
            text(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public' AND table_name IN :names"
            ).bindparams(bindparam("names", expanding=True)),
            {"names": list(REQUIRED_TABLES)},
        )
    }
    missing = [name for name in REQUIRED_TABLES if name not in present]
    if missing:
        issues.append(f"missing tables {missing}")
    ext = db.session.execute(
        text("SELECT extname FROM pg_extension WHERE extname = 'vector'")
    ).first()
    if ext is None:
        issues.append("pgvector extension missing")

    store = get_vector_store()
    agent = get_evaluation_agent()
    log(f"PREFLIGHT store={type(store).__name__} agent={type(agent).__name__}")
    if not isinstance(store, PgVectorStore):
        issues.append(f"vector store is {type(store).__name__}")
    if not isinstance(agent, DeepEvaluationAgent):
        issues.append(f"agent is {type(agent).__name__}")

    from backend.app.model.evaluations.gemini_chat_model import (
        build_gemini_chat_model,
        chat_timeout_seconds,
    )
    from backend.app.model.rag.cv_embeddings_model import _create_gemini_client, _embedding_timeout_ms
    from backend.app.model.search.internet_search_model import _tavily_timeout_seconds

    chat = build_gemini_chat_model()
    log(
        "PREFLIGHT chat "
        f"timeout={chat.timeout} max_retries={chat.max_retries} "
        f"resolved_timeout={chat_timeout_seconds()}"
    )
    if float(chat.timeout) != 30:
        issues.append(f"chat timeout={chat.timeout}")
    if int(chat.max_retries) != 1:
        issues.append(f"chat max_retries={chat.max_retries}")

    gemini_client = _create_gemini_client()
    http_options = gemini_client._api_client._http_options
    retry = http_options.retry_options
    attempts = getattr(retry, "attempts", None)
    log(
        "PREFLIGHT embeddings "
        f"timeout_ms={http_options.timeout} attempts={attempts} "
        f"resolved_ms={_embedding_timeout_ms()}"
    )
    if int(http_options.timeout) != 30000:
        issues.append(f"embedding timeout_ms={http_options.timeout}")
    if int(attempts) != 1:
        issues.append(f"embedding attempts={attempts}")

    tavily_timeout = _tavily_timeout_seconds()
    from tavily import TavilyClient

    tavily = TavilyClient(api_key="local-preflight-key")
    adapter_totals = [
        getattr(adapter.max_retries, "total", adapter.max_retries)
        for adapter in tavily.session.adapters.values()
    ]
    log(f"PREFLIGHT tavily timeout={tavily_timeout} adapter_retries={adapter_totals}")
    if float(tavily_timeout) != 30:
        issues.append(f"tavily timeout={tavily_timeout}")
    if any(total != 0 for total in adapter_totals):
        issues.append(f"tavily retries={adapter_totals}")

    source = inspect.getsource(process_one)
    select_source = inspect.getsource(
        sys.modules["agent.worker"]._select_evaluation_id
    )
    if "evaluation_id" not in inspect.signature(process_one).parameters:
        issues.append("process_one has no evaluation_id")
    if "ReclaimStaleAiEvaluationsCommand" not in select_source:
        issues.append("FIFO path missing reclaim")
    if "if evaluation_id is None" not in select_source:
        issues.append("targeted path does not skip reclaim")
    log("PREFLIGHT targeted process_one available")

    for name in ("GOOGLE_API_KEY", "TAVILY_API_KEY", "GEMINI_CHAT_MODEL"):
        if not app.config.get(name):
            issues.append(f"{name} missing")
    log(
        "PREFLIGHT secrets_present "
        f"google={bool(app.config.get('GOOGLE_API_KEY'))} "
        f"tavily={bool(app.config.get('TAVILY_API_KEY'))} "
        f"chat_model_configured={bool(app.config.get('GEMINI_CHAT_MODEL'))}"
    )

    chunks = chunk_cv_text(FICTIONAL_CV)
    log(f"PREFLIGHT cv_chunks={len(chunks)} chars={len(FICTIONAL_CV)}")
    if len(chunks) != 1:
        issues.append(f"expected one CV chunk, got {len(chunks)}")

    if issues:
        raise RuntimeError("PREFLIGHT failed: " + "; ".join(issues))
    log("PREFLIGHT PASS")
    counters["preflight_ok"] = True


def install_isolation_hooks(expected_evaluation_id, counters):
    import deepagents
    import google.genai._api_client as api_client
    from tavily import TavilyClient

    from agent.tools.search_professional_context import search_professional_context
    from backend.app.model.commands.reclaim_stale_ai_evaluations_model import (
        ReclaimStaleAiEvaluationsCommand,
    )
    from backend.app.model.evaluations.evaluation_run_budget_model import EvaluationRunBudget
    from backend.app.model.queries.list_pending_ai_evaluations_model import (
        ListPendingAiEvaluationsQuery,
    )
    import agent.evaluation_agent as evaluation_agent
    import agent.worker as worker

    def abort_global(name):
        def boom(*args, **kwargs):
            raise RuntimeError(f"ABORT: {name} invoked during targeted evaluation")

        return boom

    worker.ReclaimStaleAiEvaluationsCommand.execute = abort_global("reclaim")
    worker.ListPendingAiEvaluationsQuery.execute = abort_global("list_pending")
    ReclaimStaleAiEvaluationsCommand.execute = abort_global("reclaim")
    ListPendingAiEvaluationsQuery.execute = abort_global("list_pending")

    original_process_one = worker.process_one

    def guarded_process_one(evaluation_id=None):
        if evaluation_id is None:
            raise RuntimeError("ABORT: process_one() without evaluation_id")
        if int(evaluation_id) != int(expected_evaluation_id):
            raise RuntimeError(
                f"ABORT: process_one({evaluation_id}) is not {expected_evaluation_id}"
            )
        counters["process_one_calls"] += 1
        return original_process_one(evaluation_id=evaluation_id)

    worker.process_one = guarded_process_one

    original_record = EvaluationRunBudget.record

    def counting_record(self, kind):
        counters["budget"][kind] = counters["budget"].get(kind, 0) + 1
        return original_record(self, kind)

    EvaluationRunBudget.record = counting_record

    original_request_once = api_client.BaseApiClient._request_once
    original_async_request_once = api_client.BaseApiClient._async_request_once

    def counting_request_once(self, http_request, stream=False):
        kind = classify_gemini_url(getattr(http_request, "url", ""))
        counters["http"][kind] = counters["http"].get(kind, 0) + 1
        counters["http"]["total"] = counters["http"].get("total", 0) + 1
        return original_request_once(self, http_request, stream)

    async def counting_async_request_once(self, http_request, stream=False):
        kind = classify_gemini_url(getattr(http_request, "url", ""))
        counters["http"][kind] = counters["http"].get(kind, 0) + 1
        counters["http"]["total"] = counters["http"].get("total", 0) + 1
        return await original_async_request_once(self, http_request, stream)

    api_client.BaseApiClient._request_once = counting_request_once
    api_client.BaseApiClient._async_request_once = counting_async_request_once

    original_tavily_search = TavilyClient._search

    def counting_tavily_search(self, query, **kwargs):
        lowered = (query or "").lower()
        counters["tavily_queries"].append(query)
        if any(token in lowered for token in PERSONAL_TOKENS):
            counters["tavily_personal"] = True
            raise RuntimeError("ABORT: Tavily query contained personal data")
        counters["http"]["tavily"] = counters["http"].get("tavily", 0) + 1
        return original_tavily_search(self, query, **kwargs)

    TavilyClient._search = counting_tavily_search

    original_retrieve = evaluation_agent.make_retrieve_tool

    def counting_retrieve(application_id, snapshot_version):
        tool = original_retrieve(application_id, snapshot_version)

        def retrieve_cv_evidence(query: str):
            counters["tools"].append(("retrieve_cv_evidence", query))
            return tool(query)

        retrieve_cv_evidence.__name__ = "retrieve_cv_evidence"
        retrieve_cv_evidence.__doc__ = tool.__doc__
        return retrieve_cv_evidence

    evaluation_agent.make_retrieve_tool = counting_retrieve

    original_search = search_professional_context

    def counting_search(query: str):
        counters["tools"].append(("search_professional_context", query))
        return original_search(query)

    counting_search.__name__ = "search_professional_context"
    counting_search.__doc__ = original_search.__doc__
    evaluation_agent.search_professional_context = counting_search

    original_create = deepagents.create_deep_agent

    def counting_create_deep_agent(**kwargs):
        graph = original_create(**kwargs)
        original_invoke = graph.invoke

        def invoke(payload, config=None):
            result = original_invoke(payload, config)
            for message in result.get("messages", []):
                for call in getattr(message, "tool_calls", None) or []:
                    name = call.get("name") if isinstance(call, dict) else getattr(call, "name", None)
                    args = call.get("args") if isinstance(call, dict) else getattr(call, "args", {})
                    counters["agent_tool_calls"].append((name, args))
                    if name in ("execute", "write_file", "task", "ls", "read_file"):
                        counters["banned_tools"].append(name)
            return result

        graph.invoke = invoke
        return graph

    deepagents.create_deep_agent = counting_create_deep_agent
    return guarded_process_one


def create_fixtures(stamp, ids):
    recruiter_email = f"{stamp}.recruiter@example.test"
    candidate_email = f"{stamp}.candidate@example.test"
    existing = db.session.execute(
        text("SELECT email FROM users WHERE email IN :emails").bindparams(
            bindparam("emails", expanding=True)
        ),
        {"emails": [recruiter_email, candidate_email]},
    ).fetchall()
    if existing:
        raise RuntimeError("fictional emails already exist")

    ids["stamp"] = stamp
    recruiter = CreateUserCommand().execute(recruiter_email, "fictional-live-e2e-password")
    ids["recruiter_id"] = recruiter.id
    candidate = CreateUserCommand().execute(candidate_email, "fictional-live-e2e-password")
    ids["candidate_id"] = candidate.id
    job = CreateJobCommand().execute(recruiter.id, JOB)
    ids["job_id"] = job.id
    cv, _replaced = SaveCvCommand().execute(candidate.id, text=FICTIONAL_CV)
    ids["cv_id"] = cv.id
    application = SubmitApplicationCommand().execute(candidate.id, job.id)
    ids["application_id"] = application.id
    evaluation = AiEvaluation.query.filter_by(
        application_id=application.id, snapshot_version=1
    ).one()
    ids["evaluation_id"] = evaluation.id
    ids.setdefault("chunk_ids", [])
    ids.setdefault("event_ids", [])
    refresh_related_ids(ids)
    log(
        "FIXTURES "
        f"recruiter={ids['recruiter_id']} candidate={ids['candidate_id']} "
        f"job={ids['job_id']} cv={ids['cv_id']} application={ids['application_id']} "
        f"evaluation={ids['evaluation_id']}"
    )
    return ids


def refresh_related_ids(ids):
    clauses = []
    params = {}
    user_ids = [
        str(value)
        for value in (ids.get("recruiter_id"), ids.get("candidate_id"))
        if value is not None
    ]
    if user_ids:
        clauses.append("(aggregate_type = 'User' AND aggregate_id IN :user_ids)")
        params["user_ids"] = user_ids
    for aggregate_type, key in (
        ("Job", "job_id"),
        ("CV", "cv_id"),
        ("Application", "application_id"),
        ("AiEvaluation", "evaluation_id"),
    ):
        if ids.get(key) is None:
            continue
        param = f"{key}_text"
        clauses.append(f"(aggregate_type = '{aggregate_type}' AND aggregate_id = :{param})")
        params[param] = str(ids[key])
    event_ids = list(ids.get("event_ids") or [])
    if clauses:
        sql = text("SELECT id FROM domain_events WHERE " + " OR ".join(clauses))
        if "user_ids" in params:
            sql = sql.bindparams(bindparam("user_ids", expanding=True))
        event_ids.extend(collect_ids(sql, params))
    ids["event_ids"] = sorted(set(event_ids))
    if ids.get("application_id"):
        chunk_ids = collect_ids(
            text("SELECT id FROM cv_embedding_chunks WHERE application_id = :application_id"),
            {"application_id": ids["application_id"]},
        )
        ids["chunk_ids"] = sorted(set((ids.get("chunk_ids") or []) + chunk_ids))
    else:
        ids["chunk_ids"] = list(ids.get("chunk_ids") or [])


def verify_pending(ids):
    evaluation = GetAiEvaluationQuery().execute(ids["evaluation_id"])
    application = db.session.get(Application, ids["application_id"])
    if evaluation is None:
        raise RuntimeError("evaluation missing")
    if evaluation.status != STATUS_PENDING:
        raise RuntimeError(f"evaluation status={evaluation.status}")
    if evaluation.application_id != ids["application_id"]:
        raise RuntimeError("evaluation application mismatch")
    if evaluation.snapshot_version != 1:
        raise RuntimeError(f"snapshot_version={evaluation.snapshot_version}")
    if application.status != "submitted":
        raise RuntimeError(f"application status={application.status}")
    if evaluation.snapshot_version != application.snapshot_version:
        raise RuntimeError("snapshot_version mismatch")
    if evaluation.snapshot_text != application.submitted_cv_text:
        raise RuntimeError("snapshot text mismatch")
    if evaluation.snapshot_content_hash != snapshot_content_hash(application.submitted_cv_text):
        raise RuntimeError("snapshot hash mismatch")
    if application.candidate_user_id != ids["candidate_id"]:
        raise RuntimeError("candidate ownership mismatch")
    if application.job_id != ids["job_id"]:
        raise RuntimeError("job ownership mismatch")
    log(
        "VERIFY pending "
        f"evaluation={evaluation.id} application={application.id} "
        f"snapshot_version={evaluation.snapshot_version}"
    )
    return evaluation, application


def verify_result(ids, counters):
    db.session.expire_all()
    evaluation = GetAiEvaluationQuery().execute(ids["evaluation_id"])
    application = db.session.get(Application, ids["application_id"])
    refresh_related_ids(ids)
    log(
        "RESULT "
        f"status={evaluation.status} application_status={application.status} "
        f"summary_len={len(evaluation.summary or '')} "
        f"error={evaluation.error_message!r}"
    )
    if evaluation.status != STATUS_COMPLETED:
        raise RuntimeError(f"evaluation status={evaluation.status}")
    if not (evaluation.summary or "").strip():
        raise RuntimeError("empty summary")
    if evaluation.application_id != ids["application_id"]:
        raise RuntimeError("application_id mismatch")
    if evaluation.snapshot_version != 1:
        raise RuntimeError("snapshot_version mismatch")
    if application.status != "submitted":
        raise RuntimeError(f"application was changed to {application.status}")
    if counters.get("tavily_personal"):
        raise RuntimeError("Tavily used personal data")
    if counters.get("banned_tools"):
        raise RuntimeError(f"banned tools invoked: {counters['banned_tools']}")

    event_types = [
        row[0]
        for row in select_in(
            "SELECT event_type FROM domain_events WHERE id IN :ids ORDER BY id",
            ids["event_ids"],
        )
    ]
    log(f"EVENTS {event_types}")
    missing_events = [name for name in EXPECTED_EVENTS if name not in event_types]
    if missing_events:
        raise RuntimeError(f"missing events {missing_events}")

    if not ids["chunk_ids"]:
        raise RuntimeError("no CV embedding chunks")
    dim_rows = select_in(
        "SELECT id, vector_dims(embedding) FROM cv_embedding_chunks WHERE id IN :ids",
        ids["chunk_ids"],
    )
    log(f"RAG chunks={dim_rows}")
    if any(dims != 768 for _chunk_id, dims in dim_rows):
        raise RuntimeError(f"unexpected vector dims {dim_rows}")
    if len(dim_rows) != 1:
        raise RuntimeError(f"expected one chunk, got {dim_rows}")
    summary = (evaluation.summary or "").strip()
    log("SUMMARY " + summary[:240].replace("\n", " "))
    return evaluation, application, event_types, dim_rows


def cleanup(ids):
    if not ids:
        return
    refresh_related_ids(ids)
    delete_in("DELETE FROM cv_embedding_chunks WHERE id IN :ids", ids.get("chunk_ids"))
    if ids.get("evaluation_id"):
        db.session.execute(
            text("DELETE FROM ai_evaluations WHERE id = :id"),
            {"id": ids["evaluation_id"]},
        )
    delete_in("DELETE FROM domain_events WHERE id IN :ids", ids.get("event_ids"))
    if ids.get("application_id"):
        db.session.execute(
            text("DELETE FROM applications WHERE id = :id"),
            {"id": ids["application_id"]},
        )
    if ids.get("cv_id"):
        db.session.execute(text("DELETE FROM cvs WHERE id = :id"), {"id": ids["cv_id"]})
    if ids.get("job_id"):
        db.session.execute(text("DELETE FROM jobs WHERE id = :id"), {"id": ids["job_id"]})
    user_ids = [value for value in (ids.get("recruiter_id"), ids.get("candidate_id")) if value]
    delete_in("DELETE FROM users WHERE id IN :ids", user_ids)
    db.session.commit()
    log(
        "CLEANUP deleted "
        f"users={user_ids} job={ids.get('job_id')} cv={ids.get('cv_id')} "
        f"application={ids.get('application_id')} evaluation={ids.get('evaluation_id')} "
        f"chunks={ids.get('chunk_ids')} events={ids.get('event_ids')}"
    )


def verify_cleanup(ids):
    leftover = {}
    leftover["users"] = select_in(
        "SELECT id FROM users WHERE id IN :ids",
        [value for value in (ids.get("recruiter_id"), ids.get("candidate_id")) if value],
    )
    leftover["jobs"] = collect_ids(
        text("SELECT id FROM jobs WHERE id = :id"),
        {"id": ids.get("job_id") or -1},
    ) if ids.get("job_id") else []
    leftover["cvs"] = collect_ids(
        text("SELECT id FROM cvs WHERE id = :id"),
        {"id": ids.get("cv_id") or -1},
    ) if ids.get("cv_id") else []
    leftover["applications"] = collect_ids(
        text("SELECT id FROM applications WHERE id = :id"),
        {"id": ids.get("application_id") or -1},
    ) if ids.get("application_id") else []
    leftover["evaluations"] = collect_ids(
        text("SELECT id FROM ai_evaluations WHERE id = :id"),
        {"id": ids.get("evaluation_id") or -1},
    ) if ids.get("evaluation_id") else []
    leftover["chunks"] = select_in(
        "SELECT id FROM cv_embedding_chunks WHERE id IN :ids",
        ids.get("chunk_ids"),
    )
    leftover["events"] = select_in(
        "SELECT id FROM domain_events WHERE id IN :ids",
        ids.get("event_ids"),
    )
    nonempty = {name: rows for name, rows in leftover.items() if rows}
    log(f"CLEANUP leftover={nonempty or 'none'}")
    if nonempty:
        raise RuntimeError(f"cleanup leftover {nonempty}")
    return True


def enforce_budgets(counters):
    chat = counters["http"].get("chat", 0)
    embeddings = counters["http"].get("embeddings", 0)
    tavily = counters["http"].get("tavily", 0)
    log(
        "COUNTS "
        f"http_chat={chat} http_embeddings={embeddings} http_tavily={tavily} "
        f"budget={counters['budget']} tools={counters['tools']} "
        f"agent_tool_calls={counters['agent_tool_calls']}"
    )
    if chat > 8 or embeddings > 4 or tavily > 2:
        raise RuntimeError("request budget exceeded")


def main():
    stamp = f"livee2e2.{time.time_ns()}"
    counters = {
        "preflight_ok": False,
        "process_one_calls": 0,
        "budget": {},
        "http": {},
        "tools": [],
        "agent_tool_calls": [],
        "tavily_queries": [],
        "tavily_personal": False,
        "banned_tools": [],
    }
    ids = {}
    overall = "FAIL"
    cleanup_ok = False
    errors = []
    require_explicit_isolated_target()
    app = create_app()
    with app.app_context():
        try:
            preflight(app, counters)
            create_fixtures(stamp, ids)
            verify_pending(ids)
            guarded = install_isolation_hooks(ids["evaluation_id"], counters)
            verify_pending(ids)
            log(f"EXECUTION start targeted process_one {ids['evaluation_id']}")
            GeminiEmbeddingModel.live_calls = 0
            TavilyInternetSearch.live_calls = 0
            guarded(evaluation_id=ids["evaluation_id"])
            if counters["process_one_calls"] != 1:
                raise RuntimeError(f"process_one_calls={counters['process_one_calls']}")
            enforce_budgets(counters)
            verify_result(ids, counters)
            overall = "PASS"
        except Exception as exc:
            errors.append(str(exc))
            log(f"STOPPED after first live attempt; not retrying: {exc}")
        finally:
            try:
                cleanup(ids)
                cleanup_ok = verify_cleanup(ids)
            except Exception as exc:
                errors.append(f"cleanup: {exc}")
                log(f"CLEANUP error {exc}")
            log(
                "FINAL "
                f"overall={overall} cleanup_ok={cleanup_ok} "
                f"evaluation_id={ids.get('evaluation_id')} "
                f"http={counters['http']} budget={counters['budget']} "
                f"tools={counters['tools']} agent_tool_calls={counters['agent_tool_calls']} "
                f"tavily_queries={counters['tavily_queries']} "
                f"errors={errors}"
            )
    if overall != "PASS" or not cleanup_ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
