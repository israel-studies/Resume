"""
Verifies optional GitHub consent is explicit and frozen on the application snapshot.
"""

from backend.app.auth.modes import MODE_CANDIDATE, MODE_RECRUITER
from backend.app.models.ai_evaluation import AiEvaluation
from backend.app.models.application import Application
from backend.app.models.cv import CV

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
