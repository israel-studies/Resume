# AI Recruitment System -- Features

**Status:** Feature definitions, with implementation notes as of 2026-10-25
**Related Documents:** `SPEC.md`, `ARCHITECTURE.md`

F-001 through F-010 are present in the working tree. Where the code is
more specific than the original flow, the note is in that feature.
Course wording for Event Sourcing and MCP Studio is in `SPEC.md`
section 11. This file does not add new product requirements.

---

## 1. Purpose

This document defines the main features of the AI Recruitment System.
Each feature describes:
- The users involved.
- The purpose of the feature.
- Main inputs and outputs.
- Main workflow.
- Business rules.
- Relevant data.
- Acceptance criteria.
The features are designed to be implemented incrementally and
independently
where possible.

---

# F-001 -- Authentication and Login Modes

## Purpose

Allow a user to register one account and log in as Candidate or
Recruiter. Access is determined by the authenticated session mode, not
by a permanent account role.

## Actors

- User in Candidate mode
- User in Recruiter mode

## Input

- User registration information.
- Email.
- Password.
- Selected login mode (Candidate or Recruiter).

## Main Flow

1. A user registers one shared account.
2. The system validates the registration information.
3. A normal User account is created without a permanent role.
4. The login screen shows a Candidate / Recruiter selector.
5. Candidate is selected by default on a first visit.
6. The last selected mode may be remembered as a client-side UX
preference only.
7. Remember Me is a separate setting from last-mode preference.
8. The user logs in with the same credentials and a selected mode.
9. The backend creates a session with user_id and mode.
10. The user is taken to the matching Candidate or Recruiter
interface.
11. An authenticated User can switch mode from the sidebar (`POST /auth/mode`) without a new login.

## Output

An authenticated server-side session containing user_id and mode.

## Business Rules

- Email addresses must uniquely identify users.
- A password must be at least 8 characters.
- A user must be authenticated before accessing protected
functionality.
- A Candidate session cannot access Recruiter-only functionality.
- A Recruiter session cannot access another user's Candidate-only
private Application data.
- Frontend mode values must never be trusted as authorization.
- The sidebar offers an in-app mode switch next to logout.
- Every registered user may choose Recruiter mode in the current MVP.

## Main Data

- User
- Authenticated session mode
- Last-mode UX preference (client-side)

## Acceptance Criteria

- Shared registration creates one normal User account.
- The same credentials can log in as Candidate or Recruiter.
- Candidate is the first-time default login mode.
- Last selected mode is remembered only as a UX preference.
- Remember Me is separate from last-mode preference.
- Selected mode is stored in the server-side session.
- Candidate and Recruiter sessions cannot access each other's
restricted operations.
- Frontend manipulation cannot bypass backend authorization.
- Logout invalidates the session.
- Changing mode requires logout and a new login.
- Candidate and Recruiter lead to different interfaces.

---

# F-002 -- Job Management

## Purpose

Allow Recruiters to create and manage job openings.

## Actor

- Recruiter

## Input

Job information such as:
- Job title.
- Description.
- Requirements.
- Location.
- Job status.

## Main Flow

1. The Recruiter opens the job management area.
2. The recruiter creates a new job.
3. The recruiter enters the job information and requirements.
4. The system validates the information.
5. The job is stored in the database.
6. The job becomes available according to its status.

## Output

A stored job opening that can be displayed to candidates.

## Business Rules

- Only Recruiters can create and manage jobs.
- A recruiter can manage only jobs they own.
- A job must contain title, description, requirements, and location
before it can be published.
- A recruiter can edit, close, and reopen an owned job.
- Closed jobs cannot receive new applications.

## Main Data

- Job
- Recruiter
- Job Status

## Acceptance Criteria

- A Recruiter can create a valid job.
- The created job is stored in the system.
- A Recruiter can list, view, edit, close, and reopen owned jobs.
- A Recruiter cannot access another user's jobs.
- Available jobs can later be viewed by candidates.
- Unauthorized users cannot create jobs.

---

# F-003 -- Job Discovery

## Purpose

Allow Candidates to find available jobs and review their details.

## Actor

- Candidate

## Input

Optional search criteria and selected job.

## Main Flow

1. The Candidate opens the jobs page.
2. The system retrieves available jobs.
3. The Candidate may search or browse the available jobs.
4. The Candidate selects a job.
5. The system displays the job details and requirements.

## Output

A list of available jobs and detailed information about a selected job.

## Business Rules

- Candidates can discover only Jobs whose status is open.
- Closed or missing Jobs are not listed and are not retrievable as
available Candidate Jobs.
- Search is a deterministic SQL text match across title, location,
description, and requirements. It is not semantic or AI search.
- Candidates cannot create, edit, close, or reopen Jobs.
- Applying to a Job belongs to F-005. Closed Jobs cannot receive new
applications, and existing submitted snapshots cannot be updated after
the Job is closed.

## Main Data

- Job
- Job Status

## Acceptance Criteria

- A Candidate can view available open Jobs.
- A Candidate can search open Jobs by title, location, description, or
requirements.
- A Candidate can select an open Job and view its details.
- Closed or unavailable Jobs cannot be submitted as new applications.
This apply-rejection behavior is implemented in F-005.

---

# F-004 -- CV Management

## Purpose

Allow Candidates to maintain one current CV and store its readable text
for later application and AI processing.

## Actor

- Candidate

## Input

- A PDF or DOCX file, or pasted CV text.

## Main Flow

1. The Candidate opens קורות החיים.
2. The Candidate uploads a PDF/DOCX file or pastes CV text.
3. The system validates the input and extracts or stores readable text.
4. Original files are stored in private object storage. Extracted or
pasted text is stored in PostgreSQL.
5. The Candidate can view, replace, or delete the current CV.

## Output

One current CV per Candidate, with readable text.

## Business Rules

- Each Candidate has at most one current CV.
- Supported files are PDF and DOCX. Unsupported types are rejected.
- Pasted text is stored as the CV text. No original file is required.
- A file CV must contain extractable text.
- Replace updates the current CV. After PostgreSQL commit succeeds,
the previous storage object is deleted best-effort. Cleanup failure
does not fail the new CV.
- Delete removes the current CV row first (PostgreSQL is source of
truth), then best-effort deletes the storage object.
- Later Applications must snapshot this CV. Replace/delete of the
current CV must not change an already submitted application. Snapshots
are implemented in F-005.
- The CV screen explains, in Hebrew, that a public GitHub profile link
in the CV can be analyzed only with explicit consent. The consent
checkbox is optional and unchecked. Saving or applying without consent
still succeeds. Consent is stored on the current CV and copied onto
a new or updated Application snapshot. A later profile edit does not
rewrite an existing snapshot. `PUT /candidate/cv/github-consent`
updates the current CV only and appends `GithubAnalysisConsentUpdated`
when the value changes.
- CV management does not write embeddings. The AI worker chunks and
embeds the Application snapshot.
- A Candidate can only manage their own CV. Authorization uses the
server-side session.

## Main Data

- Candidate
- CV
- Extracted CV Text

## Acceptance Criteria

- A Candidate can upload a valid PDF or DOCX CV.
- A Candidate can save pasted CV text.
- Unsupported formats are rejected.
- The system extracts readable text from a valid file CV.
- The user receives an error if the document cannot be processed.
- A Candidate can view, replace, and delete the current CV.

---

# F-005 -- Job Application

## Purpose

Allow a Candidate to submit exactly one application for an open job,
using a snapshot of the current CV.

## Actor

- Candidate

## Input

- Authenticated Candidate session.
- Selected Job.
- The Candidate's current CV.

## Main Flow

1. The Candidate selects an open job.
2. The Candidate must already have a current CV. Apply does not upload
a file.
3. The Candidate submits the application.
4. The system validates the request using the server-side session.
5. `SubmitApplicationCommand` is executed.
6. The application stores an independent CV snapshot and
`status=submitted`.
7. An `ApplicationSubmitted` domain event is created.
8. The application is stored for later AI evaluation. This feature
does not start the AI Agent.
9. While the Application is `submitted` and the Job is still
`open`, the Candidate may explicitly update the snapshot from the
current CV via `UpdateApplicationCvCommand`.

## Output

A stored job application with a CV snapshot independent of the mutable
profile CV.

## Business Rules

- The Candidate must be authenticated. Candidate identity comes from
the session only.
- A current CV is required. Missing CV rejects the application
(T-033).
- The selected job must exist and be open to receive a new
application.
- Each Candidate may have at most one Application per Job. A second
submit is rejected and does not insert another row.
- The application snapshots the current CV text and, for a file CV, an
Application-owned Storage copy. Later replace or delete of the profile
CV must not change an already submitted application.
- A Candidate may update that snapshot only when both are true: the
Application status is `submitted`, and the related Job is still
`open`.
- Once the Recruiter closes the Job: no new Applications may be
submitted; existing Applications remain stored and viewable; Candidates
may no longer update their submitted CV snapshot.
- Accepted or rejected Applications remain non-editable. Those
statuses are reserved for F-009 and are not written here.
- `submitted_cv_updated_at` is the later stale-evaluation hook. This
feature does not create AI evaluations.
- The application must belong to the authenticated Candidate. Another
Candidate requesting it receives 404.

## Main Data

- Candidate
- Job
- CV
- Application
- Domain Event

## Acceptance Criteria

- A Candidate can submit a valid application to an open Job when a
current CV exists.
- The application is associated with the correct Candidate and Job.
- Missing CV, missing Job, closed Job, and duplicate submit are
rejected.
- Profile CV replace does not change an existing Application snapshot.
- An explicit snapshot update copies the current CV only while the
Application is submitted and the Job is open.
- A successful submission creates an `ApplicationSubmitted` event.
An explicit snapshot update creates an `ApplicationCvUpdated` event.

---

# F-006 -- Candidate Application Tracking

## Purpose

Allow Candidates to view and manage their own Applications, including
withdraw and re-submit on the same Candidate+Job row.

## Actor

- Candidate

## Input

Authenticated Candidate session.

## Main Flow

1. The Candidate opens המועמדויות שלי.
2. `ListCandidateApplicationsQuery` returns Applications owned by
the session user, including withdrawn rows and Applications whose Job
is now closed.
3. The Candidate may withdraw a `submitted` Application
(`WithdrawApplicationCommand`). The row and CV snapshot remain.
4. If the Application is `withdrawn` and the Job is still open, the
Candidate may re-submit on the same row
(`ResubmitApplicationCommand`) using a fresh snapshot of the current
CV.

## Output

The Candidate's Applications with current status and Job information.

## Business Rules

- Candidate identity comes from the server-side session only.
- Candidates can only view or manage their own Applications. Another
Candidate's Application is returned as 404.
- Status values stored on the Application are `submitted`,
`withdrawn`, `accepted`, and `rejected`. The Candidate writes
`submitted` and `withdrawn`, and can re-submit back to `submitted`.
Accept and reject are written only by F-009. The Candidate list shows
the stored status, including a Recruiter decision.
- Withdrawal is allowed while status is `submitted`, even if the Job
is closed. It does not delete the Application or snapshot.
- Re-submit is allowed only while status is `withdrawn` and the Job
is open. It reuses the same unique Candidate+Job row and snapshots the
current CV. Missing CV is rejected with the existing `cv not found`
behavior.
- Closed Jobs remain hidden from Candidate discovery. Historical
Applications still appear on המועמדויות שלי.
- Hebrew display for `withdrawn` is בוטלה על ידך. The stored value
remains `withdrawn`.

## Main Data

- Candidate
- Application
- Job
- Application Status
- Domain Event

## Acceptance Criteria

- A Candidate can view submitted, withdrawn, and closed-Job
Applications they own.
- Each application displays its current stored status.
- A Candidate cannot view another Candidate's applications.
- A Candidate can withdraw a submitted Application and later
re-submit it on the same row while the Job is open.

---

# F-007 -- Recruiter Applicant Management

## Purpose

Allow a Recruiter to review Applications for Jobs they own and inspect
the submitted CV snapshot.

## Actor

- Recruiter

## Input

Authenticated Recruiter session and an owned Job or Application.

## Main Flow

1. The Recruiter opens צפייה במועמדים for an owned Job.
2. `ListOwnedJobApplicationsQuery` returns Applications for that
Job, including withdrawn rows.
3. The Recruiter opens one Application.
4. `GetOwnedJobApplicationQuery` returns Candidate email, Job
context, status, and the Application CV snapshot when access is
allowed.
5. For a file snapshot that is not withdrawn, a dedicated endpoint
mints a short-lived signed URL.

## Output

Applicant list and Application details for an owned Job.

## Business Rules

- Recruiter identity comes from the server-side session. Other
Recruiters receive 404 for Jobs or Applications they do not own.
- The Recruiter sees the Application snapshot, not the Candidate's
current profile CV.
- Candidate identity is email only. No extra profile or contact
fields.
- Withdrawn Applications remain visible as history. Recruiter Hebrew
wording is המועמד הסיר את מועמדותו. The backend does not expose CV
text, file access, signed URL, or storage path while status is
`withdrawn`. After resubmit, access uses the new snapshot.
- Accepted or rejected Applications remain readable. This feature does
not write those statuses. F-009 does.
- The applicants list does not render the AI evaluation. The Application
detail response includes a read-only advisory evaluation for the
current snapshot, and omits it when the Application is `withdrawn`.
Opening the detail does not start an evaluation or change status.

## Main Data

- Job
- Candidate email
- Application
- Application CV snapshot

## Acceptance Criteria

- A Recruiter can view applicants for an owned Job.
- Applicants are displayed in a table or cards.
- A Recruiter can open an Application and view its snapshot when it
is not withdrawn.
- Unauthorized users cannot access Recruiter applicant information.

---

# F-008 -- AI Candidate Evaluation

The independent worker, versioned evaluations, RAG, internet search,
and the two FastMCP GitHub tools are implemented. The owning Recruiter
can read the evaluation for the current snapshot. The tools run only
when that snapshot has explicit consent and one unambiguous GitHub
profile URL. No separate MCP Studio product is used. That course
phrase is pending lecturer clarification (`SPEC.md` section 11).

## Purpose

Evaluate the compatibility between a Candidate and a Job and provide an
advisory evaluation to the Recruiter.

## Actors

- AI Agent
- Recruiter

## Input

- Candidate information.
- CV content.
- Job description.
- Job requirements.
- Relevant retrieved information.

## Main Flow

1. The independent AI Agent detects an application waiting for
evaluation.
2. The Agent loads the Candidate's CV information.
3. The Agent loads the selected Job requirements.
4. Relevant information is retrieved from the Vector Database using
RAG.
5. Internet search may add professional context for Job technologies.
It does not search for the Candidate as a person.
6. When the snapshot allows it, the Agent may call `get_github_portfolio`
and `inspect_github_repository` through the local FastMCP server.
GitHub findings stay separate from CV evidence and do not decide hiring.
A GitHub failure skips that analysis and does not by itself fail the
evaluation or lower the score.
7. The Agent evaluates Candidate-Job compatibility.
8. The Agent generates an evaluation.
9. The evaluation is stored in the system.
10. An `AIEvaluationCompleted` event is recorded when processing
succeeds. Failure and cancellation use their own event types and do
not accept or reject the Application.
11. The owning Recruiter can read the current snapshot's evaluation.
It is marked advisory.

## Output

An AI-generated Candidate-Job compatibility evaluation.

## Business Rules

- The AI evaluation is advisory.
- The AI Agent does not make the final hiring decision.
- The evaluation must be associated with a specific application.
- AI processing must run independently from the main Flask request
process.
- Evaluation failures must not corrupt the application data.

## Main Data

- Application
- Candidate
- Job
- CV
- AI Evaluation
- Vector Data
- Domain Event

## Acceptance Criteria

- A submitted application can be processed by the AI Agent.
- The Agent uses Candidate and Job information during evaluation.
- The Agent can retrieve relevant information using RAG.
- The generated evaluation is stored.
- HR can later retrieve the evaluation.
- The system handles AI evaluation failure without losing the
application.

---

# F-009 -- HR Recruitment Decision

## Purpose

Allow a Recruiter to make the final decision regarding an
application.

## Actor

- Recruiter

## Input

- Selected application.
- Candidate information.
- AI Evaluation.
- HR decision.

## Main Flow

1. The Recruiter opens an application.
2. Candidate and CV information is displayed.
3. The AI evaluation is displayed when available.
4. The recruiter reviews the information.
5. The recruiter accepts or rejects the application.
6. `UpdateApplicationStatusCommand` is executed.
7. The application status is updated.
8. The corresponding domain event is recorded.

## Output

Updated application status.

## Business Rules

- The final recruitment decision belongs to the Recruiter who owns the
Job.
- The AI recommendation does not automatically change application
status. A Recruiter may disagree with the score.
- `POST /recruiter/applications/<id>/status` accepts only `accepted`
or `rejected`, and only while the Application is `submitted`.
- A repeated or conflicting decision, or a decision on a `withdrawn`
Application, is rejected and does not append another decision event.
- A successful decision appends `ApplicationAccepted` or
`ApplicationRejected`.
- Candidate withdrawal cannot overwrite a decision that is already
stored.
- Anonymous, Candidate-mode, and non-owning Recruiter calls are denied.

## Main Data

- Application
- Candidate
- AI Evaluation
- Application Status
- Domain Event

## Acceptance Criteria

- HR can review an application and its AI evaluation.
- HR can accept an application.
- HR can reject an application.
- The new status is stored.
- The relevant decision event is recorded.

---

# F-010 -- Recruitment Dashboard

## Purpose

Provide Recruiters with a high-level overview of recruitment
activity.

## Actor

- Recruiter

## Input

Current recruitment data.

## Main Flow

1. The Recruiter opens `/recruiter`.
2. `GetRecruitmentDashboardQuery` reads the Recruiter's Jobs in one
grouped query.
3. The screen lists every owned Job, including closed Jobs, each with
an applicant count.
4. The count includes `submitted`, `accepted`, and `rejected`
Applications and excludes `withdrawn`.
5. The summary counts only open Jobs and the applicants on those Jobs.
No Candidate details are returned.

## Output

A recruitment overview for the Recruiter.

## Business Rules

- Dashboard information is read-only.
- Dashboard information must reflect current system data.
- Dashboard access is restricted to authorized HR users.
- The applicant count per job includes submitted, accepted, and
rejected applications and excludes withdrawn ones. All of the
Recruiter's jobs are listed, including closed ones; the summary counts
only open jobs and their applicants.

## Main Data

- Job
- Application
- Job Status
- Application Status

## Acceptance Criteria

- HR can open the recruitment dashboard.
- Open jobs are displayed.
- Applicant counts are displayed for each job.
- Dashboard data does not modify system state.

---

## Feature Dependency Overview

The main feature flow is:
```text
F-001 Authentication
        │
        ├──────────────────────────────┐
        │                              │
        ▼                              ▼
F-002 Job Management           F-003 Job Discovery
                                       │
                                       ▼
                               F-004 CV Management
                                       │
                                       ▼
                               F-005 Job Application
                                       │
                         ┌─────────────┴─────────────┐
                         ▼                           ▼
              F-006 Application Tracking    F-008 AI Evaluation
                                                     │
                                                     ▼
                                           F-007 HR Applicant
                                                Management
                                                     │
                                                     ▼
                                           F-009 HR Decision
                                                     │
                                                     ▼
                                           Application Status
F-010 Recruitment Dashboard reads recruitment information across
jobs and applications.
```

---

## Feature Implementation Strategy

Features should be implemented incrementally.
A feature should be considered complete only when:
1. Its required backend behavior is implemented.
2. Its required user interface is implemented.
3. Required data is persisted correctly.
4. Authorization rules are enforced.
5. Relevant automated tests pass.
6. The implementation follows the architecture defined in
`ARCHITECTURE.md`.
The implementation order may be adjusted when technical dependencies
require it.
