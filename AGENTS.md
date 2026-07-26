# LADB Agent Guidance

## Cognitive memory workflow

- For every non-trivial task, call `memory_search` before implementation. Search
  using the current goal, project name, important technical nouns, and relevant
  constraints.
- Before architecture, algorithm, or design decisions, also call
  `knowledge_query` for the central entities and relationships.
- Treat retrieved memories as potentially stale evidence. Verify time-sensitive
  or externally changing facts from their authoritative source.
- After completing a non-trivial task, write only durable, reusable decisions,
  stable project constraints, validated project knowledge, or failure lessons
  with `memory_write`.
- After complex tasks, call `reflection_record` with what worked, failed, should
  be remembered, and should be avoided.
- Search before writing to avoid duplicate memories.
- Never store secrets, credentials, private personal data, raw conversations,
  greetings, transient progress, or unverified guesses in LADB.
- Explicit user instructions always take precedence over retrieved memory.

