# AI Recruitment System -- Architecture

**Status:** Draft
**Related Specification:** `SPEC.md`

---

## 1. Architecture Overview

The AI Recruitment System is a web-based recruitment platform that
connects
job candidates with HR recruiters and uses an AI Agent to assist in
evaluating
candidate-job compatibility.
The system is divided into the following major components:
1. Web Client
2. Flask Application Server
3. Cloud Database
4. AI Agent
5. Vector Database and RAG
6. External Services through MCP
The Flask application follows MVC principles and uses CQRS to separate
operations that modify system state from operations that retrieve data.
The AI Agent runs as an independent process so that AI processing does
not
block normal web application requests.

---

## 2. Architecture Goals

The architecture is designed to:
- Keep the system modular and easy to understand.
- Separate user interface, business logic, and data responsibilities.
- Separate read operations from write operations using CQRS.
- Keep AI processing independent from normal web requests.
- Allow semantic retrieval of CV information using RAG.
- Allow controlled access to external services using MCP.
- Maintain a history of important state-changing events.
- Support incremental, feature-based development.
- Keep the architecture simple enough for the scope of the project.

---

## 3. Technical Context

**Backend Language:** Python 3.12
**Application Server:** Flask
**Backend Structure:** Flask Application Factory (`create_app`)
**Frontend:** React + TypeScript + Vite
**Application Type:** Web Application
**Architecture Patterns:**
- MVC
- CQRS
- Append-only domain event log. The course text says Event Sourcing.
  The implementation does not replay events. See section 9 and section 19.
**Primary Database:** Cloud-hosted relational database
**Vector Storage:** Vector database for CV embeddings and semantic
retrieval
**AI Architecture:** Candidate Evaluation Agent implemented using a
Deep Agent
infrastructure and executed as an independent process
**AI Retrieval:** Retrieval-Augmented Generation (RAG) using a
vector database
**External Integration:** MCP
**External Search:** Internet search used by the Candidate
Evaluation Agent as
part of the evaluation workflow
**Custom AI Tools:** Two public GitHub tools, `get_github_portfolio`
and `inspect_github_repository`, implemented with FastMCP. The course
text says MCP Studio. No separate Studio product was used. See section 12.
**Version Control:** GitHub
**Testing:** Automated unit and integration tests using pytest
**Backend Dependency Management:** `requirements.txt`
**Configuration:** Environment variables with `.env` for local
secrets and a
committed `.env.example` describing required configuration
Provider choices that were made during implementation are recorded in
section 19. They stay inside the boundaries in this document.

## 4. High-Level System Architecture

```text
┌───────────────────────────────────────┐
│              Web Client               │
│                                       │
│       Candidate UI     HR UI          │
└───────────────────┬───────────────────┘
                    │
                    │ HTTP
                    ▼
┌───────────────────────────────────────┐
│          Flask Application            │
│                                       │
│      MVC + CQRS Application Layer     │
│                                       │
│   Controllers    Commands   Queries   │
└───────────────┬───────────────────────┘
                │
                ▼
┌───────────────────────────────────────┐
│          Cloud Database               │
│                                       │
│ Users | Jobs | Applications | Events  │
│          AI Evaluations               │
└───────────────────┬───────────────────┘
                    │
                    │ Applications waiting
                    │ for AI evaluation
                    ▼
┌───────────────────────────────────────┐
│            AI Agent Process           │
│                                       │
│      Candidate Evaluation Logic       │
└──────────────┬─────────────┬──────────┘
               │             │
               ▼             ▼
       ┌──────────────┐   ┌─────────────┐
       │ Vector Store │   │ MCP Services│
       │     RAG      │   │   / Tools   │
       └──────────────┘   └─────────────┘
```

---

## 5. Building Blocks

### 5.1 Web Client

The Web Client provides the user interface for both login modes.

#### Candidate Interface

The Candidate interface is responsible for:
- User authentication.
- Browsing available jobs.
- Searching for jobs.
- Viewing job details.
- Uploading a CV.
- Submitting job applications.
- Viewing application status.

#### Recruiter Interface

The HR interface is responsible for:
- User authentication.
- Creating job openings.
- Managing job openings.
- Viewing applicants for each job.
- Viewing candidate information.
- Viewing AI-generated candidate evaluations.
- Accepting or rejecting applications.
- Viewing recruitment information through a dashboard.

---

### 5.2 Flask Application Server

The Flask server is the main application server.
It is responsible for:
- Receiving HTTP requests from the Web Client.
- Authentication and authorization.
- Executing business operations.
- Reading and writing application data.
- Managing recruitment workflows.
- Providing information to the Web Client.
- Creating important domain events.
The backend follows MVC and CQRS principles.

---

### 5.3 Cloud Database

The cloud database stores the primary transactional information of the
system.
This includes:
- Users.
- Jobs.
- CV metadata and extracted content.
- Applications.
- AI Evaluations.
- Domain Events, as an append-only history in the same database.
Relational rows for users, jobs, CVs, applications, and AI evaluations
are the current state. Events are not replayed to rebuild that state.

---

### 5.4 Candidate Evaluation Agent

The Candidate Evaluation Agent is responsible for evaluating
candidate-job
compatibility.
The Agent is implemented with `deepagents` (`create_deep_agent`) and
runs as `python -m agent.worker`, separate from the Flask application
server. Flask handlers do not call the LLM.
It processes applications that are waiting for AI evaluation.
The Agent uses:
- Candidate CV information.
- Job requirements.
- Vector database retrieval.
- Retrieval-Augmented Generation (RAG).
- Internet search.
- External capabilities exposed through MCP.
- Custom FastMCP tools `get_github_portfolio` and
`inspect_github_repository`.
No separate MCP Studio product is used. That course phrase is pending
lecturer clarification, as recorded in section 19.
The Agent combines relevant retrieved information to generate an
evaluation of
the candidate's compatibility with the job.
The evaluation is stored so that the HR recruiter can review it.
The Agent provides decision support only. It does not accept or reject
candidates.

### 5.5 Vector Database

The vector database stores embeddings of Application CV snapshot chunks.
Its purpose is semantic retrieval for the AI Agent.
It is not used as the main transactional database of the application.

---

### 5.6 MCP Services and Tools

MCP provides the Candidate Evaluation Agent with a standardized way to
access
external tools and services.
The evaluation agent includes two custom MCP tools, `get_github_portfolio`
and `inspect_github_repository`. They are FastMCP tools from the
official Python package `mcp` 1.30.0 and are invoked through MCP
`tools/call`. They read public GitHub data only for one profile URL
that the candidate put in the CV and explicitly approved.
The course phrase "MCP Studio" is still an interpretation. No Studio
product was used. Whether the SDK and FastMCP satisfy that wording is
pending lecturer clarification. It is not a request to add another tool.
Internet search remains Tavily through `InternetSearchPort`. It is not
one of the two MCP tools, and it is part of the evaluation workflow.

## 6. MVC Architecture

The Flask backend follows the Model-View-Controller pattern.

### 6.1 Model

The Model represents the domain data and entities of the system.
Main models include:
- User
- Candidate
- Job
- CV
- Application
- AI Evaluation
- Domain Event
The Model layer represents system data and its persistence.

### 6.2 View

The View represents the information presented to the user.
The system presents different interfaces and information according to
the
authenticated session mode.
For example:
- Candidates see jobs and their own applications.
- Recruiter sessions see jobs, applicants, AI evaluations, and dashboard
data.

### 6.3 Controller

Controllers receive requests from the Web Client.
A Controller is responsible for:
1. Receiving the request.
2. Validating basic request information.
3. Checking authentication and authorization.
4. Delegating the operation to the appropriate Command or Query.
5. Returning the result to the View.
Controllers should remain thin and should not contain complex business
logic.

---

## 7. CQRS Architecture

CQRS separates operations that change system state from operations that
only
retrieve information.

### 7.1 Commands

Commands perform operations that modify system state.
The command classes in `backend/app/commands/` include:
- `CreateUserCommand`, `LoginUserCommand`
- `CreateJobCommand`, `UpdateJobCommand`, `CloseJobCommand`, `ReopenJobCommand`
- `SaveCvCommand`, `DeleteCvCommand`, `UpdateGithubAnalysisConsentCommand`
- `SubmitApplicationCommand`, `UpdateApplicationCvCommand`,
  `WithdrawApplicationCommand`, `ResubmitApplicationCommand`
- `UpdateApplicationStatusCommand`
- `RequestAiEvaluationCommand`, `ClaimAiEvaluationCommand`,
  `CompleteAiEvaluationCommand`, `FailAiEvaluationCommand`,
  `CancelAiEvaluationCommand`, `ReclaimStaleAiEvaluationsCommand`
Commands may update the current relational rows and append a domain event.

### 7.2 Queries

Queries retrieve information without changing system state.
The query classes in `backend/app/queries/` include:
- `GetCurrentUserQuery`, `GetUserQuery`
- `ListOwnedJobsQuery`, `GetOwnedJobQuery`, `GetJobQuery`
- `GetAvailableJobsQuery`, `GetJobDetailsQuery`
- `GetCurrentCvQuery`
- `GetCandidateJobApplicationQuery`, `ListCandidateApplicationsQuery`,
  `GetOwnedApplicationQuery`
- `ListOwnedJobApplicationsQuery`, `GetOwnedJobApplicationQuery`
- `GetRecruitmentDashboardQuery`
- `GetAiEvaluationQuery`, `GetCurrentAiEvaluationQuery`,
  `ListPendingAiEvaluationsQuery`
Candidate Job Discovery uses SQL text matching on existing Job fields,
not vector or RAG retrieval. Candidate CV management stores extracted
or pasted text in PostgreSQL. It does not write vectors. The AI worker
embeds the Application snapshot later.
This separation makes read and write responsibilities explicit.

---

## 8. Data Architecture

The primary application data is stored in a cloud-hosted relational
database.
The main entities are:

### User

Represents a registered application account.
A User has credentials and account data. Candidate and Recruiter are
not stored as a permanent User role.
An authenticated session has:
- user_id
- mode: candidate or recruiter

### Candidate

Represents candidate-specific information associated with a user.

### Job

Represents a job opening created in a Recruiter session.
A Job contains information such as:
- owner_user_id
- Title
- Description
- Requirements
- Location
- Status

### CV

Represents the Candidate's current CV.
PostgreSQL stores CV metadata and extracted or pasted text. Original
PDF/DOCX files are stored in private Supabase Storage. PostgreSQL is
the source of truth for the current CV. Object-storage cleanup is
best-effort after a successful database commit.

### Application

Represents a candidate applying for a specific job.
An Application connects a Candidate, a Job, and an independent CV
snapshot. Snapshot fields live on the `applications` row. There is no
foreign key to the mutable `cvs` row. File snapshots use an
Application-owned Storage copy. Each Candidate may have at most one
Application per Job.
A Recruiter session may read snapshots for Applications on Jobs they
own. Withdrawn Applications remain listed as history. Recruiter APIs
omit CV text, file access, signed URL, and storage path while status is
`withdrawn`. File access for a submitted snapshot uses a dedicated
authorized endpoint that mints a short-lived signed URL. The
service-role key and raw storage path are not exposed to the client.
Each Application has a `snapshot_version` that increments when the
Candidate updates the Application CV or resubmits. AI evaluations and
vector chunks are keyed by that version. The current evaluation is the
row matching `Application.snapshot_version`. Completed older rows are
kept for history.
Statuses: `submitted` and `withdrawn` are written by the Candidate.
`accepted` and `rejected` are final. Only the owning Recruiter writes
them, through `UpdateApplicationStatusCommand`, and only from
`submitted`. The command locks the Application row (PostgreSQL
`FOR UPDATE`) and writes the status only if it is still `submitted`.
It appends one `ApplicationAccepted` or `ApplicationRejected` event
in the same transaction. Snapshots and AI evaluations are not changed. A snapshot may be updated only while status is `submitted`
and the Job is still `open`. A Candidate may withdraw a submitted
Application even after the Job closes. Re-submit reuses the same unique
Candidate+Job row while the Job is open.
- Candidate
- Job
- CV snapshot
- Application Status

### AI Evaluation

Represents the AI Agent's evaluation of a candidate's compatibility with
a specific job.

### Domain Event

Represents an important state-changing event that occurred in the
system.

---

## 9. Domain events

Important state-changing operations generate domain events.
Examples include:
- `UserRegistered`
- `JobCreated`
- `JobUpdated`
- `JobClosed`
- `JobReopened`
- `CvStored`
- `CvReplaced`
- `CvDeleted`
- `GithubAnalysisConsentUpdated`
- `ApplicationSubmitted`
- `ApplicationCvUpdated`
- `ApplicationWithdrawn`
- `ApplicationResubmitted`
- `EvaluationRequested`
- `EvaluationStarted`
- `EvaluationFailed`
- `EvaluationCancelled`
- `AIEvaluationCompleted`
- `ApplicationAccepted`
- `ApplicationRejected`
These names are the event types the commands append today.
The course requires Event Sourcing. The implementation is an
append-only domain event log plus relational current-state tables.
`backend/app/events/store.py` only inserts rows. There is no replay
engine, and current state is not rebuilt from the log. The source of
truth for a User, Job, CV, Application, or AI Evaluation is its
relational row.
Whether this satisfies the course phrase "Event Sourcing" is pending
lecturer clarification. That question is not a request to add replay.

---

## 10. Candidate Evaluation Agent Architecture

The Candidate Evaluation Agent is implemented using the `deepagents`
library (`create_deep_agent`) and runs as `python -m agent.worker`,
an independent process from the Flask application server. Flask only
persists a pending evaluation. The worker claims work through the
database. Flask HTTP handlers never invoke the LLM.
Its responsibility is to process applications that require AI
evaluation.
The Agent workflow is:
1. Detect an application waiting for evaluation.
2. Load the relevant job requirements.
3. Load the candidate's extracted CV content.
4. Retrieve relevant information from the vector database using RAG.
5. Perform internet search when required by the evaluation workflow.
6. Use MCP Tools to access supported external capabilities.
7. Combine the CV, job requirements, retrieved context, and relevant
external
   information.
8. Evaluate the candidate's compatibility with the job.
9. Generate a structured evaluation result.
10. Store the evaluation in the system.
11. Mark the AI processing task as completed.
Running the Agent as an independent process prevents potentially slow AI
operations from blocking normal Flask requests.
The Agent uses Tavily through `InternetSearchPort` for Job technologies.
The Candidate Evaluation Agent provides an advisory evaluation only.
The final decision to accept or reject a candidate remains with the HR
recruiter.

---

## 11. RAG and Vector Database

Candidate CV snapshot text is chunked and converted into embeddings.
Live storage is `cv_embedding_chunks` in the Supabase Postgres project.
Pytest uses an in-memory vector store.
The Candidate Evaluation Agent uses Retrieval-Augmented Generation (RAG)
to retrieve relevant
information before generating its evaluation.
The basic RAG flow is:
```text
CV / Recruitment Information
            │
            ▼
      Text Extraction
            │
            ▼
         Chunking
            │
            ▼
        Embeddings
            │
            ▼
      Vector Database
            │
            ▼
    Similarity Retrieval
            │
            ▼
         AI Agent
            │
            ▼
     AI Evaluation
```
The relational database and vector database have different
responsibilities.
The relational database stores transactional system data.
The vector database supports semantic retrieval for AI processing.

---

## 12. MCP and External Tools

External capabilities required by the Candidate Evaluation Agent are
accessed
through MCP where appropriate.
MCP provides a standardized interface between the Agent and external
tools or
services.
The agent toolset includes two custom MCP tools:
- `get_github_portfolio` lists public repositories for the snapshot-approved
GitHub profile.
- `inspect_github_repository` inspects one public repository from that
same profile and returns source URLs, with explicit uncertainty.
Both tools are exposed by a local FastMCP server and called through an
MCP client. The model cannot choose a different username. The server has
no database credentials. Missing consent, a missing or ambiguous GitHub
URL, a private repository, or a GitHub API failure skips GitHub analysis
and does not fail the evaluation or reduce the score by itself.
GitHub evidence uses `source: github_mcp`. It is not CV or RAG evidence.
Repository ownership is not treated as authorship or professional competence.
These tools were written with the official Python MCP SDK (`mcp` 1.30.0).
That does not by itself satisfy a named "MCP Studio" product. That course
wording remains pending lecturer confirmation.
Internet search stays on Tavily through `InternetSearchPort`.
All external tool results are supporting information for the AI
evaluation.
They do not replace the Recruiter session's final hiring decision.

---

## 13. Authentication and Authorization

The system uses session-mode authorization.
There is one User account. Login selects a mode:
- candidate
- recruiter
Authentication verifies the identity of the User.
Authorization uses the server-side session (`user_id` and `mode`).
Frontend mode selection is never trusted as authorization.
Examples:
- A Candidate session cannot create jobs.
- A Candidate session cannot view applications belonging to other users.
- A Recruiter session can create and manage jobs.
- A Recruiter session can review applications.
- A Recruiter session can view AI evaluations.
- A Recruiter session can accept or reject applications.
- An authenticated User switches mode in-app with `POST /auth/mode`. No new login is needed.
The login screen remembers the last selected mode as a client-side UX
preference only. Remember Me is a separate concept.

---

## 14. Runtime Flow -- Candidate Application

The main application submission flow is:
```text
Candidate
    │
    │ Select Job
    ▼
Web Client
    │
    │ Save current CV (F-004), then Submit Application
    ▼
Flask Controller
    │
    ▼
SubmitApplicationCommand
    │
    ├──────── Snapshot current CV onto Application
    │
    └──────── Create ApplicationSubmitted Event
    │
    ▼
Cloud Database
```
After the application is stored, it becomes available for processing by
the AI Agent.

---

## 15. Runtime Flow -- AI Evaluation

The AI evaluation flow is:
```text
Cloud Database
      │
      │ Application waiting for evaluation
      ▼
Candidate Evaluation Agent
(Deep Agent / Independent Process)
      │
      ├──── Read Job Requirements
      │
      ├──── Read CV Content
      │
      ├──── Query Vector Database using RAG
      │
      ├──── Perform Internet Search
      │
      └──── Use the two FastMCP GitHub tools when the snapshot allows it
      │
      ▼
AI Evaluation
      │
      ▼
CompleteAiEvaluationCommand
      │
      ├──── Save Evaluation
      │
      └──── Create AIEvaluationCompleted Event
      ▼
Cloud Database
      │
      ▼
Recruiter session can view the evaluation
```

---

## 16. Project structure

The repository layout that matches the working tree:

```text
.
├── SPEC.md, ARCHITECTURE.md, FEATURES.md, TESTS.md, TASKS.md, README.md
├── requirements.txt
├── .env.example
├── config/approved_ai_models.yaml
├── migrations/versions/          001 through 007
├── scripts/live_isolated_e2e_evaluation.py
├── .cursor/rules/ and .cursor/skills/recruitment-feature-implementation/
├── .agents/skills/tdd/
├── backend/app/                  controllers, models, commands, queries, events, rag
├── backend/tests/
├── backend/wsgi.py
├── frontend/                     React + TypeScript + Vite
└── agent/                        worker.py, evaluation_agent.py, mcp/, tools/
```

There is no `backend/app/views/` or `backend/app/services/` package.
RAG lives in `backend/app/rag/`. The GitHub MCP server lives in
`agent/mcp/`.

The root specification documents stay at the repository root.
Backend tests stay under `backend/tests/`.
The `agent/` package is the independent Candidate Evaluation worker.
------------------------------------------------------------------------
## 17. Architectural Decisions
### AD-001 -- Flask as Application Server
Flask is used as the application server because it is required by the
project specification.
### AD-002 -- MVC for Backend Organization
MVC separates request handling, domain/data responsibilities, and
presentation responsibilities.
This helps keep the Flask application modular and understandable.
### AD-003 -- CQRS for Read/Write Separation
Commands and Queries are separated so that operations that change system
state are clearly separated from operations that only retrieve
information.
### AD-004 -- Independent Deep Agent for Candidate Evaluation
Candidate evaluation is implemented using a Deep Agent infrastructure
and runs in an independent process.
AI operations may take longer than normal web requests and may depend on
RAG, internet search, and external tools. Keeping this processing
outside the Flask request lifecycle prevents AI evaluation from blocking
normal application requests.
### AD-005 -- Relational data and vector retrieval

Transactional application data is stored in relational tables.
CV snapshot embeddings are stored in `cv_embedding_chunks` and reached
through the `VectorStore` port. On Supabase that table is pgvector in
the same Postgres project. Pytest uses an in-memory vector store.
The two responsibilities stay separate. The vector store is not the
source of truth for Users, Jobs, Applications, or decisions.
### AD-006 -- Append-only domain event log

The course text asks for Event Sourcing. The implementation appends
domain events and keeps current state in relational tables. It does
not replay events. Section 9 describes the mechanism. Whether the
course wording is satisfied is pending lecturer clarification, not a
new feature.
### AD-007 -- FastMCP GitHub tools

External GitHub reads used by the Candidate Evaluation Agent go through
MCP.
The two tools are `get_github_portfolio` and
`inspect_github_repository`, built with FastMCP and called by the
worker through the official Python MCP SDK.
"MCP Studio" remains an unresolved course label. No Studio product was
used. A lecturer still needs to confirm whether FastMCP plus the SDK
satisfies that wording. That confirmation is not a build task.
### AD-008 -- AI as Decision Support
The Candidate Evaluation Agent provides an evaluation and
recommendation.
It does not automatically make the final hiring decision.
The final decision remains the responsibility of an authenticated Recruiter session.
------------------------------------------------------------------------
## 18. Architecture Constraints
The implementation must:
-   Use Flask as the application server.
-   Follow MVC and CQRS principles.
-   Store primary application data in a cloud-hosted database.
-   Persist important domain events in the append-only log described in
    section 9. The course text calls this Event Sourcing. Full replay
    is not implemented, and that interpretation is pending lecturer
    clarification.
-   Run the Candidate Evaluation Agent as an independent process.
-   Implement the Candidate Evaluation Agent using a Deep Agent
    infrastructure.
-   Embed CV content into a vector database.
-   Support semantic retrieval and candidate-job matching using RAG.
-   Include internet search as part of the AI evaluation workflow.
-   Support external services through MCP where appropriate.
-   Include at least two custom MCP tools. The implemented tools are
    `get_github_portfolio` and `inspect_github_repository` on FastMCP.
    A named MCP Studio product was not used. That label is pending
    lecturer clarification.
-   Support Candidate and Recruiter as login modes of one User account.
-   Keep AI evaluation advisory and leave the final hiring decision to
    an authenticated Recruiter session.
-   Maintain the source code in a GitHub repository.
-   Follow the project specification defined in `SPEC.md`.
------------------------------------------------------------------------
## 19. Open Technical Decisions
Selected during implementation:
-   Cloud relational database: Supabase PostgreSQL.
-   Vector database: the same Supabase Postgres project with pgvector,
    accessed through a dedicated `VectorStore` port and
    `cv_embedding_chunks` table.
-   Authentication: Flask server-side sessions.
-   AI model/provider: Google Gemini free tier. Live chat and
    embedding model ids are read only from environment variables
    (`GEMINI_CHAT_MODEL`, `GEMINI_CHAT_FALLBACK_MODELS`,
    `GEMINI_EMBEDDING_MODEL`, `GEMINI_EMBEDDING_DIMENSIONS`).
    Application code does not hard-code model ids. Chat model ids
    must appear in the version-controlled approved-model file
    (`config/approved_ai_models.yaml`). That list is a manually
    maintained safety control, not a guarantee of current pricing
    or availability. Missing or empty
    `GEMINI_CHAT_FALLBACK_MODELS` disables fallback. Transient HTTP
    502/503/504 availability errors restart a fresh Deep Agent with
    the next configured fallback model inside the same claimed
    evaluation. Changing the primary chat model, fallback list, or
    approved-model file requires restarting the worker.
-   Embedding model: configured as `GEMINI_EMBEDDING_MODEL` with
    `GEMINI_EMBEDDING_DIMENSIONS` (documented example:
    `gemini-embedding-001` at 768 dimensions, L2-normalized).
    Indexing and retrieval use the same configured dimension.
    Changing the embedding model or dimension after vectors exist
    requires re-embedding those chunks. Do not mix embeddings from
    different models or dimensions.
-   Gemini Free Tier may use prompts to improve Google products.
    Do not send real CV data to live providers.
-   Internet search provider: Tavily, through `InternetSearchPort`,
    for Job technologies only.
-   Deep Agent library: `deepagents` (`create_deep_agent`), run by
    `python -m agent.worker`.
-   MCP tools: `get_github_portfolio` and `inspect_github_repository`,
    exposed by a local FastMCP server, public `api.github.com` only,
    no token, no clone, and no code execution. The approved profile URL
    and explicit consent are copied onto the Application snapshot and
    the `AiEvaluation` row. The MCP server does not receive database
    credentials.

Pending lecturer clarification, not new features:

-   Whether "Event Sourcing" requires replay. The implementation is an
    append-only `domain_events` log plus relational current-state
    tables. There is no replay engine.
-   Whether "developed using MCP Studio" means a specific product.
    The implementation uses FastMCP and the official Python MCP SDK.
    No Studio product was used.

The frontend is React with TypeScript and Vite.

These clarifications do not authorize extra product scope. The
implementation above stays inside `SPEC.md`.
