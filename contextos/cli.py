"""ContextOS command line. Installed as both `contextos` and `ctx`."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from typing import Any, Optional

from . import __version__
from .core import ContextOS


def _print(data: Any) -> None:
    print(json.dumps(data, indent=2, default=str))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="contextos", description="ContextOS command line")
    p.add_argument("--version", action="version", version=f"contextos {__version__}")
    p.add_argument("--workspace", default=os.getenv("CONTEXTOS_WORKSPACE", "default"))
    p.add_argument(
        "--db",
        default=os.getenv("CONTEXTOS_MEMORY_DB", "./contextos_memory.db"),
        help="memory database file",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    serve = sub.add_parser("serve", help="run the MCP server")
    serve.add_argument("--stdio", action="store_true", help="for Claude Desktop, Cursor and others")
    serve.add_argument("--host", default=os.getenv("CONTEXTOS_HOST", "127.0.0.1"))
    serve.add_argument("--port", type=int, default=int(os.getenv("CONTEXTOS_PORT", "8080")))

    sub.add_parser("health", help="status of every layer")

    mem = sub.add_parser("memory", help="saved memories").add_subparsers(dest="sub", required=True)
    store = mem.add_parser("store")
    store.add_argument("content")
    store.add_argument("--importance", type=float, default=0.5)
    store.add_argument("--tag", action="append", default=[])
    find = mem.add_parser("retrieve")
    find.add_argument("query")
    find.add_argument("--limit", type=int, default=10)
    mem.add_parser("forget").add_argument("memory_id")

    plan = sub.add_parser("plan", help="planning").add_subparsers(dest="sub", required=True)
    spar = plan.add_parser("spar", help="check a request before acting")
    spar.add_argument("request")
    spar.add_argument("--context", default="")

    think = sub.add_parser("think", help="run the thinking pass over saved memories")
    think.add_argument("query")
    think.add_argument("--domain", default="general")
    return p


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    ctx = ContextOS(workspace=args.workspace, memory_db_path=args.db)

    if args.cmd == "serve":
        if args.stdio:
            ctx.serve(transport="stdio")
        else:
            print(f"ContextOS MCP server on http://{args.host}:{args.port}/mcp", file=sys.stderr)
            ctx.serve(host=args.host, port=args.port)
    elif args.cmd == "health":
        _print(ctx.health())
    elif args.cmd == "memory" and args.sub == "store":
        _print(asdict(ctx.memory().store(args.content, importance=args.importance, tags=args.tag)))
    elif args.cmd == "memory" and args.sub == "retrieve":
        _print([asdict(m) for m in ctx.memory().retrieve(args.query, limit=args.limit)])
    elif args.cmd == "memory":
        deleted = ctx.memory().forget(args.memory_id)
        _print({"memory_id": args.memory_id, "deleted": deleted})
        return 0 if deleted else 1
    elif args.cmd == "plan":
        _print(asdict(ctx.planning().spar(args.request, args.context)))
    elif args.cmd == "think":
        memories = [asdict(m) for m in ctx.memory().all()]
        _print(asdict(ctx.cognition().think(args.query, [], memories, domain=args.domain)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
