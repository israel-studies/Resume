"""
Verifies optional GitHub consent is explicit and frozen on the application snapshot.
"""

from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.model.entities.ai_evaluation_model import AiEvaluation
from backend.app.model.entities.application_model import Application
from backend.app.model.entities.cv_model import CV

JOB = {
    "title": "Backend Engineer",
    "description": "Build the recruitment API.",
    "requirements": "Python and SQL experience.",
    "location": "Tel Aviv",
}


def _register(client, email):
    return client.post(
        "/auth/register",
        json={"email": email, "password": "secret-password"},
    )


def _login(client, email, mode):
    return client.post(
        "/auth/login",
        json={
            "email": email,
            "password": "secret-password",
            "mode": mode,
            "remember_me": False,
        },
    )


def _candidate(client, email="candidate@example.com"):
    _register(client, email)
    return _login(client, email, MODE_CANDIDATE)


def _open_job(client):
    _register(client, "recruiter@example.com")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    created = client.post("/recruiter/jobs", json=JOB)
    client.post("/auth/logout")
    return created.get_json()["id"]


def test_cv_save_defaults_consent_off_and_submission_still_works(client, app):
    job_id = _open_job(client)
    _candidate(client)
    saved = client.put(
        "/candidate/cv",
        json={"text": "Python developer\nhttps://github.com/octocat"},
    )
    assert saved.status_code == 201
    assert saved.get_json()["github_analysis_consent"] is False

    submitted = client.post(f"/candidate/jobs/{job_id}/applications")
    assert submitted.status_code == 201
    body = submitted.get_json()
    assert body["github_analysis_consent"] is False
    assert body["github_profile_url"] is None
    with app.app_context():
        evaluation = AiEvaluation.query.one()
        assert evaluation.github_analysis_consent is False
        assert evaluation.github_profile_url is None
        assert Application.query.one().status == "submitted"


def test_explicit_consent_and_one_profile_are_snapshotted(client, app):
    job_id = _open_job(client)
    _candidate(client)
    saved = client.put(
        "/candidate/cv",
        json={
            "text": "Python developer\nhttps://github.com/octocat",
            "github_analysis_consent": True,
        },
    )
    assert saved.get_json()["github_analysis_consent"] is True
    submitted = client.post(f"/candidate/jobs/{job_id}/applications")
    body = submitted.get_json()
    assert body["github_analysis_consent"] is True
    assert body["github_profile_url"] == "https://github.com/octocat"
    with app.app_context():
        evaluation = AiEvaluation.query.one()
        assert evaluation.github_profile_url == "https://github.com/octocat"
        assert evaluation.github_analysis_consent is True


def test_ambiguous_github_links_are_not_approved(client, app):
    job_id = _open_job(client)
    _candidate(client)
    client.put(
        "/candidate/cv",
        json={
            "text": "https://github.com/octocat\nhttps://github.com/hubot",
            "github_analysis_consent": True,
        },
    )
    submitted = client.post(f"/candidate/jobs/{job_id}/applications")
    assert submitted.get_json()["github_analysis_consent"] is True
    assert submitted.get_json()["github_profile_url"] is None


def test_profile_replacement_does_not_change_application_github_snapshot(client, app):
    job_id = _open_job(client)
    _candidate(client)
    client.put(
        "/candidate/cv",
        json={
            "text": "https://github.com/octocat",
            "github_analysis_consent": True,
        },
    )
    client.post(f"/candidate/jobs/{job_id}/applications")
    replaced = client.put(
        "/candidate/cv",
        json={"text": "https://github.com/hubot", "github_analysis_consent": False},
    )
    assert replaced.status_code == 200
    current = client.get(f"/candidate/jobs/{job_id}/application")
    assert current.get_json()["github_profile_url"] == "https://github.com/octocat"
    assert current.get_json()["github_analysis_consent"] is True
    with app.app_context():
        assert CV.query.one().github_analysis_consent is False
        assert Application.query.one().github_profile_url == "https://github.com/octocat"


def test_snapshot_update_freezes_the_new_consent_version(client, app):
    job_id = _open_job(client)
    _candidate(client)
    client.put("/candidate/cv", json={"text": "First CV without GitHub"})
    client.post(f"/candidate/jobs/{job_id}/applications")
    client.put(
        "/candidate/cv",
        json={
            "text": "Updated CV\nhttps://github.com/octocat",
            "github_analysis_consent": True,
        },
    )
    updated = client.post(f"/candidate/jobs/{job_id}/application/cv")
    assert updated.get_json()["github_profile_url"] == "https://github.com/octocat"
    with app.app_context():
        application = Application.query.one()
        assert application.snapshot_version == 2
        rows = (
            AiEvaluation.query.filter_by(application_id=application.id)
            .order_by(AiEvaluation.snapshot_version)
            .all()
        )
        assert rows[0].github_profile_url is None
        assert rows[0].github_analysis_consent is False
        assert rows[1].github_profile_url == "https://github.com/octocat"
        assert rows[1].snapshot_text.startswith("Updated CV")


def _enable_consent(client, consent):
    return client.put(
        "/candidate/cv/github-consent",
        json={"github_analysis_consent": consent},
    )


def _github_tool_names(evaluation):
    from agent.tools.github_mcp import github_tools_for_evaluation

    return [getattr(tool, "__name__", "") for tool in github_tools_for_evaluation(evaluation)]


def test_denied_consent_stays_unauthorized_when_the_cv_contains_a_github_url(client, app):
    job_id = _open_job(client)
    _candidate(client, "denied@example.com")
    client.put(
        "/candidate/cv",
        json={"text": "Python developer\nhttps://github.com/octocat"},
    )
    submitted = client.post(f"/candidate/jobs/{job_id}/applications")
    body = submitted.get_json()
    assert body["github_analysis_consent"] is False
    assert body["github_profile_url"] is None
    with app.app_context():
        evaluation = AiEvaluation.query.one()
        assert evaluation.github_analysis_consent is False
        assert evaluation.github_profile_url is None
        assert _github_tool_names(evaluation) == []


def test_consent_granted_without_a_github_url_is_preserved_and_skips_analysis(client, app):
    job_id = _open_job(client)
    _candidate(client, "nourl@example.com")
    client.put("/candidate/cv", json={"text": "Python developer without a profile link"})
    enabled = client.put(
        "/candidate/cv/github-consent",
        json={
            "github_analysis_consent": True,
            "github_profile_url": "https://github.com/octocat",
        },
    )
    assert enabled.status_code == 200
    assert enabled.get_json()["github_analysis_consent"] is True
    submitted = client.post(f"/candidate/jobs/{job_id}/applications")
    body = submitted.get_json()
    assert body["github_analysis_consent"] is True
    assert body["github_profile_url"] is None
    with app.app_context():
        application = Application.query.one()
        evaluation = AiEvaluation.query.one()
        assert application.github_analysis_consent is True
        assert application.github_profile_url is None
        assert evaluation.github_analysis_consent is True
        assert evaluation.github_profile_url is None
        assert _github_tool_names(evaluation) == []


def test_consent_enabled_after_upload_snapshots_the_cv_github_url(client, app):
    job_id = _open_job(client)
    _candidate(client, "after-upload@example.com")
    uploaded = client.put(
        "/candidate/cv",
        json={"text": "Python developer\nhttps://github.com/octocat"},
    )
    assert uploaded.get_json()["github_analysis_consent"] is False
    enabled = _enable_consent(client, True)
    assert enabled.status_code == 200
    assert enabled.get_json()["github_analysis_consent"] is True
    submitted = client.post(f"/candidate/jobs/{job_id}/applications")
    body = submitted.get_json()
    assert body["github_analysis_consent"] is True
    assert body["github_profile_url"] == "https://github.com/octocat"
    with app.app_context():
        evaluation = AiEvaluation.query.one()
        assert evaluation.github_analysis_consent is True
        assert evaluation.github_profile_url == "https://github.com/octocat"
        assert _github_tool_names(evaluation) == [
            "get_github_portfolio",
            "inspect_github_repository",
        ]
    revoked = _enable_consent(client, False)
    assert revoked.get_json()["github_analysis_consent"] is False
    current = client.get(f"/candidate/jobs/{job_id}/application")
    assert current.get_json()["github_analysis_consent"] is True
    assert current.get_json()["github_profile_url"] == "https://github.com/octocat"


def test_github_consent_update_requires_a_current_cv(client):
    _candidate(client, "empty@example.com")
    response = _enable_consent(client, True)
    assert response.status_code == 404
    assert response.get_json()["error"] == "cv not found"


def test_recruiter_cannot_set_candidate_github_consent(client):
    _register(client, "recruiter-only@example.com")
    _login(client, "recruiter-only@example.com", MODE_RECRUITER)
    assert _enable_consent(client, True).status_code == 403


def test_unauthenticated_github_consent_update_is_rejected(client):
    assert _enable_consent(client, True).status_code == 401
