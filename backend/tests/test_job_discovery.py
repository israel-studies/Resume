"""
Verifies F-003 Candidate discovery of open Jobs: list, search, and details.
"""

from backend.app.model.auth.session_modes_model import MODE_CANDIDATE, MODE_RECRUITER


def _register(client, email, password="secret-password"):
    return client.post("/auth/register", json={"email": email, "password": password})


def _login(client, email, mode, password="secret-password"):
    return client.post(
        "/auth/login",
        json={
            "email": email,
            "password": password,
            "mode": mode,
            "remember_me": False,
        },
    )


def _job_payload(**overrides):
    payload = {
        "title": "Backend Engineer",
        "description": "Build the recruitment API.",
        "requirements": "Python and SQL experience.",
        "location": "Tel Aviv",
    }
    payload.update(overrides)
    return payload


def _recruiter_creates_job(client, email="recruiter@example.com", **overrides):
    _register(client, email)
    _login(client, email, MODE_RECRUITER)
    created = client.post("/recruiter/jobs", json=_job_payload(**overrides))
    assert created.status_code == 201
    job = created.get_json()
    client.post("/auth/logout")
    return job


def _candidate_session(client, email="candidate@example.com"):
    _register(client, email)
    _login(client, email, MODE_CANDIDATE)


def test_unauthenticated_candidate_jobs_are_rejected(client):
    assert client.get("/candidate/jobs").status_code == 401
    assert client.get("/candidate/jobs/1").status_code == 401


def test_recruiter_cannot_access_candidate_jobs(client):
    job = _recruiter_creates_job(client)
    _register(client, "recruiter-mode@example.com")
    _login(client, "recruiter-mode@example.com", MODE_RECRUITER)

    listed = client.get("/candidate/jobs")
    detail = client.get(f"/candidate/jobs/{job['id']}")

    assert listed.status_code == 403
    assert listed.get_json()["error"] == "forbidden"
    assert detail.status_code == 403
    assert detail.get_json()["error"] == "forbidden"


def test_candidate_lists_open_jobs(client):
    open_job = _recruiter_creates_job(client, title="Open Backend")
    closed = _recruiter_creates_job(
        client, email="closer@example.com", title="Closed Frontend"
    )
    _login(client, "closer@example.com", MODE_RECRUITER)
    assert client.post(f"/recruiter/jobs/{closed['id']}/close").status_code == 200
    client.post("/auth/logout")
    _candidate_session(client)

    response = client.get("/candidate/jobs")

    assert response.status_code == 200
    jobs = response.get_json()
    titles = {job["title"] for job in jobs}
    assert "Open Backend" in titles
    assert "Closed Frontend" not in titles
    listed = next(job for job in jobs if job["id"] == open_job["id"])
    assert listed["status"] == "open"
    assert listed["location"] == "Tel Aviv"
    assert "owner_user_id" not in listed
    assert listed["description"] == "Build the recruitment API."
    assert listed["requirements"] == "Python and SQL experience."


def test_candidate_search_matches_title_case_insensitively(client):
    _recruiter_creates_job(
        client,
        title="Python Developer",
        description="Write backend services.",
        requirements="Flask experience.",
        location="Haifa",
    )
    _recruiter_creates_job(
        client,
        email="other@example.com",
        title="Office Manager",
        description="Coordinate the office.",
        requirements="Organization skills.",
        location="Jerusalem",
    )
    _candidate_session(client)

    response = client.get("/candidate/jobs", query_string={"q": "python"})

    assert response.status_code == 200
    titles = [job["title"] for job in response.get_json()]
    assert titles == ["Python Developer"]


def test_candidate_search_matches_location(client):
    _recruiter_creates_job(
        client,
        title="Support Lead",
        description="Help customers.",
        requirements="Communication skills.",
        location="Remote",
    )
    _recruiter_creates_job(
        client,
        email="other@example.com",
        title="Support Lead IL",
        description="Help local customers.",
        requirements="Hebrew and English.",
        location="Tel Aviv",
    )
    _candidate_session(client)

    response = client.get("/candidate/jobs", query_string={"q": "remote"})

    assert response.status_code == 200
    titles = [job["title"] for job in response.get_json()]
    assert titles == ["Support Lead"]


def test_candidate_search_matches_description_and_requirements(client):
    _recruiter_creates_job(
        client,
        title="Platform Engineer",
        description="Own Kubernetes clusters.",
        requirements="Docker experience.",
    )
    _recruiter_creates_job(
        client,
        email="other@example.com",
        title="Sales Associate",
        description="Meet clients.",
        requirements="CRM experience.",
    )
    _candidate_session(client)

    by_description = client.get("/candidate/jobs", query_string={"q": "kubernetes"})
    by_requirements = client.get("/candidate/jobs", query_string={"q": "docker"})

    assert [job["title"] for job in by_description.get_json()] == ["Platform Engineer"]
    assert [job["title"] for job in by_requirements.get_json()] == ["Platform Engineer"]


def test_empty_and_whitespace_query_return_open_jobs(client):
    _recruiter_creates_job(client, title="First open")
    closed = _recruiter_creates_job(
        client, email="closer@example.com", title="Should hide"
    )
    _login(client, "closer@example.com", MODE_RECRUITER)
    client.post(f"/recruiter/jobs/{closed['id']}/close")
    client.post("/auth/logout")
    _candidate_session(client)

    empty = client.get("/candidate/jobs")
    whitespace = client.get("/candidate/jobs", query_string={"q": "   "})

    assert empty.status_code == 200
    assert whitespace.status_code == 200
    assert {job["title"] for job in empty.get_json()} == {"First open"}
    assert {job["title"] for job in whitespace.get_json()} == {"First open"}


def test_candidate_views_open_job_details(client):
    job = _recruiter_creates_job(
        client,
        title="QA Engineer",
        description="Test the recruitment flows.",
        requirements="Attention to detail.",
        location="Jerusalem",
    )
    _candidate_session(client)

    response = client.get(f"/candidate/jobs/{job['id']}")

    assert response.status_code == 200
    body = response.get_json()
    assert body["id"] == job["id"]
    assert body["title"] == "QA Engineer"
    assert body["location"] == "Jerusalem"
    assert body["description"] == "Test the recruitment flows."
    assert body["requirements"] == "Attention to detail."
    assert body["status"] == "open"
    assert "owner_user_id" not in body


def test_missing_job_is_not_found_for_candidate(client):
    _candidate_session(client)

    response = client.get("/candidate/jobs/9999")

    assert response.status_code == 404
    assert response.get_json()["error"] == "job not found"


def test_closed_job_is_unavailable_to_candidate(client):
    job = _recruiter_creates_job(client, title="Closed Role")
    _login(client, "recruiter@example.com", MODE_RECRUITER)
    assert client.post(f"/recruiter/jobs/{job['id']}/close").status_code == 200
    client.post("/auth/logout")
    _candidate_session(client)

    listed = client.get("/candidate/jobs")
    detail = client.get(f"/candidate/jobs/{job['id']}")
    matching = client.get("/candidate/jobs", query_string={"q": "Closed"})

    assert listed.status_code == 200
    assert listed.get_json() == []
    assert matching.get_json() == []
    assert detail.status_code == 404
    assert detail.get_json()["error"] == "job not found"


def test_candidate_cannot_manage_jobs_through_discovery_endpoints(client):
    job = _recruiter_creates_job(client)
    _candidate_session(client)

    assert client.post("/candidate/jobs", json=_job_payload()).status_code == 405
    assert client.patch(f"/candidate/jobs/{job['id']}", json=_job_payload()).status_code == 405
    assert client.post("/recruiter/jobs", json=_job_payload()).status_code == 403
    assert client.post(f"/recruiter/jobs/{job['id']}/close").status_code == 403
