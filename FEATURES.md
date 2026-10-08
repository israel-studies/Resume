\# AI Recruitment System -- Features

\*\*Status:\*\* Draft  

\*\*Related Documents:\*\* \`SPEC.md\`, \`ARCHITECTURE.md\`

---

\## 1. Purpose

This document defines the main features of the AI Recruitment System.

Each feature describes:

\- The users involved.

\- The purpose of the feature.

\- Main inputs and outputs.

\- Main workflow.

\- Business rules.

\- Relevant data.

\- Acceptance criteria.

The features are designed to be implemented incrementally and
independently

where possible.

---

\# F-001 -- Authentication & Role-Based Access

\## Purpose

Allow users to register and log in to the system and ensure that each
user

can access only the functionality allowed for their role.

\## Actors

\- Candidate

\- HR Recruiter

\## Input

\- User registration information.

\- Email.

\- Password.

\- User role.

\## Main Flow

1\. A user registers as a Candidate or HR Recruiter.

2\. The system validates the registration information.

3\. The user account is created.

4\. The user logs in using valid credentials.

5\. The system authenticates the user.

6\. The system provides access according to the user's role.

\## Output

An authenticated user session with the appropriate permissions.

\## Business Rules

\- Email addresses must uniquely identify users.

\- A user must be authenticated before accessing protected
functionality.

\- Candidates cannot access HR-only functionality.

\- HR Recruiters cannot perform actions as another user without
authorization.

\## Main Data

\- User

\- Role

\- Authentication information

\## Acceptance Criteria

\- A registered user can log in using valid credentials.

\- Invalid credentials are rejected.

\- Protected functionality requires authentication.

\- Candidate and HR permissions are separated.

---

\# F-002 -- Job Management

\## Purpose

Allow HR Recruiters to create and manage job openings.

\## Actor

\- HR Recruiter

\## Input

Job information such as:

\- Job title.

\- Description.

\- Requirements.

\- Job status.

\## Main Flow

1\. The HR Recruiter opens the job management area.

2\. The recruiter creates a new job.

3\. The recruiter enters the job information and requirements.

4\. The system validates the information.

5\. The job is stored in the database.

6\. The job becomes available according to its status.

\## Output

A stored job opening that can be displayed to candidates.

\## Business Rules

\- Only HR Recruiters can create and manage jobs.

\- A job must contain the required information before it can be
published.

\- Closed jobs cannot receive new applications.

\## Main Data

\- Job

\- HR Recruiter

\- Job Status

\## Acceptance Criteria

\- An HR Recruiter can create a valid job.

\- The created job is stored in the system.

\- Available jobs can later be viewed by candidates.

\- Unauthorized users cannot create jobs.

---

\# F-003 -- Job Discovery

\## Purpose

Allow Candidates to find available jobs and review their details.

\## Actor

\- Candidate

\## Input

Optional search criteria and selected job.

\## Main Flow

1\. The Candidate opens the jobs page.

2\. The system retrieves available jobs.

3\. The Candidate may search or browse the available jobs.

4\. The Candidate selects a job.

5\. The system displays the job details and requirements.

\## Output

A list of available jobs and detailed information about a selected job.

\## Business Rules

\- Candidates should only be able to apply to jobs that are open.

\- Search results should be based on available job information.

\## Main Data

\- Job

\- Job Status

\## Acceptance Criteria

\- A Candidate can view available jobs.

\- A Candidate can search for jobs.

\- A Candidate can select a job and view its details.

\- Closed or unavailable jobs cannot be submitted as new applications.

---

\# F-004 -- CV Management

\## Purpose

Allow Candidates to upload a CV and prepare its content for AI
processing.

\## Actor

\- Candidate

\## Input

\- PDF CV document.

\## Main Flow

1\. The Candidate selects a CV file.

2\. The system validates that a file was provided.

3\. The system verifies that the file format is supported.

4\. The system stores the CV information.

5\. The system extracts readable text from the PDF.

6\. The extracted content becomes available for application and AI
processing.

\## Output

A stored CV with extracted text.

\## Business Rules

\- The initial version supports PDF CV documents.

\- Unsupported file formats are rejected.

\- A CV must contain extractable text to be processed by the AI system.

\- A Candidate can only manage their own CV information.

\## Main Data

\- Candidate

\- CV

\- Extracted CV Text

\## Acceptance Criteria

\- A Candidate can upload a valid PDF CV.

\- Unsupported formats are rejected.

\- The system extracts readable text from a valid CV.

\- The user receives an error if the CV cannot be processed.

---

\# F-005 -- Job Application

\## Purpose

Allow a Candidate to submit an application for a specific job.

\## Actor

\- Candidate

\## Input

\- Candidate.

\- Selected Job.

\- CV.

\## Main Flow

1\. The Candidate selects an open job.

2\. The Candidate chooses or provides a valid CV.

3\. The Candidate submits the application.

4\. The system validates the request.

5\. \`SubmitApplicationCommand\` is executed.

6\. The application is stored in the database.

7\. An \`ApplicationSubmitted\` domain event is created.

8\. The application becomes available for AI evaluation.

\## Output

A stored job application.

\## Business Rules

\- The Candidate must be authenticated.

\- The selected job must exist and be open.

\- A valid CV must be associated with the application.

\- The application must belong to the authenticated Candidate.

\## Main Data

\- Candidate

\- Job

\- CV

\- Application

\- Domain Event

\## Acceptance Criteria

\- A Candidate can submit a valid application.

\- The application is associated with the correct Candidate and Job.

\- Invalid or closed jobs cannot receive new applications.

\- A successful submission creates an \`ApplicationSubmitted\` event.

---

\# F-006 -- Candidate Application Tracking

\## Purpose

Allow Candidates to view the applications they have submitted and their

current status.

\## Actor

\- Candidate

\## Input

Authenticated Candidate.

\## Main Flow

1\. The Candidate opens the applications area.

2\. The system retrieves applications belonging to that Candidate.

3\. The system displays the relevant job and application status.

\## Output

A list of the Candidate's applications and their current statuses.

\## Business Rules

\- Candidates can only view their own applications.

\- Application status must reflect the current state stored by the
system.

\## Main Data

\- Candidate

\- Application

\- Job

\- Application Status

\## Acceptance Criteria

\- A Candidate can view submitted applications.

\- Each application displays its current status.

\- A Candidate cannot view another Candidate's applications.

---

\# F-007 -- HR Applicant Management

\## Purpose

Allow HR Recruiters to review Candidates who applied for a job.

\## Actor

\- HR Recruiter

\## Input

Selected job and application.

\## Main Flow

1\. The HR Recruiter selects a job.

2\. The system retrieves the applications for that job.

3\. The applications are displayed in a table.

4\. The recruiter selects an application.

5\. The system displays Candidate and CV information.

6\. If an AI evaluation exists, it can also be displayed.

\## Output

Applicant information for a selected job.

\## Business Rules

\- Only authorized HR Recruiters can access applicant management
functionality.

\- Applicant information must correspond to the selected job.

\- Candidate information must not be exposed to unauthorized users.

\## Main Data

\- Job

\- Candidate

\- Application

\- CV

\- AI Evaluation

\## Acceptance Criteria

\- HR can view applicants for a job.

\- Applicants are displayed in a table.

\- HR can open an application and view its details.

\- Unauthorized users cannot access HR applicant information.

---

\# F-008 -- AI Candidate Evaluation

\## Purpose

Evaluate the compatibility between a Candidate and a Job and provide an

advisory evaluation to the HR Recruiter.

\## Actors

\- AI Agent

\- HR Recruiter

\## Input

\- Candidate information.

\- CV content.

\- Job description.

\- Job requirements.

\- Relevant retrieved information.

\## Main Flow

1\. The independent AI Agent detects an application waiting for
evaluation.

2\. The Agent loads the Candidate's CV information.

3\. The Agent loads the selected Job requirements.

4\. Relevant information is retrieved from the Vector Database using
RAG.

5\. MCP Tools may be used when external information is required.

6\. The Agent evaluates Candidate-Job compatibility.

7\. The Agent generates an evaluation.

8\. The evaluation is stored in the system.

9\. An \`AIEvaluationCompleted\` event is recorded.

10\. The evaluation becomes available to HR.

\## Output

An AI-generated Candidate-Job compatibility evaluation.

\## Business Rules

\- The AI evaluation is advisory.

\- The AI Agent does not make the final hiring decision.

\- The evaluation must be associated with a specific application.

\- AI processing must run independently from the main Flask request
process.

\- Evaluation failures must not corrupt the application data.

\## Main Data

\- Application

\- Candidate

\- Job

\- CV

\- AI Evaluation

\- Vector Data

\- Domain Event

\## Acceptance Criteria

\- A submitted application can be processed by the AI Agent.

\- The Agent uses Candidate and Job information during evaluation.

\- The Agent can retrieve relevant information using RAG.

\- The generated evaluation is stored.

\- HR can later retrieve the evaluation.

\- The system handles AI evaluation failure without losing the
application.

---

\# F-009 -- HR Recruitment Decision

\## Purpose

Allow an HR Recruiter to make the final decision regarding an
application.

\## Actor

\- HR Recruiter

\## Input

\- Selected application.

\- Candidate information.

\- AI Evaluation.

\- HR decision.

\## Main Flow

1\. The HR Recruiter opens an application.

2\. Candidate and CV information is displayed.

3\. The AI evaluation is displayed when available.

4\. The recruiter reviews the information.

5\. The recruiter accepts or rejects the application.

6\. \`UpdateApplicationStatusCommand\` is executed.

7\. The application status is updated.

8\. The corresponding domain event is recorded.

\## Output

Updated application status.

\## Business Rules

\- The final recruitment decision belongs to the HR Recruiter.

\- The AI recommendation does not automatically change application
status.

\- Only authorized HR Recruiters may accept or reject an application.

\## Main Data

\- Application

\- Candidate

\- AI Evaluation

\- Application Status

\- Domain Event

\## Acceptance Criteria

\- HR can review an application and its AI evaluation.

\- HR can accept an application.

\- HR can reject an application.

\- The new status is stored.

\- The relevant decision event is recorded.

---

\# F-010 -- Recruitment Dashboard

\## Purpose

Provide HR Recruiters with a high-level overview of recruitment
activity.

\## Actor

\- HR Recruiter

\## Input

Current recruitment data.

\## Main Flow

1\. The HR Recruiter opens the dashboard.

2\. The system retrieves recruitment information using queries.

3\. The dashboard displays open jobs.

4\. The dashboard displays the number of applicants for each job.

5\. Additional summary information may be displayed if required.

\## Output

A recruitment overview for the HR Recruiter.

\## Business Rules

\- Dashboard information is read-only.

\- Dashboard information must reflect current system data.

\- Dashboard access is restricted to authorized HR users.

\## Main Data

\- Job

\- Application

\- Job Status

\- Application Status

\## Acceptance Criteria

\- HR can open the recruitment dashboard.

\- Open jobs are displayed.

\- Applicant counts are displayed for each job.

\- Dashboard data does not modify system state.

---

\## Feature Dependency Overview

The main feature flow is:

\`\`\`text

F-001 Authentication

        │

        ├──────────────────────────────┐

        │                              │

        ▼                              ▼

F-002 Job Management           F-003 Job Discovery

                                       │

                                       ▼

                               F-004 CV Management

                                       │

                                       ▼

                               F-005 Job Application

                                       │

                         ┌─────────────┴─────────────┐

                         ▼                           ▼

              F-006 Application Tracking    F-008 AI Evaluation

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

\`\`\`

---

\## Feature Implementation Strategy

Features should be implemented incrementally.

A feature should be considered complete only when:

1\. Its required backend behavior is implemented.

2\. Its required user interface is implemented.

3\. Required data is persisted correctly.

4\. Authorization rules are enforced.

5\. Relevant automated tests pass.

6\. The implementation follows the architecture defined in
\`ARCHITECTURE.md\`.

The implementation order may be adjusted when technical dependencies
require it.
