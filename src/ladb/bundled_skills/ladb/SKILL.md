---
name: ladb
description: Use the LADB local cognitive database through its MCP tools to retrieve and store durable agent memory, project knowledge, knowledge-graph entities and relations, behavioral experience, reflection outcomes, session state, and controlled domain schemas. Trigger when an agent needs prior local context, should preserve a reusable decision or failure, records why an action was taken, queries project relationships, or extends structured local knowledge.
---

# Use LADB

Treat LADB as durable cognitive state, not a transcript archive.

## Retrieve before acting

1. Call `memory_search` with the current task, important nouns, and constraints.
2. Call `knowledge_query` when entities or relationships can change the decision.
3. Use retrieved facts as evidence. Do not treat a weak similarity score as certainty.
4. Keep the returned memory IDs available when explaining decisions.

## Store selectively

Call `memory_write` only for information with future value:

- technical or design decisions;
- stable project constraints and knowledge;
- failures and their reusable prevention;
- durable user preferences;
- validated experience.

Set importance according to the retention policy:

- `0.8–1.0`: permanent, high-value knowledge;
- `0.5–0.8`: useful knowledge subject to decay;
- below `0.5`: intentionally ignored.

Provide `entities` for important concepts so the write also updates the graph. Do
not store secrets, transient progress, greetings, raw conversations, or redundant
versions of the same fact.

## Record behavior and reflection

- Use `event_record` for an action plus its reason and observed result.
- Use `experience_record` when the task/action/reason/result/score tuple is known.
- At task completion, use `reflection_record` to capture what worked, failed,
  should be remembered, and should be avoided.
- Use `memory_extract` only when a larger text contains likely durable decisions,
  failures, preferences, or constraints.

## Preserve session state

1. Call `session_start`.
2. Save resumable JSON values with `session_state_set`.
3. Restore them with `session_get`.
4. Call `session_end` when complete. Ending retains the state.

Do not substitute session state for long-term memory.

## Extend structured knowledge

Use `schema_extend` only for additive domain data that does not fit existing
memory, graph, event, project, experiment, or decision records. Names and columns
must use lowercase letters, digits, and underscores. Supported types are `text`,
`integer`, `real`, `blob`, `json`, `boolean`, and `datetime`.

After creation, use `schema_record` and `schema_query`. Never attempt destructive
schema replacement; create a new versioned schema when the shape must change.

## Game-development records

- Use `project_write` for project, engine, genre, and project metadata.
- Use `algorithm_experiment_record` for parameters, performance, and outcomes.
- Use `design_decision_record` for the decision, rationale, alternatives, and
  status.

Check `ladb_health` when storage or retrieval appears inconsistent.

