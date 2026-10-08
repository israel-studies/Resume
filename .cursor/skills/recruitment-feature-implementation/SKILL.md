---
name: recruitment-feature-implementation
description: Use when implementing or extending a feature in the AI Recruitment System. Follow the project tasks, requirements, architecture, feature definition, and tests through implementation and validation.
---

# Recruitment Feature Implementation

Use this skill when implementing or extending a feature in the AI Recruitment
System.

The objective is to implement each feature incrementally while preserving the
documented requirements, architecture, testability, and previously working
behavior.

## 1. Identify the Current Task

Start from `TASKS.md`.

Identify:

- Current phase.
- Current task.
- Related feature.
- Referenced documentation sections.
- Dependencies that must already be complete.

Do not automatically implement later tasks or phases.

## 2. Load Relevant Context

Read the sections referenced by the current task.

Use:

- `SPEC.md` for requirements and scope.
- `ARCHITECTURE.md` for architecture and technical boundaries.
- `FEATURES.md` for feature behavior and acceptance criteria.
- `TESTS.md` for planned validation.
- `TASKS.md` for implementation order.

Do not reread every document in full for every small task.

Read additional sections only when necessary to understand dependencies,
resolve uncertainty, or avoid violating the architecture.

## 3. Inspect Existing Code

Before modifying code:

- Locate related existing components.
- Understand the current project structure.
- Check existing Models, Commands, Queries, Controllers, Events and tests.
- Reuse appropriate existing abstractions.
- Avoid duplicate implementations.

Preserve existing working behavior unless a documented requirement requires a
change.

## 4. Determine Expected Behavior

Before implementation, identify:

- Input.
- Expected output.
- Business rules.
- Authorization requirements.
- Persistence requirements.
- Required Domain Events.
- Failure behavior.
- Acceptance criteria.

If an important requirement is ambiguous or conflicts with another project
document, report the conflict before making a significant assumption.

## 5. Plan the Smallest Implementation

Determine the minimum set of changes required for the current task.

Follow `ARCHITECTURE.md`.

For backend development:

- Keep Flask Controllers thin.
- Use Commands for state-changing operations.
- Use Queries for read-only operations.
- Queries must not modify system state.
- Keep business logic outside Controllers when practical.
- Persist required Domain Events.

For AI-related development:

- Keep AI evaluation independent from the Flask request lifecycle.
- Use RAG and vector retrieval where required.
- Use MCP Tools where required.
- Keep AI Candidate Evaluation advisory.
- Never allow the AI Agent to make the final hiring decision.

Avoid unnecessary complexity and unrelated refactoring.

## 6. Prepare Validation

Identify the relevant tests from `TESTS.md`.

Prefer writing or completing relevant automated tests before implementation
when practical.

Tests should primarily verify observable behavior and system outcomes.

`TESTS.md` is the required baseline, not the maximum amount of testing.

Create additional tests when useful for:

- Edge cases.
- Regression risks.
- Authorization.
- Ownership and data isolation.
- Input validation.
- Persistence.
- Error handling.
- Integration behavior.
- Previously uncovered behavior.

## 7. Implement

Implement the current task or explicitly requested scope.

Follow existing project conventions and documented architecture.

Do not:

- Implement unrelated future features.
- Introduce unnecessary frameworks or abstractions.
- Change documented architecture silently.
- Hardcode secrets or credentials.
- Weaken validation to simplify implementation.
- Change requirements merely to make implementation easier.

## 8. Validate

After implementation:

1. Run the relevant documented tests.
2. Fix failures.
3. Run relevant regression tests.
4. Check important failure paths.
5. Verify authorization when applicable.
6. Verify ownership and data isolation when applicable.
7. Verify persistence when applicable.
8. Verify required Domain Events when applicable.
9. Perform additional reasonable verification when useful.

If a bug is discovered and it has a practical test path, use the `tdd` skill
when appropriate.

Do not assume that successful application startup proves that the feature
works.

## 9. Architecture Check

Before declaring the task complete, verify the architectural requirements
relevant to the task.

Check applicable concerns such as:

- MVC separation.
- Thin Controllers.
- CQRS Command/Query separation.
- Domain Event persistence.
- Relational database responsibilities.
- Vector database responsibilities.
- Independent AI Agent processing.
- RAG integration.
- MCP integration.
- Candidate and Recruiter session authorization boundaries.

Do not perform unrelated architecture work merely because it appears in the
project documentation.

## 10. Completion Report

When the task is complete, report:

- Task completed.
- Feature affected.
- Files created.
- Files modified.
- Tests added.
- Tests executed.
- Test results.
- Additional validation performed.
- Any remaining issue, assumption, or decision requiring attention.

Never report a required test as passed unless it was actually executed.

Do not report the task as complete while required tests are failing.

## Workflow Summary

TASKS
  ↓
Relevant Documentation
  ↓
Inspect Existing Code
  ↓
Expected Behavior
  ↓
Small Implementation Plan
  ↓
Tests / Validation
  ↓
Implementation
  ↓
Run Tests
  ↓
Additional Verification
  ↓
Architecture Check
  ↓
Completion Report