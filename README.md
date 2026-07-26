# LADB

LADB is a local-first cognitive storage layer for AI agents. It combines durable
memory, session state, project knowledge, a knowledge graph, behavior and
experience logs, conservative memory extraction, reflection, and controlled
schema evolution in one SQLite database.

It is deliberately not a chat-history database. Writes below importance `0.5`
are ignored, duplicate content is merged, medium-value knowledge decays, and
retrieval reinforces accessed knowledge.

## Highlights

- FastMCP 3 server with stdio, Streamable HTTP, HTTP, and SSE transports
- SQLite WAL mode, foreign keys, FTS5, versioned transactional migrations
- hybrid search over semantic similarity, FTS5, importance, recency, and access
- deterministic offline hashing embeddings with a replaceable provider protocol
- optional local `sentence-transformers` adapter that never downloads on its own
- entity/relation graph with bounded traversal and automatic memory indexing
- event, experience, reflection, and persistent session APIs
- safe additive domain schemas with identifier and type validation
- project, algorithm experiment, and design-decision records

## Install

Python 3.11 or newer is required.

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .
```

For development:

```bash
pip install -e '.[dev]'
pytest
```

The default database is
`$XDG_DATA_HOME/ladb/ladb.sqlite3` or
`~/.local/share/ladb/ladb.sqlite3`.

## Run

STDIO (the default):

```bash
ladb
```

Streamable HTTP:

```bash
ladb --transport streamable-http --host 127.0.0.1 --port 8000
```

Maintenance:

```bash
ladb --health
ladb --rebuild-index
```

Example MCP client configuration:

```json
{
  "mcpServers": {
    "ladb": {
      "command": "/absolute/path/to/.venv/bin/ladb",
      "env": {
        "LADB_DATABASE_PATH": "/absolute/path/to/agent-memory.sqlite3"
      }
    }
  }
}
```

## Required tools

The specification's four core tools are:

- `memory_write`: durable, deduplicated memory writes
- `memory_search`: hybrid retrieval with access reinforcement
- `knowledge_query`: bounded graph query and relationship traversal
- `event_record`: action/reason/result recording

The server also exposes entity/relation writes, experience and reflection tools,
memory extraction, session state, safe schema evolution, game-development
records, and health checks. Tool schemas are generated from typed Python
signatures by FastMCP.

## Embeddings

The default `hash` provider is deterministic and fully offline:

```bash
export LADB_EMBEDDING_PROVIDER=hash
export LADB_EMBEDDING_DIMENSION=256
```

To use a model already present on disk:

```bash
pip install -e '.[sentence-transformers]'
export LADB_EMBEDDING_PROVIDER='sentence-transformers:/models/bge-small'
```

LADB passes `local_files_only=True`; missing models fail rather than triggering a
network download. Custom applications can implement
`ladb.vector.embedding.EmbeddingProvider` and pass it to `LADBService`.

## Python API

```python
from pathlib import Path

from ladb import LADBService, Settings

service = LADBService(Settings(database_path=Path("agent.sqlite3")))
service.memory_write(
    "DAG generation reduces retry cost",
    category="algorithm",
    importance=0.9,
    entities=["DAG", "Procedural Generation"],
)
results = service.memory_search("generation retry performance")
```

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `LADB_DATABASE_PATH` | user data directory | SQLite file |
| `LADB_EMBEDDING_PROVIDER` | `hash` | embedding implementation |
| `LADB_EMBEDDING_DIMENSION` | `256` | hash vector size |
| `LADB_SEARCH_CANDIDATE_LIMIT` | `500` | semantic rerank pool |
| `LADB_DECAY_LAMBDA` | `0.015` | daily exponential decay |
| `LADB_REINFORCEMENT` | `0.02` | importance added on access |

Extension schemas are strictly additive and namespaced as `ladb_ext_*`.
Arbitrary SQL is never accepted from MCP callers.

