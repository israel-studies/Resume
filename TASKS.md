# AI Recruitment System -- Implementation Tasks

**Status:** Implementation record, 2026-10-25
**Source Documents:** `SPEC.md`, `ARCHITECTURE.md`, `FEATURES.md`, `TESTS.md`

A task is checked only when the working tree contains the behavior and
the relevant automated tests were run. Live browser E2E, a live worker
beside Flask, cloud migrations, and a clean install were not part of
the 2026-10-25 documentation check. `pytest` that day reported
316 passed.
------------------------------------------------------------------------

## 1. Purpose

This document defines the implementation order for the AI Recruitment
System.
Detailed requirements are intentionally not duplicated here. Before
implementing a task, read only the relevant sections referenced by that
task, together with any directly related architecture constraints.
Implementation should be incremental. Each feature should be validated
before moving to the next dependent feature.
------------------------------------------------------------------------

## 2. Task Format

Tasks use the following format:
`[ID] [Feature] Description`
When `[P]` appears, the task may be implemented in parallel with
other
independent tasks.
A task should be marked complete only after its implementation and
relevant tests pass.
------------------------------------------------------------------------

# Phase 1 -- Project Setup

**Goal:** Create the initial development environment and project
structure.
**Relevant Documentation:** - `ARCHITECTURE.md` → Sections 3, 16,
18, 19

### Tasks

-   [x] T001 Create the project structure defined in
`ARCHITECTURE.md`,
    keeping the project MD documents at the repository root and Cursor
    rules/skills under `.cursor/`.
-   [x] T002 Initialize the Python 3.12 Flask backend using an
    application factory (`create_app`).
-   [x] T003 Configure backend dependency management using
    `requirements.txt`.
-   [x] T004 Configure environment variables and local configuration
    using `.env` and a committed `.env.example`.
-   [x] T005 Configure `.gitignore` so secrets, `.env`, virtual
    environments, caches, build outputs, and local artifacts are not
    committed.
-   [x] T006 Configure pytest under `backend/tests/` and add a
minimal
    Flask application-factory smoke test.
-   [x] T007 [P] Configure basic console logging and basic
Flask error
    handling.
-   [x] T008 [P] Initialize the frontend using React +
TypeScript +
    Vite.
-   [x] T009 Create an initial `README.md` with project overview,
    technologies, project structure, local setup, run instructions, test
    instructions, and environment-variable guidance.
-   [x] T010 Verify that the Flask application starts successfully
and
    that the Phase 1 pytest tests pass.
**Checkpoint:** The backend and frontend development environments
are
initialized, the Flask application can run locally, pytest works,
configuration is safe for version control, and basic setup instructions
exist.
------------------------------------------------------------------------

# Phase 2 -- Core Foundation

**Goal:** Implement shared infrastructure required by later
features.
**Relevant Documentation:** - `ARCHITECTURE.md` → Sections 5--9,
13 -
`TESTS.md` → Section 6

### Tasks

-   [x] T011 Select and configure the cloud relational database.
-   [x] T012 Create the initial database connection and migration
    infrastructure.
-   [x] T013 Create the base domain models and persistence structure.
-   [x] T014 Create the User model. A later correction, T019b, removed
    the permanent role column. Candidate and Recruiter are session modes.
-   [x] T015 Establish the MVC backend structure.
-   [x] T016 Establish the Command and Query structure for CQRS.
-   [x] T017 Create the Domain Event model and event persistence
    mechanism.
-   [x] T018 Configure the authentication and authorization
foundation.
-   [x] T019 Verify MVC, CQRS, and event persistence foundations with
    initial tests.
**Checkpoint:** Shared backend infrastructure is ready for feature
development.

### Phase 2 Follow-up -- Session Mode Correction

-   [x] T019b Remove permanent User.role, persist Candidate/Recruiter
    as session mode only, add migration 002, and align tests and
    documentation.
------------------------------------------------------------------------

# Phase 3 -- F-001 Authentication and Login Modes

**Goal:** Allow one User account to authenticate in Candidate or
Recruiter mode and enforce server-side mode authorization.
**Relevant Documentation:** - `SPEC.md` → FR-001 to FR-003 -
`FEATURES.md` → F-001 - `ARCHITECTURE.md` → Section 13 -
`TESTS.md` →
T-001 to T-014

### Tasks

-   [x] T020 [F-001] Write authentication and login-mode tests.
-   [x] T021 [F-001] Implement shared user registration.
-   [x] T022 [F-001] Implement shared login with Candidate /
    Recruiter selector, Candidate default, last-mode UX preference,
    Remember Me as a separate setting, and server-side session mode.
-   [x] T023 [F-001] Implement backend session-mode
    authorization, logout, and no in-app mode switch.
-   [x] T024 [F-001] Implement the required authentication UI
    and different Candidate / Recruiter destinations.
-   [x] T025 [F-001] Run T-001 to T-014 and fix failures.
**Checkpoint:** The same User can log in as Candidate or Recruiter,
and mode authorization is enforced on the backend.
------------------------------------------------------------------------

# Phase 4 -- F-002 Job Management

**Goal:** Allow Recruiter sessions to create and manage Jobs.
**Relevant Documentation:** - `FEATURES.md` → F-002 -
`ARCHITECTURE.md`
→ Sections 6--9 - `TESTS.md` → T-015 to T-025

### Tasks

-   [x] T026 [F-002] Write Job Management tests.
-   [x] T027 [F-002] Create the Job model.
-   [x] T028 [F-002] Implement Job Commands.
-   [x] T029 [F-002] Implement Job Queries.
-   [x] T030 [F-002] Implement Flask endpoints for Job
Management.
-   [x] T031 [F-002] Implement the HR Job Management UI.
-   [x] T032 [F-002] Persist the `JobCreated` event.
-   [x] T033 [F-002] Run T-015 to T-025 and fix failures.
**Checkpoint:** Recruiter sessions can create and manage Jobs.
------------------------------------------------------------------------

# Phase 5 -- F-003 Job Discovery

**Goal:** Allow Candidates to find and view available Jobs.
**Relevant Documentation:** - `FEATURES.md` → F-003 - `TESTS.md`
→ T-026
to T-029

### Tasks

-   [x] T034 [F-003] Write Job Discovery tests.
-   [x] T035 [F-003] Implement available Job Queries.
-   [x] T036 [F-003] Implement Job search.
-   [x] T037 [F-003] Implement Job details retrieval.
-   [x] T038 [F-003] Implement the Candidate Jobs UI.
-   [x] T039 [F-003] Run T-026 to T-028 and discovery
    authorization/search/404 tests. T-029 apply rejection remains
    deferred to F-005.
**Checkpoint:** Candidates can search and view open Jobs.
------------------------------------------------------------------------

# Phase 6 -- F-004 CV Management

**Goal:** Allow Candidates to upload PDF CVs, extract readable text,
and
prepare CV content for later embedding.
**Relevant Documentation:** - `SPEC.md` → Section 6 -
`FEATURES.md` →
F-004 - `ARCHITECTURE.md` → Sections 8, 11 - `TESTS.md` → T-030 to
T-033

### Tasks

-   [x] T040 [F-004] Write CV validation and processing tests.
-   [x] T041 [F-004] Create the CV data model.
-   [x] T042 [F-004] Implement PDF and DOCX upload validation.
-   [x] T043 [F-004] Implement PDF and DOCX text extraction.
-   [x] T044 [F-004] Implement CV persistence.
-   [x] T045 [F-004] Implement the Candidate CV upload UI.
-   [x] T046 [F-004] Run T-030 to T-032 plus replace/delete
    and authorization tests. T-033 apply rejection remains deferred
    to F-005.
**Checkpoint:** Valid PDF CVs can be uploaded, validated, stored,
and
converted to readable text.
------------------------------------------------------------------------

# Phase 7 -- F-005 Job Application

**Goal:** Allow Candidates to apply to open Jobs using a valid CV.
**Relevant Documentation:** - `SPEC.md` → FR-007 and FR-008 -
`FEATURES.md` → F-005 - `ARCHITECTURE.md` → Sections 7, 9, 14 -
`TESTS.md` → T-033 to T-037

### Tasks

-   [x] T047 [F-005] Write Job Application tests.
-   [x] T048 [F-005] Create the Application model and status
    representation.
-   [x] T049 [F-005] Implement `SubmitApplicationCommand`
and `UpdateApplicationCvCommand`.
-   [x] T050 [F-005] Implement the Application submission
endpoint.
-   [x] T051 [F-005] Implement the Candidate Application UI.
-   [x] T052 [F-005] Persist the `ApplicationSubmitted`
and `ApplicationCvUpdated` events.
-   [x] T053 [F-005] Run T-033 to T-037 and fix failures.
**Checkpoint:** A Candidate can submit a valid Application to an
open
Job.
------------------------------------------------------------------------

# Phase 8 -- F-006 Candidate Application Tracking

**Goal:** Allow Candidates to view their Applications and statuses.
**Relevant Documentation:** - `FEATURES.md` → F-006 - `TESTS.md`
→ T-038
to T-040

### Tasks

-   [x] T054 [F-006] Write Application Tracking tests.
-   [x] T055 [F-006] Implement `ListCandidateApplicationsQuery`.
-   [x] T056 [F-006] Enforce Candidate ownership and implement
`WithdrawApplicationCommand` and `ResubmitApplicationCommand`.
-   [x] T057 [F-006] Implement the Candidate Application
Tracking UI.
-   [x] T058 [F-006] Run T-038 to T-040 and fix failures.
**Checkpoint:** Candidates can see only their own Applications and
current statuses.
------------------------------------------------------------------------

# Phase 9 -- F-007 HR Applicant Management

**Goal:** Allow Recruiter sessions to review Applicants and their CV
information.
**Relevant Documentation:** - `FEATURES.md` → F-007 - `TESTS.md`
→ T-041
to T-043

### Tasks

-   [x] T059 [F-007] Write Recruiter Applicant Management
tests.
-   [x] T060 [F-007] Implement `ListOwnedJobApplicationsQuery`.
-   [x] T061 [F-007] Implement Applicant details retrieval
and authorized CV-file access.
-   [x] T062 [F-007] Implement the Recruiter Applicants table.
-   [x] T063 [F-007] Implement the Recruiter Applicant
details view.
-   [x] T064 [F-007] Run T-041 to T-043 and fix failures.
**Checkpoint:** Recruiter sessions can review Applicants and their CV
information.
------------------------------------------------------------------------

# Phase 10 -- AI Foundation

**Goal:** Prepare the Deep Agent, RAG, Vector Database,
internet-search,
and MCP infrastructure required for AI Candidate Evaluation.
**Relevant Documentation:** - `SPEC.md` → FR-014 to FR-017 -
`ARCHITECTURE.md` → Sections 10--12, 18, 19 - `TESTS.md` → AT-004 to
AT-006

### Tasks

-   [x] T065 Select the AI model/provider and the specific Deep Agent
    library/configuration.
-   [x] T066 Select and configure the Vector Database.
-   [x] T067 Select the embedding model.
-   [x] T068 Implement CV chunking and embedding generation.
-   [x] T069 Implement storage of CV embeddings in the Vector
Database.
-   [x] T070 Implement semantic retrieval and Candidate-Job matching
    from the Vector Database.
-   [x] T071 Create the Candidate Evaluation Agent using a Deep Agent
    infrastructure.
-   [x] T072 Configure the Agent to run as an independent process
from
    Flask.
-   [x] T073 Select and configure the internet-search provider for
the
    evaluation workflow.
-   [x] T074 Configure the MCP integration foundation.
-   [x] T075 Verify semantic retrieval from stored CV embeddings.
-   [x] T076 Verify that the Deep Agent process can run independently
    from Flask.
**Checkpoint:** Deep Agent, RAG, Vector Database, semantic
retrieval,
internet-search, and MCP foundations are ready.
------------------------------------------------------------------------

# Phase 11 -- MCP Tools

**Goal:** Provide two public GitHub MCP tools and connect them to the
Candidate Evaluation Agent. The tools use the official Python MCP SDK.
A named MCP Studio product was not used. That course wording still needs
lecturer confirmation.
**Relevant Documentation:** - `ARCHITECTURE.md` → Sections 5.6,
12, 18 -
`TESTS.md` → AT-006

### Tasks

-   [x] T077 Define MCP Tool 1 as `get_github_portfolio` and MCP Tool 2
as `inspect_github_repository`.
-   [x] T078 Develop MCP Tool 1 with FastMCP and the official Python MCP SDK.
    MCP Studio product confirmation is a lecturer clarification, not a
    new tool.
-   [x] T079 Develop MCP Tool 2 with FastMCP and the official Python MCP SDK.
    MCP Studio product confirmation is a lecturer clarification, not a
    new tool.
-   [x] T080 Test both MCP tools independently through `tools/list`
and `tools/call`.
-   [x] T081 Connect both MCP Tools to the Candidate Evaluation
Agent when the snapshot has consent and one approved profile URL.
-   [x] T082 Verify safe handling of MCP Tool failures.
**Checkpoint:** Two custom GitHub MCP tools are tested and available
to the Agent under snapshot consent. This checkpoint does not claim that
a specific MCP Studio product was used.
------------------------------------------------------------------------

# Phase 12 -- F-008 AI Candidate Evaluation

**Goal:** Generate an advisory Candidate-Job compatibility
evaluation
using the independent Deep Agent, RAG, internet search, and MCP tools.
**Relevant Documentation:** - `SPEC.md` → FR-014 to FR-017 -
`FEATURES.md` → F-008 - `ARCHITECTURE.md` → Sections 10, 11, 12, 15
-
`TESTS.md` → T-044 to T-048

### Tasks

-   [x] T083 [F-008] Write AI Candidate Evaluation tests.
    Covered with fakes by `test_ai_foundation.py`, `test_ai_worker.py`,
    `test_rag_retrieval.py`, `test_chat_fallback.py`, and
    `test_ai_evaluation_safety.py`.
-   [x] T084 [F-008] Implement detection of Applications waiting for
    evaluation. `ListPendingAiEvaluationsQuery` and `agent.worker`.
-   [x] T085 [F-008] Load Job requirements and Candidate CV content.
    `DeepEvaluationAgent.evaluate` loads the Job and snapshot text.
-   [x] T086 [F-008] Integrate RAG retrieval into the evaluation
    workflow. Snapshot chunking, embeddings, and `retrieve_cv_evidence`.
-   [x] T087 [F-008] Integrate internet search into the evaluation
    workflow. Tavily through `InternetSearchPort`, Job technologies only.
-   [x] T088 [F-008] Integrate the two FastMCP GitHub tools when the
    snapshot has consent and one approved profile URL. The course label
    MCP Studio is pending lecturer clarification and is not a build task.
-   [x] T089 [F-008] Generate the structured evaluation with
    `create_deep_agent`.
-   [x] T090 [F-008] Persist the AI Evaluation.
    `CompleteAiEvaluationCommand`.
-   [x] T091 [F-008] Persist the `AIEvaluationCompleted` event.
-   [x] T092 [F-008] Handle AI, search, retrieval, and tool failure
    without corrupting the Application. `FailAiEvaluationCommand`.
-   [x] T093 [F-008] Keep the evaluation advisory. Completion does not
    accept or reject.
-   [x] T094 [F-008] Run T-044 to T-048. The mapping and the fake-only
    limit are in `TESTS.md`. The 2026-10-25 suite passed.
**Checkpoint:** The independent worker can use RAG, internet search,
and the two FastMCP GitHub tools to store an advisory evaluation.
Pytest does not start the worker as a second OS process and does not
call live providers.
------------------------------------------------------------------------

# Phase 13 -- F-009 HR Recruitment Decision

**Goal:** Allow Recruiter sessions to make the final recruitment
decision.
**Relevant Documentation:** - `FEATURES.md` → F-009 - `TESTS.md`
→ T-049
to T-052

### Tasks

-   [x] T095 [F-009] Write HR Recruitment Decision tests.
-   [x] T096 [F-009] Implement
`UpdateApplicationStatusCommand`.
-   [x] T097 [F-009] Display the AI Evaluation to HR.
    Delivered early, during the Phase 12 work and before the rest of
    Phase 13. The owning Recruiter sees a read-only, advisory view of the
    evaluation for the current snapshot only. It is hidden for withdrawn
    Applications. Verified by `backend/tests/test_recruiter_ai_evaluation.py`.
    Accept and reject (T098) were completed afterwards.
-   [x] T098 [F-009] Implement Accept and Reject actions.
-   [x] T099 [F-009] Persist `ApplicationAccepted` and
    `ApplicationRejected` events.
-   [x] T100 [F-009] Verify that AI cannot make the final
decision.
-   [x] T101 [F-009] Run T-049 to T-052 and fix failures.
    Verified by `backend/tests/test_recruiter_decision.py`. Only the
    owning Recruiter may decide, and only while the Application is
    `submitted`. Repeated or conflicting decisions return 409 with no new
    event. The PostgreSQL row lock is checked by SQL compilation only; it
    has not been exercised against live Supabase.
**Checkpoint:** Recruiter sessions can review the AI recommendation and
make
the final decision.
------------------------------------------------------------------------

# Phase 14 -- F-010 Recruitment Dashboard

**Goal:** Provide Recruiter sessions with a recruitment overview.
**Relevant Documentation:** - `FEATURES.md` → F-010 - `TESTS.md`
→ T-053
to T-055

### Tasks

-   [x] T102 [F-010] Write Dashboard tests.
    Added `backend/tests/test_recruiter_dashboard.py`.
-   [x] T103 [F-010] Implement the Recruitment Dashboard Query.
    `GetRecruitmentDashboardQuery` runs one grouped OUTER JOIN count over
    the Recruiter's own Jobs.
-   [x] T104 [F-010] Return open Jobs and Applicant counts for
each
    Job.
-   [x] T105 [F-010] Implement the HR Dashboard UI.
-   [x] T106 [F-010] Verify that Dashboard Queries do not
modify
    state.
-   [x] T107 [F-010] Run T-053 to T-055 and fix failures.
    All owned Jobs are listed, including closed ones. Counts include
    `submitted`, `accepted`, and `rejected` Applications and exclude
    `withdrawn`. The summary counts only open Jobs and their applicants.
**Checkpoint:** Recruiter sessions can view open Jobs and the number of
Applicants for each Job.
------------------------------------------------------------------------

# Phase 15 -- Architecture Validation

**Goal:** Verify that the implementation satisfies the required
architecture and AI infrastructure.
**Relevant Documentation:** - `ARCHITECTURE.md` - `TESTS.md` →
Section 6

### Tasks

-   [x] T108 Verify MVC separation. Controllers delegate to Commands
    and Queries. `test_mvc.py` checks the health controller only. This
    is not a line-by-line audit of every controller.
-   [x] T109 Verify CQRS separation. `test_cqrs.py` covers user create
    and read. Feature code uses the same Command and Query split.
-   [x] T110 Verify domain event persistence. Feature tests and
    `test_event_store.py` see appended events. This does not verify
    replay or full Event Sourcing. That course phrase is pending
    lecturer clarification.
-   [x] T111 Verify Deep Agent infrastructure. `test_ai_evaluation_safety.py`
    and `test_chat_fallback.py` exercise `create_deep_agent` with fakes.
-   [x] T112 Verify an independent agent entrypoint. Flask routes do
    not call the LLM. The entrypoint is `python -m agent.worker`.
    The 2026-10-25 pytest run called `process_one` in-process and did
    not start a second OS process.
-   [x] T113 Verify relational and vector responsibilities.
    Transactional rows stay in relational models. Embeddings go through
    `VectorStore`. Live pgvector on Supabase was not queried.
-   [x] T114 Verify RAG integration with fakes and the in-memory store.
    `test_rag_retrieval.py`.
-   [x] T115 Verify internet search integration with mocked Tavily.
    `test_ai_evaluation_safety.py`. No live Tavily call.
-   [x] T116 Verify two custom MCP tools integrated with the agent.
    FastMCP tools `get_github_portfolio` and
    `inspect_github_repository`, covered by
    `test_github_mcp_protocol.py` and `test_github_evaluation_wiring.py`.
    A separate MCP Studio product was not used. That label is pending
    lecturer clarification, not an implementation task.
-   [x] T117 Verify Candidate and Recruiter session boundaries.
    `test_auth_flow.py` and the feature authorization tests.
-   [x] T118 Verify that AI stays advisory and the Recruiter makes the
    final decision. `test_ai_foundation.py` and
    `test_recruiter_decision.py`.
**Checkpoint:** The architectural pieces above are in the working tree
and covered by the automated suite, with the limits named on each task.
Live two-process operation and live pgvector were not part of that run.
------------------------------------------------------------------------

# Phase 16 -- End-to-End Validation

**Goal:** Validate the complete recruitment workflow.
**Relevant Documentation:** - `TESTS.md` → E2E-001 - `SPEC.md` →
Section
9

### Tasks

-   [ ] T119 Execute the complete E2E recruitment scenario.
    Not run as one live browser workflow on 2026-10-25.
-   [ ] T120 Verify required Domain Events across that single scenario.
    Individual events are asserted in feature tests.
-   [ ] T121 Verify CV embedding and semantic retrieval in the complete
    live workflow. Automated RAG coverage uses fakes.
-   [ ] T122 Verify a live AI Evaluation uses RAG, internet search, and
    the MCP tools together. Automated tests cover those parts with fakes.
-   [ ] T123 Verify live AI Evaluation persistence and HR visibility in
    the same walkthrough. Recruiter display is covered by
    `test_recruiter_ai_evaluation.py` with fakes.
-   [ ] T124 Verify final Application status visibility for the
    Candidate in that same walkthrough. Stored status is covered by the
    tracking and decision tests.
-   [x] T125 Run the complete automated test suite.
    2026-10-25: 316 passed, 25 warnings.
-   [x] T126 Fix regressions without changing documented requirements.
    That suite passed. This documentation pass did not change product
    code.
**Checkpoint:** The automated suite passes. The single live recruitment
workflow has not been signed off.
------------------------------------------------------------------------

# Phase 17 -- Final Polish

**Goal:** Prepare the project for final review, demonstration, and
oral
defense.

### Tasks

-   [ ] T127 Review error handling and user-facing validation.
-   [ ] T128 Review UI consistency, usability, and overall professional
    presentation.
-   [ ] T129 Remove unused code and development artifacts.
-   [x] T130 Review environment and configuration safety for secrets in
    documentation and examples. `.env.example` has empty secret values.
    `.gitignore` ignores `.env` and keeps `.env.example`. This is not a
    full secret scan of history or of the remote repository.
-   [x] T131 Complete `README.md` with setup, the three processes,
    environment variables, architecture limits, and the verified test
    command.
-   [x] T132 Align the Markdown documents with the working tree on
    2026-10-25. Remaining gaps are the open tasks in this phase and
    the lecturer clarifications in `SPEC.md` section 11.
-   [ ] T133 Verify that the GitHub repository, including the remote,
    contains the required source and documentation without secrets.
    This pass did not audit the remote, and the working tree was not
    committed.
-   [ ] T134 Perform a clean installation and startup test.
-   [ ] T135 Perform the final demonstration workflow.
-   [ ] T136 Prepare the oral explanation of MVC, CQRS, the append-only
    event log, Deep Agent, RAG, vector storage, and the two FastMCP
    tools, including the pending lecturer wording for Event Sourcing
    and MCP Studio.
**Checkpoint:** Documentation matches the implementation that was
inspected. The project is not yet signed off for final submission,
demonstration, and oral defense.
------------------------------------------------------------------------

# Dependencies and Execution Order

The default implementation order is:
``` text
Setup
  ↓
Core Foundation
  ↓
Authentication
  ↓
Job Management
  ↓
Job Discovery
  ↓
CV Management
  ↓
Job Application
  ↓
Application Tracking
  ↓
HR Applicant Management
  ↓
AI Foundation
  ↓
GitHub MCP tools
  ↓
AI Candidate Evaluation
  ↓
HR Recruitment Decision
  ↓
Recruitment Dashboard
  ↓
Architecture Validation
  ↓
End-to-End Validation
  ↓
Final Polish
```
Tasks marked `[P]` may be performed in parallel only when they do
not
modify the same files or depend on unfinished work.
Do not parallelize tasks merely to reduce development time.
Correctness and traceability are more important than parallel execution.
------------------------------------------------------------------------

# Agent Working Rules

When executing this task list:
1.  Work on the current task or explicitly requested task only.
2.  Do not implement future phases unless explicitly requested.
3.  Read the relevant documentation sections listed for the current
    phase.
4.  Read additional sections only when required to understand a direct
    dependency, resolve a conflict, or avoid violating the architecture.
5.  Do not reinterpret documented requirements without approval.
6.  Follow `ARCHITECTURE.md` when deciding where code belongs.
7.  Follow `FEATURES.md` for feature behavior.
8.  Follow `TESTS.md` for expected validation.
9.  Treat `TESTS.md` as the required testing baseline, not the
maximum
    amount of testing.
10. Add reasonable additional tests when useful for edge cases,
    regressions, authorization, ownership, validation, persistence,
    failure handling, or integration behavior.
11. Prefer tests before implementation where practical.
12. Run relevant tests after implementation.
13. Do not mark a task complete when its relevant tests fail.
14. Do not report a test as passed unless it was actually executed.
15. Do not silently change architecture, requirements, or valid tests
    merely to make implementation pass.
16. Keep implementations as simple as possible while satisfying the
    documented requirements.
17. Do not implement unrelated future functionality or introduce
    unnecessary frameworks or abstractions.
18. Report unexpected conflicts between documents before making
    significant architectural changes.
19. Never hardcode secrets or credentials.
20. Preserve the rule that the AI evaluation is advisory and the HR
    Recruiter makes the final hiring decision.
------------------------------------------------------------------------

# Completion Definition

The project is complete when:
-   Required Features are implemented.
-   Relevant automated tests pass.
-   The complete E2E workflow passes.
-   Flask is used as the application server.
-   MVC and CQRS are implemented.
-   Important Domain Events are persisted in the append-only log.
    Whether that satisfies the course phrase Event Sourcing is pending
    lecturer clarification. Replay is not implemented.
-   Primary transactional data is stored in a cloud-hosted database.
-   CV content is embedded in a Vector Database.
-   Semantic Candidate-Job retrieval using RAG works.
-   The Candidate Evaluation Agent is implemented using a Deep Agent
    infrastructure.
-   The Candidate Evaluation Agent runs independently from Flask.
-   Internet search is part of the AI evaluation workflow.
-   At least two custom MCP tools work with the Agent. The implemented
    tools are the two public GitHub FastMCP tools. A named MCP Studio
    product was not used and remains a lecturer clarification.
-   Candidate and Recruiter session authorization boundaries are enforced.
-   AI evaluation remains advisory and HR makes the final hiring
    decision.
-   The GitHub repository contains the project source and documentation
    without committed secrets.
-   Documentation reflects the implemented system.
-   The project can be installed, started, tested, and demonstrated
from
    beginning to end.
-   The team can explain the main code paths and required architecture
    patterns during the oral defense.
