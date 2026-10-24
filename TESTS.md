# AI Recruitment System -- Test Specification

**Status:** Scenarios plus a verified automated run on 2026-10-25
**Related Documents:** `SPEC.md`, `ARCHITECTURE.md`, `FEATURES.md`

Automated tests and a live end-to-end walkthrough are different evidence.
The pytest result below does not mean E2E-001 was executed in a browser,
and it does not mean live Gemini, Tavily, GitHub, Supabase, or the
worker process were started.

---

## 1. Purpose

This document defines the testing strategy and the main test scenarios
for the AI Recruitment System.

The purpose of testing is to verify that:

- Functional requirements are implemented correctly.
- Each feature satisfies its acceptance criteria.
- Authentication and session-mode authorization are enforced.
- Application data is stored correctly.
- Important domain events are persisted.
- The AI Agent operates independently from the Flask request lifecycle.
- RAG and vector retrieval work as expected.
- AI evaluations are stored and available to a Recruiter session.
- Failures in AI or external services do not corrupt core application data.

Tests should be developed incrementally together with the corresponding
features.

### Verified automated run

On 2026-10-25, from the repository root:

```text
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

Result: **316 passed, 25 warnings** in about 195 seconds. The warnings
are SQLAlchemy `LegacyAPIWarning` for `Query.get()`. There were no
failures.

The suite uses the SQLite memory fixture in `backend/tests/conftest.py`
and AI fakes. It does not connect to Supabase, call live Gemini,
Tavily, or GitHub, start `python -m agent.worker`, or run migrations.

There is no frontend test script in `frontend/package.json`.
`npm run build` was not re-run for this documentation update.

`scripts/live_isolated_e2e_evaluation.py` was not run. Its guard tests
in `backend/tests/test_live_isolated_e2e_guard.py` are part of the 316.
The script refuses to use the configured Supabase URL.

---

## 2. Testing Strategy

The project uses multiple levels of testing.

### 2.1 Unit Tests

Unit tests verify individual pieces of application logic in isolation.

Examples:

- Business rules.
- Command validation.
- Query behavior.
- CV validation.
- Application status rules.
- Authorization logic.

### 2.2 Integration Tests

Integration tests verify that multiple components work correctly together.

Examples:

- Flask endpoint with database persistence.
- Application submission with domain event creation.
- AI evaluation with database persistence.
- Vector retrieval with the AI Agent.
- MCP Tool integration.

### 2.3 API Tests

API tests verify Flask endpoint behavior.

They verify:

- Valid requests.
- Invalid requests.
- Authentication.
- Authorization.
- Response status.
- Response data.

### 2.4 End-to-End Tests

End-to-End tests verify complete user workflows across multiple components.

The main End-to-End workflow is:

```text
User logs in as Recruiter
        ↓
Recruiter creates a Job
        ↓
Same user logs out and logs in as Candidate
        ↓
Candidate finds the Job
        ↓
Candidate uploads a CV
        ↓
Candidate applies
        ↓
Deep Agent evaluates the Application using RAG, internet search, and MCP Tools
        ↓
User logs out and logs in as Recruiter
        ↓
Recruiter reviews the Candidate and AI Evaluation
        ↓
Recruiter accepts or rejects the Application
        ↓
User logs in as Candidate and sees the updated status
```

---

## 3. Test Development Approach

Where practical, automated tests should be written before the corresponding
feature implementation.

The preferred development cycle is:

```text
Define expected behavior
        ↓
Write test
        ↓
Run test and verify that it fails
        ↓
Implement required behavior
        ↓
Run test again
        ↓
Test passes
        ↓
Refactor if necessary
```

A completed feature should not break tests belonging to previously completed
features.

---

## 4. Test Environment

Backend automated tests will use `pytest`.

Tests should:

- Use isolated test data.
- Avoid dependency on production data.
- Be repeatable.
- Clean up or isolate created data.
- Mock external services when testing internal application logic.

External AI providers, internet-search services, and MCP services may be
mocked during unit and application integration testing.

Dedicated integration tests may use real external services when necessary.

The normal pytest suite must not depend on a live cloud database connection.

---

# 5. Feature Test Scenarios

---

## F-001 -- Authentication and Login Modes

### T-001 -- Shared Registration Creates One User

**Given:** Valid registration information is provided.

**When:** A user registers.

**Then:** One normal User account is created with email and password.
The account does not have a permanent Candidate or Recruiter role.
The password must be at least 8 characters. A shorter password is
rejected and no User is created.

---

### T-002 -- Same Credentials Login as Candidate

**Given:** A registered User exists.

**When:** The user logs in with valid credentials and Candidate mode.

**Then:** An authenticated Candidate session is created and the Candidate
experience is available.

---

### T-003 -- Same Credentials Login as Recruiter

**Given:** The same registered User exists.

**When:** The user logs in with the same credentials and Recruiter mode.

**Then:** An authenticated Recruiter session is created and the Recruiter
experience is available.

---

### T-004 -- Candidate Is First-Time Default Mode

**Given:** The login screen is opened for the first time on a browser.

**When:** No previous login-mode preference exists.

**Then:** Candidate is the selected default mode, and Recruiter remains
clearly available.

---

### T-005 -- Last Selected Mode Is Remembered as UX Preference

**Given:** The user previously logged in as Recruiter on this browser.

**When:** The login screen is opened again.

**Then:** Recruiter is preselected as a client-side UX preference only.
The preference does not grant authorization.

---

### T-006 -- Remember Me Is Separate From Last-Mode Preference

**Given:** The login screen exposes both Remember Me and last-mode memory.

**When:** Either option is used.

**Then:** Remember Me and last selected login mode remain separate
concepts and are not treated as the same setting.

---

### T-007 -- Selected Mode Becomes Server-Side Session Context

**Given:** A registered User submits valid credentials and a selected mode.

**When:** Authentication succeeds.

**Then:** The backend session stores `user_id` and `mode`.
Authorization uses that server-side session, not the frontend selector.

---

### T-008 -- Candidate Session Cannot Access Recruiter Operations

**Given:** An authenticated Candidate session.

**When:** The user attempts a Recruiter-only backend operation.

**Then:** Access is denied.

---

### T-009 -- Recruiter Session Cannot Access Candidate-Only Operations

**Given:** An authenticated Recruiter session.

**When:** The user attempts a Candidate-only private operation that is
not allowed in Recruiter mode.

**Then:** Access is denied.

---

### T-010 -- Frontend Manipulation Cannot Bypass Authorization

**Given:** An authenticated Candidate session.

**When:** Frontend mode values or HTTP requests are manipulated to appear
as Recruiter.

**Then:** Recruiter-only backend operations remain forbidden.

---

### T-011 -- Logout Invalidates The Session

**Given:** An authenticated session exists.

**When:** The user logs out.

**Then:** The authenticated session is invalidated and protected
functionality is inaccessible.

---

### T-012 -- Changing Mode Requires Logout And New Login

**Given:** The user is logged in as Candidate.

**When:** The user wants to use Recruiter mode.

**Then:** The user must log out, return to login, select Recruiter, and
log in again. No in-app mode switch exists.

---

### T-013 -- Different Experiences After Login

**Given:** The same User can log in in either mode.

**When:** The user logs in as Candidate or as Recruiter.

**Then:** Each mode leads to a different interface or dashboard and
exposes the functionality belonging to that mode.

---

### T-014 -- Invalid Login

**Given:** Invalid credentials are provided.

**When:** A login attempt is submitted.

**Then:** Authentication is rejected and protected functionality remains
inaccessible.

---

## F-002 -- Job Management

### T-015 -- Create Valid Job

**Given:** An authenticated Recruiter session.

**When:** The recruiter submits valid job information.

**Then:** The Job is created and stored with title, description,
requirements, location, owner, and open status.

---

### T-016 -- Unauthorized Job Creation

**Given:** An authenticated Candidate session.

**When:** The user attempts to create a Job.

**Then:** The operation is rejected.

---

### T-017 -- Missing Required Job Information

**Given:** An authenticated Recruiter session.

**When:** Required job information is missing.

**Then:** The Job is not created.

---

### T-018 -- Unauthenticated Job Access

**Given:** No authenticated session exists.

**When:** A job-management request is submitted.

**Then:** The operation is rejected.

---

### T-019 -- Recruiter Lists Own Jobs

**Given:** An authenticated Recruiter session owns one or more Jobs.

**When:** The recruiter requests their job list.

**Then:** Those Jobs are returned.

---

### T-020 -- Recruiter Sees Only Own Jobs

**Given:** Jobs exist for more than one User.

**When:** A Recruiter session lists jobs.

**Then:** Only jobs owned by that session user are returned.

---

### T-021 -- Recruiter Views Own Job

**Given:** An authenticated Recruiter session owns a Job.

**When:** The recruiter opens that Job.

**Then:** The Job details are returned, including location and
requirements.

---

### T-022 -- Recruiter Cannot Manage Another User's Job

**Given:** A Job owned by a different User exists.

**When:** A Recruiter session attempts to view, edit, close, or reopen
that Job.

**Then:** Access is denied without revealing the Job.

---

### T-023 -- Recruiter Edits Own Job

**Given:** An authenticated Recruiter session owns a Job.

**When:** The recruiter submits valid updated job information.

**Then:** The Job is updated and a JobUpdated event is stored.

---

### T-024 -- Recruiter Closes Own Job

**Given:** An authenticated Recruiter session owns an open Job.

**When:** The recruiter closes the Job.

**Then:** The Job status becomes closed and a JobClosed event is stored.

---

### T-025 -- Recruiter Reopens Own Job

**Given:** An authenticated Recruiter session owns a closed Job.

**When:** The recruiter reopens the Job.

**Then:** The Job status becomes open and a JobReopened event is stored.

---

## F-003 -- Job Discovery

### T-026 -- View Available Jobs

**Given:** Open Jobs exist.

**When:** A Candidate session requests available Jobs.

**Then:** Open Jobs are displayed.

---

### T-027 -- Search Jobs

**Given:** Multiple Jobs exist.

**When:** A Candidate session searches for Jobs.

**Then:** Matching Jobs are returned.

---

### T-028 -- View Job Details

**Given:** A Job exists.

**When:** A Candidate session opens the Job.

**Then:** The Job description and requirements are displayed.

---

### T-029 -- Closed Job Cannot Receive Applications

**Given:** A Job is closed.

**When:** A Candidate session attempts to apply.

**Then:** The application is rejected.

Phase 5 discovery hides a closed Job from Candidate search and returns
404 from Candidate job details. Rejecting an application to a closed
Job is F-005 T-036, and that rejection is implemented.

---

## F-004 -- CV Management

### T-030 -- Upload Valid CV

**Given:** An authenticated Candidate session and a valid PDF CV.

**When:** The CV is uploaded.

**Then:** The CV is stored and readable text can be extracted.

---

### T-031 -- Unsupported CV Format

**Given:** A file that is not PDF or DOCX is provided.

**When:** An upload is attempted.

**Then:** The file is rejected.

---

### T-032 -- Unreadable PDF

**Given:** A PDF from which text cannot be extracted.

**When:** The file is processed.

**Then:** The user is informed that the document cannot be processed.

---

### T-033 -- Missing CV

**Given:** A CV is required for an application.

**When:** No CV is provided.

**Then:** The application is not accepted.

Phase 7 implements T-033: apply without a current CV is rejected with
400 `cv not found` and no Application row is created.

---

## F-005 -- Job Application

### T-034 -- Successful Application

**Given:** An authenticated Candidate session, an open Job, and a valid CV.

**When:** The Candidate applies.

**Then:** The Application is stored and an `ApplicationSubmitted` event
is recorded.

---

### T-035 -- Apply to Nonexistent Job

**Given:** The selected Job does not exist.

**When:** An application is submitted.

**Then:** The operation is rejected.

---

### T-036 -- Apply to Closed Job

**Given:** The selected Job is closed.

**When:** An application is submitted.

**Then:** The operation is rejected.

---

### T-037 -- Application Ownership

**Given:** An Application belongs to one User.

**When:** Another authenticated Candidate session requests that
Application.

**Then:** Access is denied. The API returns 404 so existence is not
leaked.

Additional Phase 7 coverage (no new official IDs): unique
Candidate+Job, snapshot isolation from profile CV replace, explicit
snapshot update, and a submitted Application that cannot update its CV
after the Job is closed.

---

## F-006 -- Candidate Application Tracking

### T-038 -- View Own Applications

**Given:** An authenticated Candidate session with submitted Applications.

**When:** The user requests their Applications.

**Then:** Only that user's Applications are returned.

---

### T-039 -- Application Privacy

**Given:** Multiple Users have Applications.

**When:** One Candidate session requests Application data.

**Then:** Other users' Applications are not returned.

---

### T-040 -- Updated Application Status

**Given:** A Recruiter session has updated an Application status.

**When:** The owning Candidate session views the Application.

**Then:** The updated status is displayed.

Phase 8 covers the Candidate-visible part of T-040: the list returns
the stored status. Recruiter accept and reject writes belong to F-009
and are implemented there. Phase 8
also covers withdraw, re-submit on the same row, ownership, closed-Job
history, and missing-CV / closed-Job re-submit rejection (no new
official IDs).

---

## F-007 -- Recruiter Applicant Management

### T-041 -- View Applicants for Job

**Given:** An authenticated Recruiter session and a Job with applicants.

**When:** The Recruiter opens the applicants view.

**Then:** Applicants for that Job are displayed, including withdrawn
rows as history. The list includes Candidate email and status, not CV
text or a storage path.

---

### T-042 -- View Applicant Details

**Given:** An authenticated Recruiter session.

**When:** The Recruiter opens an applicant.

**Then:** Candidate email and the Application CV snapshot are available
when status is not withdrawn. Withdrawn details keep historical
metadata and omit CV text, file access, signed URL, and storage path.
A file snapshot uses a dedicated authorized endpoint and a short-lived
signed URL. After resubmit, access uses the new snapshot. Accepted or
rejected Applications, if present, remain readable.

---

### T-043 -- Unauthorized Applicant Access

**Given:** An authenticated Candidate session.

**When:** The user attempts to access Recruiter applicant information.

**Then:** Access is denied. Candidate mode receives 403. Other
Recruiters receive 404 for Jobs or Applications they do not own.

---

## F-008 -- AI Candidate Evaluation

T-044 to T-048 are covered by the automated suite with fakes. The
Recruiter-facing display is task T097 and is listed under F-009.
Automated tests must not call live Gemini or Tavily.

| Scenario | Automated evidence | Limit |
| --- | --- | --- |
| T-044 | `test_ai_worker.py` completes one pending evaluation with fakes and leaves the Application `submitted`. `test_chat_fallback.py` asserts an `AIEvaluationCompleted` event. | Not a live model call. |
| T-045 | `test_rag_retrieval.py` chunks long CV text and retrieves by snapshot version. | In-memory vector store. |
| T-046 | Failed, timeout, budget, and tool-rejection worker tests leave the Application and its data in place and record the evaluation as failed. | Fakes. |
| T-047 | `test_ai_foundation.py` completes an evaluation without changing Application status. F-009 tests show a Recruiter can disagree with the score. | |
| T-048 | Flask routes enqueue work. The worker entrypoint is `python -m agent.worker`. | Pytest calls `process_one` inside the test process. It does not start Flask and the worker as two OS processes. |

### T-044 -- Successful AI Evaluation

**Given:**

- A valid Application exists.
- Extracted CV text is available.
- Job requirements are available.

**When:** The independent AI Agent processes the Application.

**Then:**

- Candidate information is analyzed.
- Job requirements are analyzed.
- An AI Evaluation is generated.
- The Evaluation is associated with the correct Application.
- The Evaluation is stored.
- An `AIEvaluationCompleted` event is recorded.

---

### T-045 -- RAG Retrieval

**Given:** Relevant embedded CV information exists in the Vector Database.

**When:** The AI Agent performs semantic retrieval.

**Then:** Relevant information is returned and made available to the
evaluation process.

---

### T-046 -- AI Processing Failure

**Given:** An Application is waiting for AI evaluation.

**When:** AI processing fails.

**Then:**

- The Application remains stored.
- Candidate data remains stored.
- Job data remains stored.
- The system records or exposes that evaluation was not completed.
- The failure does not corrupt existing application data.

---

### T-047 -- AI Does Not Make Final Hiring Decision

**Given:** The AI Agent completes an Evaluation.

**When:** The Evaluation is stored.

**Then:** The Application is not automatically accepted or rejected.

---

### T-048 -- Independent Agent Processing

**Given:** The Flask application is serving normal requests.

**When:** The AI Agent processes an Application.

**Then:** The Agent operates independently and the original web request
does not need to remain open until AI processing completes.

---

## F-009 -- Recruiter Recruitment Decision

### Recruiter AI Evaluation Display (T097)

T097 was delivered before the rest of Phase 13. It is verified by
`backend/tests/test_recruiter_ai_evaluation.py` with fakes only.

**Given:** A Recruiter session owns the Job of an Application.

**When:** The Recruiter opens the Application details.

**Then:**

- The response includes the AI evaluation for the current snapshot
  version only. Older evaluation rows stay stored and are not shown.
- Status is one of `pending`, `processing`, `completed`, `failed`, or
  `cancelled`. Score, summary, strengths, gaps, and evidence appear only
  when status is `completed`.
- Evidence is reduced to source, title, text, note, and an `https://`
  URL. Model provenance, unknown keys, and failure messages are never
  returned.
- Missing evaluations return `null`. Withdrawn Applications expose no
  evaluation.
- Candidate mode receives 403. Other Recruiters receive 404.
- Opening the page does not create or change evaluations, events, or
  Application status.

---

### T-049 -- Accept Application

**Given:** A Recruiter session is reviewing a valid Application.

**When:** The Recruiter accepts the Application.

**Then:**

- The Application status is updated.
- An `ApplicationAccepted` event is recorded.

---

### T-050 -- Reject Application

**Given:** A Recruiter session is reviewing a valid Application.

**When:** The Recruiter rejects the Application.

**Then:**

- The Application status is updated.
- An `ApplicationRejected` event is recorded.

---

### T-051 -- Unauthorized Recruitment Decision

**Given:** A Candidate session is authenticated.

**When:** The user attempts to accept or reject an Application.

**Then:** The operation is rejected.

---

### T-052 -- Recruiter May Disagree with AI

**Given:** An AI Evaluation recommends a particular result.

**When:** A Recruiter session makes a different final decision.

**Then:** The Recruiter decision is stored successfully.

The AI recommendation remains advisory.

### F-009 Automated Coverage

T-049 to T-052 are automated in `backend/tests/test_recruiter_decision.py`
with fakes only. The endpoint is
`POST /recruiter/applications/<id>/status` with `accepted` or `rejected`.
The suite also checks:

- Anonymous requests receive 401. Candidate mode receives 403. Other
  Recruiters and unknown Applications receive 404.
- Other status values receive 400.
- Only `submitted` Applications are decidable. Repeated, conflicting,
  and withdrawn cases receive 409 and add no event.
- Each decision adds exactly one event. The CV snapshot, snapshot
  version, and AI evaluation rows are unchanged.
- A Recruiter may reject a high AI score or accept a low one. A late AI
  completion does not change the decision.
- The status write is conditional on `submitted`, so a concurrent writer
  causes a 409. The PostgreSQL `FOR UPDATE OF applications` lock is
  checked by SQL compilation only. SQLite tests do not prove PostgreSQL
  concurrency.

---

## F-010 -- Recruitment Dashboard

### T-053 -- Display Open Jobs

**Given:** Open and closed Jobs exist.

**When:** A Recruiter session opens the Dashboard.

**Then:** Open Jobs are correctly displayed.

---

### T-054 -- Applicant Counts

**Given:** Jobs contain different numbers of Applications.

**When:** A Recruiter session opens the Dashboard.

**Then:** The correct Applicant count is displayed for each Job.

---

### T-055 -- Dashboard Query Is Read-Only

**Given:** Recruitment data exists.

**When:** Dashboard information is requested.

**Then:** The Query retrieves information without modifying system state.

---

### F-010 Automated Coverage

T-053 to T-055 are automated in `backend/tests/test_recruiter_dashboard.py`.
`GET /recruiter/dashboard` lists all of the Recruiter's own Jobs, including
closed ones, each with `applicant_count`. The suite also checks:

- The count includes `submitted`, `accepted`, and `rejected` Applications
  and excludes `withdrawn`. A Job with no Applications shows 0.
- A withdrawn and resubmitted Application counts once.
- `summary` counts only open Jobs and their applicants.
- Recruiters see only their own Jobs. No Candidate data is returned.
- The request issues no INSERT, UPDATE, or DELETE and adds no event.
- The number of SQL statements does not grow with the number of Jobs.

Authorization (401 anonymous, 403 Candidate mode) is covered in
`backend/tests/test_auth_flow.py`.

---

# 6. Architecture Verification

Functional correctness alone is not sufficient.

The implementation must also satisfy the architecture defined in
`ARCHITECTURE.md`.

---

### AT-001 -- CQRS Separation

**Verify that:**

- State-changing operations use Commands.
- Read-only operations use Queries.
- Queries do not modify system state.

---

### AT-002 -- MVC Separation

**Verify that:**

- Controllers handle incoming requests.
- Controllers delegate business operations.
- Complex business logic is not placed directly inside Controllers.
- Data/domain responsibilities remain separated from presentation concerns.

---

### AT-003 -- Event Persistence

**Verify that important state changes generate the required Domain Events.**

Examples:

- `JobCreated`
- `ApplicationSubmitted`
- `AIEvaluationCompleted`
- `ApplicationAccepted`
- `ApplicationRejected`

This verifies the append-only event log. It does not mean events are
replayed or that full Event Sourcing is implemented. See `SPEC.md`
section 11.

---

### AT-004 -- Independent AI Agent

**Verify that:**

- The Agent runs independently from the Flask request lifecycle.
- Flask can continue serving normal requests while AI evaluation is running.

---

### AT-005 -- Relational and Vector Database Separation

**Verify that:**

- Transactional system data is stored in the relational database.
- Embeddings are stored in the Vector Database.
- Vector storage is used for semantic retrieval rather than primary
  transactional persistence.

---

### AT-006 -- MCP Tool Integration

**Verify that:**

- Required MCP Tools expose their expected interfaces.
- `tools/list` exposes `get_github_portfolio` and `inspect_github_repository`.
- The AI Agent invokes those tools through MCP `tools/call`.
- GitHub calls occur only for a snapshot with consent and one approved profile URL.
- Malformed URLs, other owners, SSRF, and private repositories are rejected.
- Tool failure can be handled without corrupting Application data or lowering a score by itself.
- MCP Studio remains a lecturer clarification. Tests do not claim a
  Studio product. The tools are FastMCP tools.

---

# 7. Quality and Failure Scenarios

Quality requirements should be concrete enough to verify.

---

### QS-001 -- Authorization Security

**Context:** Protected Candidate or Recruiter functionality.

**Stimulus:** A session attempts to access functionality not allowed for
its authenticated mode.

**Expected Response:** Access is denied and protected information is not
returned.

---

### QS-002 -- AI Failure Reliability

**Context:** A valid Application has already been stored.

**Stimulus:** AI evaluation fails because of an AI, RAG, or external
service failure.

**Expected Response:** Core Application, Candidate, Job, and CV data remain
intact and the evaluation can be identified as incomplete or failed.

---

### QS-003 -- Data Isolation

**Context:** Multiple Users use the system in Candidate mode.

**Stimulus:** A Candidate session requests Applications.

**Expected Response:** Only Applications belonging to that authenticated
User are returned.

---

### QS-004 -- AI Processing Independence

**Context:** The AI Agent is evaluating an Application.

**Stimulus:** Another user sends a normal web request to Flask.

**Expected Response:** The web request can be processed independently from
the ongoing AI evaluation.

---

# 8. End-to-End Acceptance Test

## E2E-001 -- Complete Recruitment Workflow

**Given:**

- One registered User account exists.

**When:**

1. The user logs in as Recruiter.
2. The Recruiter creates an open Job.
3. The user logs out and logs in as Candidate.
4. The Candidate searches for the Job.
5. The Candidate views the Job details.
6. The Candidate uploads a valid CV.
7. The Candidate submits an Application.
8. The Application is stored.
9. The AI Agent processes the Application.
10. An AI Evaluation is generated and stored.
11. The user logs out and logs in as Recruiter.
12. The Recruiter opens the Job Applicants view.
13. The Recruiter opens the Application.
14. The Recruiter reviews the CV and AI Evaluation.
15. The Recruiter accepts or rejects the Application.
16. The user logs in as Candidate and views the Application status.

**Then:**

- The complete recruitment workflow succeeds.
- Required information is persisted correctly.
- Required Domain Events are recorded.
- The AI Evaluation is available to the Recruiter session.
- AI does not make the final hiring decision.
- The Recruiter decision is stored.
- The Candidate session sees the updated Application status.

This scenario was not executed as one live browser workflow during the
2026-10-25 documentation update. The pieces are covered by separate
automated tests. The opt-in script
`scripts/live_isolated_e2e_evaluation.py` exercises one isolated
database evaluation and was not run. It is not this browser scenario.

---

# 9. Test Traceability

Tests should remain traceable to Features and requirements.

Example:

```text
F-001 Authentication and Login Modes
        │
        ├── T-001 Shared Registration
        ├── T-002 Candidate Login
        ├── T-003 Recruiter Login
        └── ...
```

Architecture tests use the `AT` prefix.

Quality scenarios use the `QS` prefix.

End-to-End tests use the `E2E` prefix.

---

# 10. Feature Completion Criteria

A Feature is considered complete when:

1. Its Acceptance Criteria from `FEATURES.md` are satisfied.
2. Relevant automated tests pass.
3. Required authorization rules are verified.
4. Required data is persisted correctly.
5. Required Domain Events are generated.
6. The implementation follows `ARCHITECTURE.md`.
7. Previously completed Feature tests continue to pass.

The complete system is ready for final validation when the End-to-End
recruitment workflow passes successfully.

---

# 11. Testing Principle

Testing is part of development rather than only a final project phase.

The preferred workflow for each Feature is:

```text
SPEC
  ↓
ARCHITECTURE
  ↓
FEATURE
  ↓
TEST
  ↓
IMPLEMENT
  ↓
VALIDATE
```

The implementation should always be validated against the documented
requirements rather than only against whether the application appears to
work.
