# Operations, Diagnostics, And Recovery

Read this reference for configuration changes, builds, deployments, partial failures, connection
problems, retry logic, long-running workers, or update workflows.

## Classify The Operation

Before acting, identify whether the operation is:

- read-only inspection;
- local and reversible mutation;
- destructive or difficult to reverse;
- externally visible, such as publishing, pushing, sending, or deploying;
- resumable multi-stage work;
- a long-running monitor or worker.

Use that classification to choose approval, backup, validation, retry, and reporting behavior.
Status and health checks remain read-only unless repair was requested.

## Run A Preflight

Check only conditions that materially affect the operation:

- the resolved target project and active configuration;
- required executables and dependencies;
- destination contents and file ownership;
- repository and synchronization state when publishing code;
- configuration parseability and required fields;
- user authorization for destructive or externally visible effects.

Do not broaden preflight into an unrelated repository audit. Stop before mutation when a failed
check makes the next stage unsafe.

## Protect Files And Configuration

- Inspect the actual active configuration, not an assumed canonical path.
- Back up an existing configuration only when a write will change it.
- Preserve user content outside explicitly tool-owned sections.
- Avoid rewriting shared user-level configuration from project-local assumptions.
- Treat shared configuration as concurrent state that may affect other sessions.
- Write critical state through a temporary file followed by an atomic replace when supported.
- Do not synthesize identity, environment, release, or migration data from defaults.
- Preserve partial files and commits after failure unless the user authorizes cleanup.

## Preserve Diagnostic Evidence

Capture before repair:

- timestamp and timezone;
- operating system and architecture when relevant;
- client, runtime, package, and protocol versions;
- active configuration path;
- executable chain, ordered arguments, actual working directory, and relevant environment shape;
- failed stage, tool, or resource;
- exit status, signal, standard output, standard error, and nested error data;
- request or correlation identifiers;
- stable reproduction steps.

Remove credentials and private values, but preserve structure, field names, argument positions,
paths needed for diagnosis, statuses, and nested errors.

A generic connection or process-closed message is a symptom. Determine whether the failure is in:

1. active configuration;
2. executable resolution;
3. working directory or workspace selection;
4. permission, trust, or authorization;
5. process startup or protocol handshake;
6. the connected business operation.

When a session can enumerate or call tools, treat the base connection as established. Diagnose the
failed operation separately instead of repeatedly changing startup configuration.

## Classify Before Repair

Map evidence to a failure class before choosing an action:

- invalid input or business validation;
- missing dependency or executable;
- authorization or permission;
- local path, file, or configuration conflict;
- remote state conflict;
- transient network, timeout, disconnect, or server unavailability;
- unknown.

Change only the component supported by the classification. Preserve the original error when the
class remains unknown.

## Retry Safely

- Retry only failures classified as transient.
- Do not retry invalid input, authorization, permission, local conflicts, remote conflicts, or
  deterministic business failures until their cause changes.
- Bound retries by attempt count or elapsed time.
- Increase delay between attempts and report the attempt number and reason.
- Keep pending work during reconnection.
- Make replay idempotent or detect completed stages before repeating them.
- Do not create duplicate commits, uploads, messages, migrations, or external resources.

## Model Multi-Stage And Partial Results

Represent each stage independently. For example:

```text
preflight -> local change -> persisted state -> external transfer -> remote processing -> verify
```

If a later stage fails:

- report earlier successful stages explicitly;
- retain identifiers and local state needed to resume;
- identify whether replay begins at the failed stage or an earlier safety check;
- avoid rolling back durable user work unless rollback is both safe and authorized.

## Operate Long-Running Workers

When a task polls, watches, or consumes a stream:

- give one process clear ownership for a target;
- persist a heartbeat, last successful action, cursor or checkpoint, consecutive failures, and
  last error;
- advance checkpoints only after durable processing;
- replace or reject duplicate workers intentionally;
- retry transient polling errors without declaring the whole workflow failed;
- stop on non-retryable failures or an explicit failure threshold.

## Handle Caches And Updates

- Give remote status and version caches an explicit freshness period.
- Distinguish fresh, stale, unavailable, update-available, and required-update states.
- A failed refresh may expose a clearly marked previous result when doing so is safe.
- Do not let advisory update checks block unrelated core work.
- Do not convert a status check into an automatic update.
- Explain the reason, target, scope, restart requirement, and rollback or backup state before an
  update.
- Scope updates to the requested installation and project.
- Reconnect or restart when required, then verify both the active context and a fresh context.

## Validate And Report

Use existing project validation before creating ad hoc alternatives. Validate the smallest useful
scope first, then expand according to risk.

Report:

- resolved target and operation class;
- preflight result;
- results for each completed stage;
- exact failed stage and classified cause;
- preserved partial state;
- validation performed;
- next safe action and whether user authority is required.
