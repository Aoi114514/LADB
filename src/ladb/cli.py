"""Command-line entry point for LADB MCP transports and maintenance."""

from __future__ import annotations

import argparse
import json
from typing import Sequence

from ladb.config import Settings
from ladb.service import LADBService


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ladb", description="Local Agent Database MCP server"
    )
    parser.add_argument(
        "--transport",
        choices=("stdio", "http", "streamable-http", "sse"),
        default="stdio",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--health",
        action="store_true",
        help="print database health and exit",
    )
    parser.add_argument(
        "--rebuild-index",
        action="store_true",
        help="rebuild the FTS5 memory index and exit",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    settings = Settings.from_env()
    if args.health or args.rebuild_index:
        service = LADBService(settings)
        if args.rebuild_index:
            print(json.dumps({"indexed": service.memory.rebuild_index()}))
        else:
            print(json.dumps(service.health(), ensure_ascii=False))
        return 0

    try:
        from ladb.server.mcp_server import create_mcp_server

        server = create_mcp_server(settings=settings)
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from exc
    if args.transport == "stdio":
        server.run(transport="stdio")
    else:
        server.run(
            transport=args.transport,
            host=args.host,
            port=args.port,
        )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

