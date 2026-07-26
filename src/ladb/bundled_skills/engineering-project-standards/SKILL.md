---
name: engineering-project-standards
description: Apply general software engineering standards for project discovery, ownership, dependency direction, change scope, validation, diagnostics, retries, configuration safety, and recoverable workflows. Use when an agent creates, edits, reviews, refactors, initializes, builds, deploys, or diagnoses a software project and no more specific project skill fully defines these boundaries; also use when establishing or auditing project structure and engineering policy.
---

# Engineering Project Standards

Use this skill as a general engineering baseline. Follow explicit user instructions and the
closest project-specific guidance first. Apply only the parts relevant to the current task; do
not force a repository into a new architecture merely because this skill describes one.

## Work Through The Task

1. Resolve the real project root and target files from workspace evidence, repository markers,
   configuration, and nearby instructions. Do not assume the process current directory is the
   business target.
2. Inspect the existing structure, imports, conventions, generated boundaries, runtime
   configuration, and local change state before deciding what to change.
3. Classify the request:
   - Read, explain, review, or diagnose: gather evidence and report; do not mutate.
   - Create, edit, or refactor: identify the owning module and make the smallest coherent change.
   - Build, publish, migrate, or configure: run preflight checks and explain external or
     irreversible effects before execution.
4. State the intended ownership and dependency direction before an architectural change.
5. Preserve unrelated user work, tool-managed files, generated content, and external conventions.
6. Validate in proportion to risk, starting with touched files and expanding only when evidence
   requires it.
7. Report outcomes by stage. Distinguish completed work, failed work, preserved partial state,
   remaining risk, and the next safe action.

## Apply Ownership And Dependency Rules

- Give each file and module one clear owner and responsibility.
- Keep interaction or presentation concerns separate from business rules and infrastructure
  details when the project benefits from those boundaries.
- Keep business rules independent of concrete interfaces, storage engines, transports, and
  vendors. Depend on explicit contracts where substitution or testing matters.
- Prevent lower-level modules from importing higher-level orchestration or presentation code.
  Communicate upward through results, events, callbacks, or injected contracts.
- Keep the dependency graph acyclic, including dependencies between modules at the same level.
- Use a thin assembly boundary to construct dependencies and control lifecycle. Do not place
  business rules there.
- Place code in the lowest-level module that owns its responsibility. Avoid unbounded
  `common`, `shared`, `helpers`, or `utils` dumping grounds.
- Pair initialization, subscription, process startup, and resource acquisition with explicit
  cleanup.
- Isolate generated, vendored, framework-owned, and user-owned files. Do not rename or rewrite
  externally owned content solely to match local style.

For new modules, architectural refactors, dependency-cycle work, or project-structure audits,
read [references/architecture.md](references/architecture.md) completely before editing.

## Control Change Scope

- Make new work conform to the current standard, but do not turn a local task into a repository-wide
  migration unless requested.
- Modify only components implicated by evidence. Do not combine dependency installation,
  configuration rewrites, data repair, and business-code changes without a demonstrated need.
- Treat health and status checks as read-only unless the user requested repair.
- Never invent identity, version, migration, release, or environment values from generic defaults.
- Inspect destination contents before initialization, extraction, generation, or checkout.
- Do not delete, overwrite, auto-merge, or relocate user files to make a workflow succeed without
  explicit authority.
- Update only owned sections of mixed user/tool-managed files and preserve content outside those
  sections.
- Write state and configuration atomically when interruption could leave a corrupt file.

## Validate And Diagnose

- Use the project's existing formatter, linter, tests, validators, and build commands before
  inventing parallel checks.
- Validate touched paths, import resolution, dependency direction, and cycles when applicable.
- Keep generic local validation separate from expensive, remote, or externally visible operations.
- Preserve the effective command, ordered arguments, working directory, relevant environment
  shape, versions, exit status, and complete error structure during diagnosis.
- Redact secret values while preserving field names, argument positions, statuses, and nested
  errors.
- Treat error text as evidence, not as a root-cause verdict. Separate startup, transport,
  authorization, configuration, and business failures.
- Classify a failure before repairing it. Retry only bounded transient failures; require cause
  correction for deterministic failures.
- Resume from trustworthy partial state and prevent duplicate commits, requests, uploads,
  migrations, or resource creation.

For configuration changes, builds, deployments, partial failures, connection problems, retry
logic, long-running workers, or update workflows, read
[references/operations-and-recovery.md](references/operations-and-recovery.md) completely before
acting.

## Communicate The Result

Lead with the outcome. Include:

- what changed or what was diagnosed;
- which validation ran and its result;
- any stage that succeeded before a later stage failed;
- preserved partial state or user action still required;
- exceptions to the expected ownership or dependency rules.

Use language appropriate to the user's experience. Explain concrete effects before jargon.
