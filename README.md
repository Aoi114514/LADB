# LADB

LADB 是面向 AI 智能体的本地优先认知存储层。它在一个 SQLite 数据库中整合了
持久记忆、会话状态、项目知识、知识图谱、行为与经验日志、保守式记忆提取、
反思，以及受控的模式演进。

LADB 并不是聊天记录数据库。重要性低于 `0.5` 的写入会被忽略，重复内容会被
合并，中等价值的知识会随时间衰减，而检索行为会强化被访问的知识。

## 功能亮点

- 基于 FastMCP 3 的服务端，支持 stdio、Streamable HTTP、HTTP 和 SSE 传输
- 支持 SQLite WAL 模式、外键、FTS5 和带版本的事务迁移
- 综合语义相似度、FTS5、重要性、时效性和访问情况的混合检索
- 确定性、可离线运行的哈希嵌入，并提供可替换的提供器协议
- 可选的本地 `sentence-transformers` 适配器，不会自行下载模型
- 支持有限深度遍历和自动记忆索引的实体/关系图谱
- 提供事件、经验、反思和持久会话 API
- 通过标识符和类型校验实现安全的增量式领域模式
- 支持项目、算法实验和设计决策记录

## 安装

需要 Python 3.11 或更高版本。

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e .
```

开发环境还需安装开发依赖：

```bash
pip install -e '.[dev]'
pytest
```

默认数据库路径为 `$XDG_DATA_HOME/ladb/ladb.sqlite3`；如果未设置
`$XDG_DATA_HOME`，则使用 `~/.local/share/ladb/ladb.sqlite3`。

## 运行

STDIO（默认方式）：

```bash
ladb
```

Streamable HTTP：

```bash
ladb --transport streamable-http --host 127.0.0.1 --port 8000
```

维护命令：

```bash
ladb --health
ladb --rebuild-index
```

MCP 客户端配置示例：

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

## 内置技能

LADB 将智能体指南作为只读 MCP 资源发布，使客户端能够发现当前服务端随附的
确切技能文件：

- `ladb://skills`：JSON 索引，包含技能名称、描述、文件和入口 URI
- `ladb://skills/{skill_name}/{file_path*}`：内置的 `SKILL.md`、UI 元数据或
  被引用的 Markdown 文件

内置内容包括 LADB 记忆工作流、与具体领域无关的
`engineering-project-standards` 工程指南，以及
`godot-csharp-project-standards` Godot C# 开发规范。仓库中的镜像文件仍保留在
`skills/` 目录下，可直接安装到支持文件系统技能的客户端。MCP 资源只负责公开
内容，不会写入客户端配置或技能目录。

## 核心工具

规范定义了四个核心工具：

- `memory_write`：持久化、自动去重的记忆写入
- `memory_search`：带访问强化机制的混合检索
- `knowledge_query`：有限深度的图谱查询与关系遍历
- `event_record`：记录操作、原因和结果

服务端还提供实体/关系写入、经验与反思工具、记忆提取、会话状态、安全的模式演进、
游戏开发记录和健康检查。FastMCP 会根据带类型标注的 Python 函数签名生成工具模式。

## 嵌入

默认的 `hash` 提供器具有确定性，并且完全离线运行：

```bash
export LADB_EMBEDDING_PROVIDER=hash
export LADB_EMBEDDING_DIMENSION=256
```

如需使用磁盘中已有的模型：

```bash
pip install -e '.[sentence-transformers]'
export LADB_EMBEDDING_PROVIDER='sentence-transformers:/models/bge-small'
```

LADB 会传入 `local_files_only=True`；模型缺失时操作会失败，而不会触发网络下载。
自定义应用可以实现 `ladb.vector.embedding.EmbeddingProvider`，并将其实例传给
`LADBService`。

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

## 配置

| 环境变量 | 默认值 | 用途 |
| --- | --- | --- |
| `LADB_DATABASE_PATH` | 用户数据目录 | SQLite 数据库文件 |
| `LADB_EMBEDDING_PROVIDER` | `hash` | 嵌入实现 |
| `LADB_EMBEDDING_DIMENSION` | `256` | 哈希向量维度 |
| `LADB_SEARCH_CANDIDATE_LIMIT` | `500` | 语义重排候选池大小 |
| `LADB_DECAY_LAMBDA` | `0.015` | 每日指数衰减系数 |
| `LADB_REINFORCEMENT` | `0.02` | 每次访问增加的重要性 |

扩展模式只允许增量变更，并统一使用 `ladb_ext_*` 命名空间。MCP 调用方无法提交
任意 SQL。
