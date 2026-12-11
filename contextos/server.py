"""
ContextOS MCP server.

Exposes the parts of ContextOS that run today as MCP tools. Anything still
marked as a stub in the layer modules is deliberately not exposed here.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING, Any, Optional

from .router import DataSourceProfile

if TYPE_CHECKING:
    from .core import ContextOS


def _mcp_class():
    """MCPServer on mcp 2.x, FastMCP on mcp 1.x."""
    try:
        from mcp.server.mcpserver import MCPServer

        return MCPServer
    except ImportError:
        from mcp.server.fastmcp import FastMCP

        return FastMCP


def build_server(ctx: "ContextOS"):
    """Return an MCP server with every working ContextOS tool registered."""
    server = _mcp_class()("ContextOS")
    tool = server.tool()

    # Memory

    @tool
    def memory_store(
        content: str,
        scope: str = "agent",
        importance: float = 0.5,
        tags: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        """Save a memory. Importance 0.8+ is hot, 0.4+ is warm, below that is cold."""
        return asdict(ctx.memory().store(content, scope, importance, tags))

    @tool
    def memory_retrieve(query: str, limit: int = 10) -> list[dict[str, Any]]:
        """Find saved memories that share words with the query, best match first."""
        return [asdict(m) for m in ctx.memory().retrieve(query, limit=limit)]

    @tool
    def memory_forget(memory_id: str) -> dict[str, Any]:
        """Delete one memory by ID."""
        return {"memory_id": memory_id, "deleted": ctx.memory().forget(memory_id)}

    # Cognition

    @tool
    def cognition_think(
        query: str,
        retrieved_context: list[dict[str, Any]],
        available_sources: Optional[list[str]] = None,
        retrieved_from: Optional[list[str]] = None,
        domain: str = "general",
        budget_tokens: int = 8000,
    ) -> dict[str, Any]:
        """Run the thinking pass over retrieved context and saved memories.

        Each context item needs "id", "content" and "source".
        """
        memories = [asdict(m) for m in ctx.memory().all()]
        report = ctx.cognition().think(
            query=query,
            retrieved_context=retrieved_context,
            memories=memories,
            available_sources=available_sources,
            retrieved_from=retrieved_from,
            domain=domain,
            budget_tokens=budget_tokens,
        )
        return asdict(report)

    # Router and indexer

    @tool
    def router_register(
        name: str,
        mcp_server: str,
        churn_class: str = "warm",
        index_strategy: str = "none",
        freshness_threshold_seconds: int = 3600,
    ) -> dict[str, Any]:
        """Register a data source. churn_class: live, warm or cold. index_strategy: none, bm25, vector or hybrid."""
        if churn_class not in ("live", "warm", "cold"):
            raise ValueError("churn_class must be live, warm or cold")
        if index_strategy not in ("none", "bm25", "vector", "hybrid"):
            raise ValueError("index_strategy must be none, bm25, vector or hybrid")
        profile = DataSourceProfile(
            name=name,
            mcp_server=mcp_server,
            churn_class=churn_class,  # type: ignore[arg-type]
            index_strategy=index_strategy,  # type: ignore[arg-type]
            freshness_threshold_seconds=freshness_threshold_seconds,
        )
        ctx.router().register_source(profile)
        return asdict(profile)

    @tool
    def router_route(query: str, source: Optional[str] = None) -> list[dict[str, Any]]:
        """Decide how to fetch each registered source: live pull or index."""
        return [asdict(d) for d in ctx.router().route(query, source)]

    @tool
    def router_health() -> dict[str, Any]:
        """Index health for every registered source."""
        return {k: asdict(v) for k, v in ctx.router().get_all_health().items()}

    # Planning

    @tool
    def plan_create(goal: str, constraints: Optional[list[str]] = None) -> dict[str, Any]:
        """Create a versioned plan for a goal."""
        return asdict(ctx.planning().create_plan(goal, constraints=constraints))

    @tool
    def plan_revise(
        plan_id: str, feedback: str, failed_step: Optional[str] = None
    ) -> dict[str, Any]:
        """Revise a plan. Steps that depend on a failed step are blocked."""
        return asdict(ctx.planning().revise_plan(plan_id, feedback, failed_step))

    @tool
    def plan_rollback(plan_id: str, target_version: str = "previous") -> dict[str, Any]:
        """Restore an earlier version of a plan."""
        return asdict(ctx.planning().rollback_plan(plan_id, target_version))

    @tool
    def plan_spar(
        request: str, context: str = "", prior_actions: Optional[list[str]] = None
    ) -> dict[str, Any]:
        """Check a request before acting. Returns PROCEED, HOLD or ESCALATE."""
        return asdict(ctx.planning().spar(request, context, prior_actions))

    # Orchestration

    @tool
    def ctx_route(request: str) -> dict[str, Any]:
        """Show which layer a request belongs to."""
        return ctx.dispatch(request)

    @tool
    def ctx_cost_summary() -> dict[str, Any]:
        """Costs recorded in this session."""
        return ctx.cost_summary()

    @tool
    def ctx_health() -> dict[str, Any]:
        """Status of every layer."""
        return ctx.health()

    return server


def run_server(ctx: "ContextOS", host: str, port: int, transport: str = "streamable-http") -> None:
    """Run until stopped. transport: "streamable-http" or "stdio"."""
    server = build_server(ctx)
    if transport == "stdio":
        server.run(transport="stdio")
        return
    if hasattr(server, "settings") and hasattr(server.settings, "port"):  # mcp 1.x
        server.settings.host = host
        server.settings.port = port
        server.run(transport="streamable-http")
    else:  # mcp 2.x
        server.run(transport="streamable-http", host=host, port=port)
