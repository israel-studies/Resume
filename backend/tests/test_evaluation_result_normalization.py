"""
Verifies Deep Agent evaluation output unwrapping and schema mapping.
Uses local fakes and mocks only. Makes no live API or Supabase calls.
"""

from langchain_core.messages import AIMessage

from agent.evaluation_agent import DeepEvaluationAgent
from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.evaluations.gemini_chat_fallback_model import extract_chat_model
from backend.app.model.evaluations.evaluation_result_normalization_model import (
    extract_message_text,
    normalize_evaluation_result,
)
from backend.app.model.queries.get_current_ai_evaluation_model import GetCurrentAiEvaluationQuery


JOB = {
    "title": "Backend Engineer",
    "description": "Build the recruitment API.",
    "requirements": "Python and SQL experience.",
    "location": "Tel Aviv",
}

VALID_JSON = """{
  "score": 85,
  "summary": "Python Flask and SQL experience matches the job.",
  "strengths": ["Python", "Flask"],
  "gaps": ["Limited SQL depth"],
  "evidence": [{"source": "rag", "chunk_text": "Python Flask and SQL"}]
}"""


def _prepare_application(client, suffix="normalize"):
    recruiter = f"{suffix}-recruiter@example.com"
    candidate = f"{suffix}-candidate@example.com"
    client.post("/auth/register", json={"email": recruiter, "password": "secret-password"})
    client.post(
        "/auth/login",
        json={
            "email": recruiter,
            "password": "secret-password",
            "mode": MODE_RECRUITER,
            "remember_me": False,
        },
    )
    job_id = client.post("/recruiter/jobs", json=JOB).get_json()["id"]
    client.post("/auth/logout")
    client.post("/auth/register", json={"email": candidate, "password": "secret-password"})
    client.post(
        "/auth/login",
        json={
            "email": candidate,
            "password": "secret-password",
            "mode": MODE_CANDIDATE,
            "remember_me": False,
        },
    )
    client.put("/candidate/cv", json={"text": "Python developer for normalization test"})
    return client.post(f"/candidate/jobs/{job_id}/applications").get_json()["id"]


def _stub_agent_content(monkeypatch, content):
    monkeypatch.setattr(
        "agent.evaluation_agent.index_application_snapshot",
        lambda *args, **kwargs: None,
    )
    monkeypatch.setattr(
        "agent.evaluation_agent.build_gemini_chat_model",
        lambda model_spec=None: object(),
    )

    class FakeGraph:
        def invoke(self, payload, config=None):
            return {"messages": [AIMessage(content=content)]}

    monkeypatch.setattr("deepagents.create_deep_agent", lambda **kwargs: FakeGraph())


def test_extract_message_text_from_plain_string():
    assert extract_message_text("  Advisory only.  ") == "Advisory only."


def test_extract_message_text_from_content_blocks():
    content = [
        {"type": "text", "text": "First sentence."},
        {"type": "text", "text": "Second sentence."},
    ]
    assert extract_message_text(content) == "First sentence.\nSecond sentence."


def test_plain_text_is_stored_as_summary_without_invented_score():
    result = normalize_evaluation_result("Advisory summary only", "studio-chat")
    assert result["score"] is None
    assert result["summary"] == "Advisory summary only"
    assert result["strengths"] == []
    assert result["gaps"] == []
    assert extract_chat_model(result["evidence"]) == "studio-chat"
    assert result["chat_model"] == "studio-chat"


def test_content_blocks_are_not_stored_as_python_repr():
    content = [{"type": "text", "text": "Advisory summary only"}]
    result = normalize_evaluation_result(content, "studio-chat")
    assert result["summary"] == "Advisory summary only"
    assert "type" not in result["summary"]
    assert result["score"] is None


def test_fenced_json_in_content_blocks_maps_to_schema():
    content = [{"type": "text", "text": f"```json\n{VALID_JSON}\n```"}]
    result = normalize_evaluation_result(content, "studio-chat")
    assert result["score"] == 85.0
    assert result["summary"] == "Python Flask and SQL experience matches the job."
    assert result["strengths"] == ["Python", "Flask"]
    assert result["gaps"] == ["Limited SQL depth"]
    assert result["evidence"][0]["chunk_text"] == "Python Flask and SQL"
    assert extract_chat_model(result["evidence"]) == "studio-chat"


def test_valid_structured_json_string_maps_to_schema():
    result = normalize_evaluation_result(VALID_JSON, "studio-chat")
    assert result["score"] == 85.0
    assert "Python Flask" in result["summary"]
    assert result["strengths"] == ["Python", "Flask"]
    assert result["gaps"] == ["Limited SQL depth"]
    assert extract_chat_model(result["evidence"]) == "studio-chat"


def test_malformed_output_does_not_invent_score_or_evidence():
    raw = "```json\n{score: 85, summary: broken\n```"
    result = normalize_evaluation_result(
        [{"type": "text", "text": raw}],
        "studio-chat",
    )
    assert result["score"] is None
    assert result["strengths"] == []
    assert result["gaps"] == []
    assert result["summary"] == raw
    assert result["evidence"] == [
        {"source": "system", "chat_model": "studio-chat"}
    ]


def test_invalid_score_is_omitted_without_inventing_a_value():
    payload = '{"score": "high", "summary": "Fits the role.", "strengths": ["Python"]}'
    result = normalize_evaluation_result(payload, "studio-chat")
    assert result["score"] is None
    assert result["summary"] == "Fits the role."
    assert result["strengths"] == ["Python"]


def test_boolean_score_is_not_coerced():
    result = normalize_evaluation_result(
        '{"score": false, "summary": "Incomplete snapshot."}',
        "studio-chat",
    )
    assert result["score"] is None
    assert result["summary"] == "Incomplete snapshot."


def test_deep_agent_persists_normalized_structured_output(client, app, monkeypatch):
    application_id = _prepare_application(client, "structured")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    _stub_agent_content(
        monkeypatch,
        [{"type": "text", "text": f"```json\n{VALID_JSON}\n```"}],
    )
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = ""
    result = DeepEvaluationAgent().evaluate(evaluation)
    assert result["score"] == 85.0
    assert result["summary"] == "Python Flask and SQL experience matches the job."
    assert result["strengths"] == ["Python", "Flask"]
    assert result["gaps"] == ["Limited SQL depth"]
    assert extract_chat_model(result["evidence"]) == "gemini-3.8-flash"


def test_deep_agent_keeps_plain_text_safe_when_json_is_absent(
    client, app, monkeypatch
):
    application_id = _prepare_application(client, "plain")
    evaluation = GetCurrentAiEvaluationQuery().execute(application_id)
    _stub_agent_content(monkeypatch, "Advisory summary only")
    app.config["GEMINI_CHAT_MODEL"] = "gemini-3.8-flash"
    app.config["GEMINI_CHAT_FALLBACK_MODELS"] = ""
    result = DeepEvaluationAgent().evaluate(evaluation)
    assert result["score"] is None
    assert result["summary"] == "Advisory summary only"
    assert result["strengths"] == []
    assert result["gaps"] == []
    assert extract_chat_model(result["evidence"]) == "gemini-3.8-flash"
