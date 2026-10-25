# AI Recruitment System -- System Specification

**Status:** Draft\
**Project Type:** Final Project -- Software Engineering in the AI Era

------------------------------------------------------------------------

## 1. System Overview

The AI Recruitment System is a web-based recruitment platform that
connects job candidates with HR recruiters.

The system allows users in Recruiter mode to publish job openings and
review candidates who apply for them.

Candidates can browse available jobs, upload their CV, and submit
applications.

A Candidate Evaluation Agent, implemented using a Deep Agent
infrastructure and running independently from the Flask application
process, analyzes candidate information and CV content against the
requirements of the selected job.

The evaluation workflow uses semantic retrieval from a Vector Database
through RAG, internet search, and external capabilities exposed through
MCP. The project includes at least two custom MCP Tools developed using
MCP Studio.

That MCP Studio sentence, and the Event Sourcing requirement below,
preserve the course wording. Section 11 records the current
implementation and the two interpretations that still need a lecturer
answer. They are not requests for additional features.

The AI evaluation is intended to assist the recruiter in the
decision-making process. The final decision remains with the HR
recruiter.

------------------------------------------------------------------------

## 2. System Goals

The main goals of the system are:

-   Manage job openings and candidate applications.
-   Allow candidates to upload CV documents and apply for jobs.
-   Allow Recruiter sessions to review applications.
-   Use AI to evaluate candidate-job compatibility.
-   Use CV embeddings and RAG for semantic Candidate-Job retrieval.
-   Use internet search and MCP-based tools as part of the AI evaluation
    workflow.
-   Present recruitment information in a clear dashboard.
-   Assist Recruiter sessions in making informed decisions while keeping the
    final hiring decision with HR.

------------------------------------------------------------------------

## 3. User Identity and Login Modes

The system has one User account type with one set of credentials
(email and password). A registration password MUST be at least 8
characters.

Candidate and Recruiter are not permanent account roles. They are
authenticated usage modes selected at login.

Every registered user may use both modes. There is no company
verification or recruiter-approval process in the current version.

### 3.1 Candidate mode

In a Candidate session, the user can:

-   View available job openings.
-   Search for jobs.
-   View the details of a selected job.
-   Upload a CV.
-   Apply for a job.
-   View the status of submitted applications.

### 3.2 Recruiter mode

In a Recruiter session, the user can:

-   Create job openings.
-   View and manage job openings.
-   View candidates who applied for each job.
-   View candidate details and CV information.
-   View the AI evaluation of each application.
-   Accept or reject an application.
-   View recruitment information through a dashboard.

------------------------------------------------------------------------

## 4. Main User Scenarios

### US-001 -- Login With Mode

As a registered user, I want to log in as Candidate or Recruiter so that
I can use the matching side of the platform.

**Priority:** P1

**Acceptance Scenario:**

Given a registered User, when valid credentials and a selected mode are
submitted, then a server-side session is created with that mode and the
user enters the matching interface. Candidate is the default mode on a
first visit. An authenticated User can switch mode in-app without a new login.

------------------------------------------------------------------------

### US-002 -- Browse Jobs

As a Candidate, I want to browse and search available jobs so that I can
find relevant job opportunities.

**Priority:** P1

**Acceptance Scenario:**

Given a logged-in candidate, when the candidate opens the jobs page,
then the system displays the available job openings.

------------------------------------------------------------------------

### US-003 -- View Job Details

As a Candidate, I want to view the details and requirements of a job so
that I can decide whether to apply.

**Priority:** P1

**Acceptance Scenario:**

Given an available job, when the candidate selects the job, then the
system displays its details and requirements.

------------------------------------------------------------------------

### US-004 -- Upload CV and Apply

As a Candidate, I want to upload my CV and apply for a job so that the
recruiter can evaluate my application.

**Priority:** P1

**Acceptance Scenario:**

Given a logged-in candidate and an available job, when the candidate
uploads a valid CV and submits the application, then the application is
stored and associated with the candidate and job.

------------------------------------------------------------------------

### US-005 -- Create Job

As a Recruiter, I want to create a job opening so that candidates
can apply for it.

**Priority:** P1

**Acceptance Scenario:**

Given a Recruiter session, when the recruiter enters the required
job information, including location, and submits it, then the job
becomes available in the system. The recruiter can later edit, close,
or reopen jobs they own.

------------------------------------------------------------------------

### US-006 -- Review Applications

As a Recruiter, I want to see the candidates who applied for a job
so that I can review their applications.

**Priority:** P1

**Acceptance Scenario:**

Given a job with submitted applications, when the recruiter opens the
job, then the system displays its applicants in a table.

------------------------------------------------------------------------

### US-007 -- AI Candidate Evaluation

As a Recruiter, I want to receive an AI-based evaluation of a
candidate so that I can better assess the candidate's suitability for
the job.

**Priority:** P1

**Acceptance Scenario:**

Given a candidate who applied for a job, when the independent Candidate
Evaluation Agent processes the application using the required Deep
Agent, RAG, internet-search, and MCP capabilities, then the system
stores and displays an advisory evaluation of the candidate's
compatibility with the job requirements.

------------------------------------------------------------------------

### US-008 -- Application Decision

As a Recruiter, I want to accept or reject an application so that I
can manage the recruitment process.

**Priority:** P2

**Acceptance Scenario:**

Given an application under review, when the recruiter accepts or rejects
it, then the application status is updated.

------------------------------------------------------------------------

### US-009 -- Recruitment Dashboard

As a Recruiter, I want to view a dashboard so that I can quickly
understand the current recruitment status.

**Priority:** P2

**Acceptance Scenario:**

Given a Recruiter session, when the recruiter opens the dashboard,
then the system displays open jobs and the number of applicants for each
job.

------------------------------------------------------------------------

## 5. Functional Requirements

-   **FR-001:** The system MUST support shared user registration and
    authentication with one User account. A registration password MUST
    be at least 8 characters.
-   **FR-002:** The system MUST support Candidate and Recruiter as
    login modes of the same account, not as permanent account types.
-   **FR-003:** The system MUST restrict functionality according to the
    authenticated server-side session mode.
-   **FR-004:** The system MUST allow candidates to search and view
    available jobs.
-   **FR-005:** The system MUST allow candidates to view details of a
    selected job.
-   **FR-006:** The system MUST allow candidates to upload a CV.
-   **FR-007:** The system MUST allow candidates to apply for a job
    using a snapshot of their current CV. A Candidate may have at most
    one application per job. A withdrawn application reuses that same
    row when the Candidate re-applies to an open job.
-   **FR-008:** The system MUST associate each application with a
    candidate and a job.
-   **FR-009:** The system MUST allow a Recruiter session to create job
    openings.
-   **FR-010:** The system MUST allow a Recruiter session to view job
    openings and their applicants.
-   **FR-011:** The system MUST display application data in a table.
-   **FR-012:** The system MUST provide a Recruiter dashboard showing
    open jobs and applicant counts for each job.
-   **FR-013:** The system MUST allow a Recruiter session to accept or
    reject applications.
-   **FR-014:** The system MUST process submitted applications using a
    Candidate Evaluation Agent implemented with a Deep Agent
    infrastructure.
-   **FR-015:** The Candidate Evaluation Agent MUST run independently
    from the Flask application process.
-   **FR-016:** The system MUST extract CV content, generate embeddings,
    store them in a Vector Database, and support semantic Candidate-Job
    retrieval using RAG.
-   **FR-017:** The Candidate Evaluation Agent MUST use candidate data,
    CV information, job requirements, RAG-retrieved context, and
    internet search as part of the evaluation workflow.
-   **FR-018:** The system MUST support external AI capabilities through
    MCP where appropriate.
-   **FR-019:** The project MUST include at least two custom MCP Tools
    developed using MCP Studio and integrated with the Candidate
    Evaluation Agent.
-   **FR-020:** The system MUST store the AI evaluation so that it can
    be viewed in a Recruiter session.
-   **FR-021:** The AI evaluation MUST be advisory; the final
    recruitment decision MUST be made by an authenticated Recruiter
    session.
-   **FR-022:** Important state-changing operations MUST persist the
    required Domain Events as part of the project's Event Sourcing
    implementation.

------------------------------------------------------------------------

## 6. CV Requirements

For the initial version of the system:

-   Candidates may provide a CV as a PDF or DOCX file, or by pasting
    text.
-   Each Candidate has at most one current CV, which can be replaced or
    deleted.
-   A CV must be available later when an application requires one.
-   The system must reject unsupported file formats.
-   The system must be able to extract readable text from an uploaded
    file CV before AI processing.
-   Extracted or pasted CV text is stored in PostgreSQL. CV management
    does not write embeddings. The independent AI worker chunks and
    embeds the Application snapshot, then retrieves it through RAG.
-   If text cannot be extracted from a file CV, the system should inform
    the candidate that the document cannot be processed.
-   Original PDF/DOCX files are stored in private cloud object storage.
    PostgreSQL is the source of truth for the current CV.

------------------------------------------------------------------------

## 7. Key Entities

### User

Represents a registered system account (email, password, account data).
Candidate and Recruiter are session modes, not User fields.

### Candidate

Represents candidate-specific recruitment information associated with a
User, not a separate account type.

### Job

Represents a job opening created in a Recruiter session. A Job
includes title, description, requirements, location, status, and the
owning User.

### CV

Represents the CV document uploaded by a candidate, including the
extracted content required for AI processing and semantic retrieval.

### Application

Represents a candidate's application for a specific job.

It connects: - Candidate - Job - CV - Application Status

### AI Evaluation

Represents the Candidate Evaluation Agent's advisory evaluation of an
application and the candidate's compatibility with the job.

### Domain Event

Represents an important state-changing event persisted as part of the
recruitment workflow history.

------------------------------------------------------------------------

## 8. Basic Edge Cases

The initial version will handle essential error scenarios:

-   Invalid login credentials.
-   Registration with a password shorter than 8 characters.
-   Unauthorized access to functionality belonging to another login
    mode.
-   Attempt to apply to a job that does not exist or is no longer open.
-   Missing CV when a CV is required.
-   Unsupported CV file format.
-   CV from which readable text cannot be extracted.
-   AI evaluation failure.
-   RAG or Vector Database retrieval failure.
-   Internet-search failure.
-   MCP Tool failure.

AI, retrieval, search, or external-tool failures must not corrupt or
delete the already stored Candidate, Job, CV, or Application data.

Advanced document validation and complex file-security checks are
outside the scope of the initial version.

------------------------------------------------------------------------

## 9. Success Criteria

The system will be considered successful when the following course
outcomes hold. Section 11 states which outcomes are implemented as
written and which two phrases are waiting for a lecturer interpretation:

-   A registered User can authenticate in Candidate mode and access the
    Candidate area.
-   The same User can authenticate in Recruiter mode and access the
    Recruiter area.
-   A Recruiter session can create job openings.
-   Candidates can search and view job openings and job details.
-   Candidates can upload a CV and submit an application.
-   A Recruiter session can view applicants for a job in a table.
-   CV content can be embedded and retrieved semantically from the
    Vector Database.
-   The Candidate Evaluation Agent is implemented using a Deep Agent
    infrastructure.
-   The Candidate Evaluation Agent runs independently from Flask.
-   The AI evaluation workflow uses RAG and internet search.
-   At least two custom MCP Tools developed using MCP Studio are
    integrated with the Candidate Evaluation Agent.
-   The Candidate Evaluation Agent can process an application and
    generate a stored advisory evaluation.
-   A Recruiter session can view the AI evaluation.
-   A Recruiter session can accept or reject an application.
-   The AI evaluation does not automatically make the final hiring
    decision.
-   Important Domain Events are persisted.
-   The dashboard displays open jobs and the number of applicants for
    each job.

------------------------------------------------------------------------

## 10. Assumptions and Scope

-   The first version is a web application.
-   The system has one User account type and two login modes: Candidate
    and Recruiter.
-   There is no recruiter approval or company verification in the
    current version.
-   CV documents may be uploaded as PDF or DOCX files, or pasted as
    text.
-   Candidates provide their own CV documents.
-   A Recruiter session defines the requirements of each job.
-   The backend application server is Flask.
-   Primary transactional data is stored in a cloud-hosted relational
    database.
-   The system uses MVC and CQRS for backend organization.
-   Important Domain Events are persisted. The course text calls this
    Event Sourcing. The implementation is the append-only log described
    in section 11.
-   CV embeddings are stored in a Vector Database and used through RAG
    for semantic retrieval.
-   Candidate evaluation is performed by an independent Candidate
    Evaluation Agent using a Deep Agent infrastructure.
-   Internet search is part of the candidate evaluation workflow.
-   External capabilities are accessed through MCP where appropriate.
-   At least two custom MCP Tools are required by the course under the
    label MCP Studio. The implementation uses the two FastMCP GitHub
    tools in section 11.
-   AI evaluation assists the recruiter and does not automatically make
    the final hiring decision.
-   The initial version focuses on the core recruitment workflow rather
    than advanced HR functionality.
-   Advanced CV security scanning and complex document validation are
    outside the initial project scope.

------------------------------------------------------------------------

## 11. Course wording and current implementation

Sections 1 through 10 keep the lecturer requirements. This section
says what the working tree actually does. It does not add product
scope.

### Event Sourcing

FR-022 requires important state changes to persist Domain Events as
part of the project's Event Sourcing implementation.

The code appends immutable rows to `domain_events` through
`append_event`. Each row has an event type, aggregate, payload, and an
incrementing `aggregate_version`. Application code does not update or
delete those rows and does not replay them. Current state is stored in
relational tables: `users`, `jobs`, `cvs`, `applications`, and
`ai_evaluations`. CV files live in private object storage. Snapshot
embeddings live in `cv_embedding_chunks`.

Whether an append-only log without replay satisfies the course phrase
"Event Sourcing" is pending lecturer clarification. It is not an open
implementation task.

### MCP Studio

FR-019 requires at least two custom MCP Tools developed using MCP
Studio and integrated with the Candidate Evaluation Agent.

The working tree has two tools, `get_github_portfolio` and
`inspect_github_repository`. They are registered with FastMCP
(`mcp.server.fastmcp.FastMCP`) from the official Python package
`mcp` 1.30.0, and the worker calls them through an MCP client. No
separate MCP Studio product was installed or used.

Whether FastMCP plus the official SDK satisfies "developed using MCP
Studio" is pending lecturer clarification. It is not an open
implementation task.

### Behavior that is more specific than the short requirements

FR-012 asks the dashboard to show open jobs and applicant counts. The
screen lists every Job owned by the Recruiter, including closed Jobs.
Each row has an applicant count for `submitted`, `accepted`, and
`rejected` Applications. `withdrawn` is excluded. The summary counts
only open Jobs and their applicants.

GitHub analysis is optional. It runs only for an Application snapshot
with explicit consent and one unambiguous public profile URL.

### What this section does not change

The AI evaluation stays advisory. Only an authenticated Recruiter
session that owns the Job may accept or reject an Application. The
agent process remains separate from Flask.
