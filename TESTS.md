\# AI Recruitment System -- Test Specification

\*\*Status:\*\* Draft  

\*\*Related Documents:\*\* \`SPEC.md\`, \`ARCHITECTURE.md\`,
\`FEATURES.md\`

---

\## 1. Purpose

This document defines the testing strategy and the main test scenarios
for

the AI Recruitment System.

The purpose of testing is to verify that:

\- Functional requirements are implemented correctly.

\- Each feature satisfies its acceptance criteria.

\- Authentication and role-based authorization are enforced.

\- Application data is stored correctly.

\- Important domain events are persisted.

\- The AI Agent operates independently from the Flask request lifecycle.

\- RAG and vector retrieval work as expected.

\- AI evaluations are stored and available to HR.

\- Failures in AI or external services do not corrupt core application
data.

Tests should be developed incrementally together with the corresponding

features.

---

\## 2. Testing Strategy

The project uses multiple levels of testing.

\### 2.1 Unit Tests

Unit tests verify individual pieces of application logic in isolation.

Examples:

\- Business rules.

\- Command validation.

\- Query behavior.

\- CV validation.

\- Application status rules.

\- Authorization logic.

---

\### 2.2 Integration Tests

Integration tests verify that multiple components work correctly
together.

Examples:

\- Flask endpoint with database persistence.

\- Application submission with domain event creation.

\- AI evaluation with database persistence.

\- Vector retrieval with the AI Agent.

\- MCP Tool integration.

---

\### 2.3 API Tests

API tests verify Flask endpoint behavior.

They verify:

\- Valid requests.

\- Invalid requests.

\- Authentication.

\- Authorization.

\- Response status.

\- Response data.

---

\### 2.4 End-to-End Tests

End-to-End tests verify complete user workflows across multiple
components.

The main End-to-End workflow is:

\`\`\`text

HR creates a Job

        ↓

Candidate finds the Job

        ↓

Candidate uploads a CV

        ↓

Candidate applies

        ↓

Deep Agent evaluates the Application using RAG, internet search, and MCP
Tools

        ↓

HR reviews the Candidate and AI Evaluation

        ↓

HR accepts or rejects the Application

        ↓

Candidate sees the updated status

\`\`\`

---

\## 3. Test Development Approach

Where practical, automated tests should be written before the
corresponding

feature implementation.

The preferred development cycle is:

\`\`\`text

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

\`\`\`

A completed feature should not break tests belonging to previously
completed

features.

---

\## 4. Test Environment

Backend automated tests will use \`pytest\`.

Tests should:

\- Use isolated test data.

\- Avoid dependency on production data.

\- Be repeatable.

\- Clean up or isolate created data.

\- Mock external services when testing internal application logic.

External AI providers, internet-search services, and MCP services may be
mocked

during unit and application integration testing.

Dedicated integration tests may use real external services when
necessary.

---

\# 5. Feature Test Scenarios

---

\## F-001 -- Authentication & Role-Based Access

\### T-001 -- Successful Login

\*\*Given:\*\* A registered user exists.

\*\*When:\*\* The user submits valid credentials.

\*\*Then:\*\* The user is authenticated and receives access according to
their role.

---

\### T-002 -- Invalid Login

\*\*Given:\*\* Invalid credentials are provided.

\*\*When:\*\* A login attempt is submitted.

\*\*Then:\*\* Authentication is rejected and protected functionality
remains

inaccessible.

---

\### T-003 -- Candidate Cannot Access HR Functionality

\*\*Given:\*\* An authenticated Candidate.

\*\*When:\*\* The Candidate attempts to access HR-only functionality.

\*\*Then:\*\* Access is denied.

---

\### T-004 -- HR Access

\*\*Given:\*\* An authenticated HR Recruiter.

\*\*When:\*\* The recruiter accesses authorized HR functionality.

\*\*Then:\*\* Access is allowed.

---

\## F-002 -- Job Management

\### T-005 -- Create Valid Job

\*\*Given:\*\* An authenticated HR Recruiter.

\*\*When:\*\* Valid job information is submitted.

\*\*Then:\*\*

\- The Job is created.

\- The Job is stored in the database.

\- A \`JobCreated\` event is recorded.

---

\### T-006 -- Unauthorized Job Creation

\*\*Given:\*\* An authenticated Candidate.

\*\*When:\*\* The Candidate attempts to create a Job.

\*\*Then:\*\* The request is rejected.

---

\### T-007 -- Missing Required Job Information

\*\*Given:\*\* An authenticated HR Recruiter.

\*\*When:\*\* Required Job information is missing.

\*\*Then:\*\* The Job is not created and a validation error is returned.

---

\## F-003 -- Job Discovery

\### T-008 -- View Available Jobs

\*\*Given:\*\* Open Jobs exist.

\*\*When:\*\* A Candidate requests the available Jobs.

\*\*Then:\*\* The open Jobs are returned.

---

\### T-009 -- Search Jobs

\*\*Given:\*\* Multiple Jobs exist.

\*\*When:\*\* A Candidate searches using relevant Job information.

\*\*Then:\*\* Matching Jobs are returned.

---

\### T-010 -- View Job Details

\*\*Given:\*\* A Job exists.

\*\*When:\*\* A Candidate selects the Job.

\*\*Then:\*\* The Job description and requirements are displayed.

---

\### T-011 -- Closed Job Cannot Receive Applications

\*\*Given:\*\* A Job is closed.

\*\*When:\*\* A Candidate attempts to apply.

\*\*Then:\*\* The Application is rejected.

---

\## F-004 -- CV Management

\### T-012 -- Upload Valid CV

\*\*Given:\*\* An authenticated Candidate has a valid PDF CV.

\*\*When:\*\* The Candidate uploads the CV.

\*\*Then:\*\*

\- The CV information is stored.

\- Readable text is extracted successfully.

---

\### T-013 -- Unsupported CV Format

\*\*Given:\*\* A Candidate selects an unsupported file type.

\*\*When:\*\* The Candidate attempts to upload it.

\*\*Then:\*\* The file is rejected.

---

\### T-014 -- Unreadable PDF

\*\*Given:\*\* A PDF contains no extractable readable text.

\*\*When:\*\* The system processes the CV.

\*\*Then:\*\*

\- CV processing fails safely.

\- The Candidate receives an appropriate error.

\- No invalid CV is used for AI evaluation.

---

\### T-015 -- Missing CV

\*\*Given:\*\* A CV is required for an Application.

\*\*When:\*\* The Candidate attempts to apply without a valid CV.

\*\*Then:\*\* The Application is rejected.

---

\## F-005 -- Job Application

\### T-016 -- Successful Application

\*\*Given:\*\*

\- An authenticated Candidate.

\- An open Job.

\- A valid CV.

\*\*When:\*\* The Candidate submits an Application.

\*\*Then:\*\*

\- The Application is stored.

\- It is associated with the correct Candidate.

\- It is associated with the correct Job.

\- It references the correct CV.

\- An \`ApplicationSubmitted\` event is recorded.

---

\### T-017 -- Apply to Nonexistent Job

\*\*Given:\*\* The requested Job does not exist.

\*\*When:\*\* A Candidate attempts to apply.

\*\*Then:\*\* The Application is rejected.

---

\### T-018 -- Apply to Closed Job

\*\*Given:\*\* A Job exists but is closed.

\*\*When:\*\* A Candidate attempts to apply.

\*\*Then:\*\* The Application is rejected.

---

\### T-019 -- Application Ownership

\*\*Given:\*\* Multiple Candidates exist.

\*\*When:\*\* Candidate A submits an Application.

\*\*Then:\*\* The Application belongs only to Candidate A.

---

\## F-006 -- Candidate Application Tracking

\### T-020 -- View Own Applications

\*\*Given:\*\* A Candidate has submitted Applications.

\*\*When:\*\* The Candidate opens the Applications area.

\*\*Then:\*\* Their Applications and current statuses are displayed.

---

\### T-021 -- Application Privacy

\*\*Given:\*\* Candidate A and Candidate B have different Applications.

\*\*When:\*\* Candidate A requests their Applications.

\*\*Then:\*\* Candidate B's Applications are not returned.

---

\### T-022 -- Updated Application Status

\*\*Given:\*\* HR has changed the status of an Application.

\*\*When:\*\* The Candidate views their Applications.

\*\*Then:\*\* The updated status is displayed.

---

\## F-007 -- HR Applicant Management

\### T-023 -- View Applicants for Job

\*\*Given:\*\* A Job has Applications.

\*\*When:\*\* HR opens the applicant list for that Job.

\*\*Then:\*\* The Applicants are displayed in a table.

---

\### T-024 -- View Applicant Details

\*\*Given:\*\* An Application exists.

\*\*When:\*\* HR selects the Application.

\*\*Then:\*\* Candidate and CV information is displayed.

---

\### T-025 -- Unauthorized Applicant Access

\*\*Given:\*\* A Candidate is authenticated.

\*\*When:\*\* The Candidate attempts to access HR applicant information.

\*\*Then:\*\* Access is denied.

---

\## F-008 -- AI Candidate Evaluation

\### T-026 -- Successful AI Evaluation

\*\*Given:\*\*

\- A valid Application exists.

\- Extracted CV text is available.

\- Job requirements are available.

\*\*When:\*\* The independent AI Agent processes the Application.

\*\*Then:\*\*

\- Candidate information is analyzed.

\- Job requirements are analyzed.

\- An AI Evaluation is generated.

\- The Evaluation is associated with the correct Application.

\- The Evaluation is stored.

\- An \`AIEvaluationCompleted\` event is recorded.

---

\### T-027 -- RAG Retrieval

\*\*Given:\*\* Relevant embedded CV information exists in the Vector
Database.

\*\*When:\*\* The AI Agent performs semantic retrieval.

\*\*Then:\*\* Relevant information is returned and made available to the

evaluation process.

---

\### T-028 -- AI Processing Failure

\*\*Given:\*\* An Application is waiting for AI evaluation.

\*\*When:\*\* AI processing fails.

\*\*Then:\*\*

\- The Application remains stored.

\- Candidate data remains stored.

\- Job data remains stored.

\- The system records or exposes that evaluation was not completed.

\- The failure does not corrupt existing application data.

---

\### T-029 -- AI Does Not Make Final Hiring Decision

\*\*Given:\*\* The AI Agent completes an Evaluation.

\*\*When:\*\* The Evaluation is stored.

\*\*Then:\*\* The Application is not automatically accepted or rejected.

---

\### T-030 -- Independent Agent Processing

\*\*Given:\*\* The Flask application is serving normal requests.

\*\*When:\*\* The AI Agent processes an Application.

\*\*Then:\*\* The Agent operates independently and the original web
request does

not need to remain open until AI processing completes.

---

\## F-009 -- HR Recruitment Decision

\### T-034 -- Accept Application

\*\*Given:\*\* HR is reviewing a valid Application.

\*\*When:\*\* HR accepts the Application.

\*\*Then:\*\*

\- The Application status is updated.

\- An \`ApplicationAccepted\` event is recorded.

---

\### T-035 -- Reject Application

\*\*Given:\*\* HR is reviewing a valid Application.

\*\*When:\*\* HR rejects the Application.

\*\*Then:\*\*

\- The Application status is updated.

\- An \`ApplicationRejected\` event is recorded.

---

\### T-036 -- Unauthorized Recruitment Decision

\*\*Given:\*\* A Candidate is authenticated.

\*\*When:\*\* The Candidate attempts to accept or reject an Application.

\*\*Then:\*\* The operation is rejected.

---

\### T-037 -- HR May Disagree with AI

\*\*Given:\*\* An AI Evaluation recommends a particular result.

\*\*When:\*\* HR makes a different final decision.

\*\*Then:\*\* The HR decision is stored successfully.

The AI recommendation remains advisory.

---

\## F-010 -- Recruitment Dashboard

\### T-035 -- Display Open Jobs

\*\*Given:\*\* Open and closed Jobs exist.

\*\*When:\*\* HR opens the Dashboard.

\*\*Then:\*\* Open Jobs are correctly displayed.

---

\### T-036 -- Applicant Counts

\*\*Given:\*\* Jobs contain different numbers of Applications.

\*\*When:\*\* HR opens the Dashboard.

\*\*Then:\*\* The correct Applicant count is displayed for each Job.

---

\### T-037 -- Dashboard Query Is Read-Only

\*\*Given:\*\* Recruitment data exists.

\*\*When:\*\* Dashboard information is requested.

\*\*Then:\*\* The Query retrieves information without modifying system
state.

---

\# 6. Architecture Verification

Functional correctness alone is not sufficient.

The implementation must also satisfy the architecture defined in

\`ARCHITECTURE.md\`.

---

\### AT-001 -- CQRS Separation

\*\*Verify that:\*\*

\- State-changing operations use Commands.

\- Read-only operations use Queries.

\- Queries do not modify system state.

---

\### AT-002 -- MVC Separation

\*\*Verify that:\*\*

\- Controllers handle incoming requests.

\- Controllers delegate business operations.

\- Complex business logic is not placed directly inside Controllers.

\- Data/domain responsibilities remain separated from presentation
concerns.

---

\### AT-003 -- Event Persistence

\*\*Verify that important state changes generate the required Domain
Events.\*\*

Examples:

\- \`JobCreated\`

\- \`ApplicationSubmitted\`

\- \`AIEvaluationCompleted\`

\- \`ApplicationAccepted\`

\- \`ApplicationRejected\`

---

\### AT-004 -- Independent AI Agent

\*\*Verify that:\*\*

\- The Agent runs independently from the Flask request lifecycle.

\- Flask can continue serving normal requests while AI evaluation is
running.

---

\### AT-005 -- Relational and Vector Database Separation

\*\*Verify that:\*\*

\- Transactional system data is stored in the relational database.

\- Embeddings are stored in the Vector Database.

\- Vector storage is used for semantic retrieval rather than primary

transactional persistence.

---

\### AT-006 -- MCP Tool Integration

\*\*Verify that:\*\*

\- Required MCP Tools expose their expected interfaces.

\- The AI Agent can invoke the Tools.

\- Tool failure can be handled without corrupting Application data.

---

\# 7. Quality and Failure Scenarios

Quality requirements should be concrete enough to verify.

For the initial project version, the following scenarios are considered

important.

---

\### QS-001 -- Authorization Security

\*\*Context:\*\* Protected Candidate or HR functionality.

\*\*Stimulus:\*\* A user attempts to access functionality not allowed
for their role.

\*\*Expected Response:\*\* Access is denied and protected information is
not

returned.

---

\### QS-002 -- AI Failure Reliability

\*\*Context:\*\* A valid Application has already been stored.

\*\*Stimulus:\*\* AI evaluation fails because of an AI, RAG, or external
service

failure.

\*\*Expected Response:\*\* Core Application, Candidate, Job, and CV data
remain

intact and the evaluation can be identified as incomplete or failed.

---

\### QS-003 -- Data Isolation

\*\*Context:\*\* Multiple Candidates use the system.

\*\*Stimulus:\*\* A Candidate requests their Applications.

\*\*Expected Response:\*\* Only Applications belonging to that
authenticated

Candidate are returned.

---

\### QS-004 -- AI Processing Independence

\*\*Context:\*\* The AI Agent is evaluating an Application.

\*\*Stimulus:\*\* Another user sends a normal web request to Flask.

\*\*Expected Response:\*\* The web request can be processed
independently from the

ongoing AI evaluation.

---

\# 8. End-to-End Acceptance Test

\## E2E-001 -- Complete Recruitment Workflow

\*\*Given:\*\*

\- An HR Recruiter account exists.

\- A Candidate account exists.

\*\*When:\*\*

1\. HR logs in.

2\. HR creates an open Job.

3\. Candidate logs in.

4\. Candidate searches for the Job.

5\. Candidate views the Job details.

6\. Candidate uploads a valid CV.

7\. Candidate submits an Application.

8\. The Application is stored.

9\. The AI Agent processes the Application.

10\. An AI Evaluation is generated and stored.

11\. HR opens the Job Applicants view.

12\. HR opens the Candidate's Application.

13\. HR reviews the CV and AI Evaluation.

14\. HR accepts or rejects the Application.

15\. Candidate views the Application status.

\*\*Then:\*\*

\- The complete recruitment workflow succeeds.

\- Required information is persisted correctly.

\- Required Domain Events are recorded.

\- The AI Evaluation is available to HR.

\- AI does not make the final hiring decision.

\- The HR decision is stored.

\- The Candidate sees the updated Application status.

---

\# 9. Test Traceability

Tests should remain traceable to Features and requirements.

Example:

\`\`\`text

F-005 Job Application

        │

        ├── T-016 Successful Application

        ├── T-017 Nonexistent Job

        ├── T-018 Closed Job

        └── T-019 Application Ownership

\`\`\`

Architecture tests use the \`AT\` prefix.

Quality scenarios use the \`QS\` prefix.

End-to-End tests use the \`E2E\` prefix.

This naming convention allows developers and AI coding agents to
understand

what requirement each test validates.

---

\# 10. Feature Completion Criteria

A Feature is considered complete when:

1\. Its Acceptance Criteria from \`FEATURES.md\` are satisfied.

2\. Relevant automated tests pass.

3\. Required authorization rules are verified.

4\. Required data is persisted correctly.

5\. Required Domain Events are generated.

6\. The implementation follows \`ARCHITECTURE.md\`.

7\. Previously completed Feature tests continue to pass.

The complete system is ready for final validation when the End-to-End

recruitment workflow passes successfully.

---

\# 11. Testing Principle

Testing is part of development rather than only a final project phase.

The preferred workflow for each Feature is:

\`\`\`text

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

\`\`\`

The implementation should always be validated against the documented

requirements rather than only against whether the application appears to
work.
