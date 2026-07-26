# LADB v1.0

# Local Agent Database Skill Specification

> 本文件是 LADB v1.0 的原始设计规范，归档于 `docs/specifications/`。

## 1. Overview

LADB (Local Agent Database) is a local-first cognitive storage layer for
AI Agents.

目标：

让智能体运行时具备：

- 长期记忆（Long-term Memory）
- 会话状态保存（Session Memory）
- 项目知识管理（Project Knowledge）
- 知识图谱（Knowledge Graph）
- 行为经验记录（Experience Log）
- 自动知识提取（Memory Extraction）
- 自我反思（Reflection）
- Schema 自扩展（Schema Evolution）

LADB 不是聊天记录数据库，而是：

> Agent 的本地认知操作系统（Local Cognitive OS）

---

# 2. Architecture

    Agent Runtime

    |
          | MCP Protocol

    |

    LADB MCP Server

    |

    --------------------------------

    Memory Engine
    Knowledge Engine
    Vector Engine
    Event Engine

    |

    SQLite Database

---

# 3. Repository Structure

    ladb/

    ├── src/
    │
    ├── server/
    │   └── mcp_server.py
    │
    ├── memory/
    │   ├── manager.py
    │   ├── extractor.py
    │   ├── ranking.py
    │   └── decay.py
    │
    ├── vector/
    │   ├── embedding.py
    │   └── search.py
    │
    ├── graph/
    │   ├── ontology.py
    │   └── graph.py
    │
    ├── event/
    │   └── recorder.py
    │
    ├── database/
    │   ├── sqlite.py
    │   ├── schema.sql
    │   └── migration.py
    │
    ├── prompts/
    │   ├── memory_extract.md
    │   ├── reflection.md
    │   └── knowledge_merge.md
    │
    └── tests/

---

# 4. Technology Stack

推荐：

  模块        技术

---

  Database    SQLite
  Vector      sqlite-vec
  Search      FTS5
  Embedding   BGE / Nomic
  Protocol    MCP
  Language    Python
  Server      FastMCP

参考：

- sqlite-vec
- sqlite-memory
- Mem0
- Letta Memory Architecture

---

# 5. Database Design

## memories

保存长期知识。

```sql
CREATE TABLE memories
(
id INTEGER PRIMARY KEY,

content TEXT,

summary TEXT,

category TEXT,

importance REAL,

confidence REAL,

embedding BLOB,

source TEXT,

access_count INTEGER,

created_at DATETIME,

updated_at DATETIME
);
```

---

## experiences

保存：

> 为什么这么做

```sql
CREATE TABLE experiences
(
id INTEGER PRIMARY KEY,

task TEXT,

action TEXT,

reason TEXT,

result TEXT,

score REAL,

created_at DATETIME
);
```

---

## Knowledge Graph

Entity:

```sql
CREATE TABLE entities
(
id INTEGER PRIMARY KEY,

name TEXT,

type TEXT,

description TEXT,

metadata JSON
);
```

Relation:

```sql
CREATE TABLE relations
(
id INTEGER PRIMARY KEY,

source INTEGER,

target INTEGER,

relation TEXT,

weight REAL
);
```

---

# 6. MCP Tools

## memory_write

保存重要知识。

Input:

```json
{
"content":"DAG generation reduces retry cost",
"category":"algorithm",
"importance":0.9
}
```

---

## memory_search

混合检索：

    score =
    semantic similarity
    +
    keyword match
    +
    importance
    +
    recent access

---

## knowledge_query

查询实体关系。

Example:

    Godot4.7
     |
     suitable_for
     |
    Procedural Generation

---

## event_record

记录：

- 行为
- 原因
- 结果

---

## schema_extend

允许 Agent 扩展领域数据结构。

例如：

NPC关系：

    npc_id
    emotion
    relation

---

# 7. Memory Pipeline

    Conversation

    ↓

    Memory Extractor

    ↓

    Importance Evaluation

    ↓

    Embedding

    ↓

    Database

    ↓

    Knowledge Graph Update

---

# 8. Importance Evaluation

评分：

    importance =

    future usefulness
    +
    uniqueness
    +
    decision value
    +
    experience value

规则：

  评分      处理

---

  0.8-1.0   永久保存
  0.5-0.8   保存并衰减
  \<0.5     忽略

---

# 9. Memory Decay

长期不用：

    importance(t)=importance0*e(-λt)

再次访问：

    importance += reinforcement

---

# 10. Reflection System

任务结束：

    Task Complete

    ↓

    Reflection Agent

    ↓

    What worked?

    What failed?

    What should remember?

    ↓

    Memory Update

---

# 11. Agent Prompt System

## Memory Extractor

要求：

只保存未来有价值的信息：

保存：

- 技术决策
- 设计选择
- 失败经验
- 用户长期偏好
- 项目知识

不要保存：

- 闲聊
- 临时信息
- 无意义内容

---

## Reflection Prompt

任务结束后：

回答：

1. 什么有效？
2. 什么失败？
3. 未来应该记住什么？
4. 什么应该避免？

---

# 12. Ontology Layer

参考 OKF 思路：

    Concept

    ↓

    Entity

    ↓

    Relation

    ↓

    Rule

    ↓

    Experience

示例：

    Concept:
    Procedural Generation

    Entity:
    Arrow Generator

    Rule:
    Must maintain DAG

    Experience:
    Random generation caused retry explosion

---

# 13. Game Development Extension

针对游戏开发：

增加：

## Project

保存：

- 游戏项目
- 引擎
- 类型

## Algorithm Experiment

保存：

- 算法
- 参数
- 性能
- 结果

## Design Decision Record

保存：

- 决策
- 原因
- 替代方案
- 状态

适用于：

- Godot
- 程序生成
- ECS

---

# 14. Development Roadmap

## Phase 1 MVP

实现：

- SQLite
- MCP Server
- memory_write
- memory_search

## Phase 2 Intelligence

增加：

- Embedding
- Vector Search
- Ranking

## Phase 3 Knowledge

增加：

- Graph
- Ontology
- Experience

## Phase 4 Autonomous Agent

增加：

- Reflection
- Schema Evolution
- Multi-Agent Memory

---

# 15. Codex Generation Requirement

请生成一个生产级 Python MCP Server 项目。

要求：

1. 使用 FastMCP。
2. 使用 SQLite。
3. 支持离线运行。
4. 实现 memory_write。
5. 实现 memory_search。
6. 实现 knowledge_query。
7. 实现 event_record。
8. 支持 embedding 接口。
9. 支持数据库迁移。
10. 提供完整测试。

目标：

生成一个 Agent 本地认知数据库系统，而不是简单聊天记录存储。
