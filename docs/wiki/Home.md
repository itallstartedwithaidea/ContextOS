# ContextOS Wiki

Welcome to the ContextOS documentation. This wiki covers everything from quick-start installation to deep architecture internals.

---

## Navigation

| Section | What's Inside |
|---|---|
| [Architecture](Architecture) | How the 8 layers fit together, data flow diagrams |
| **v0.2.0 -- The Cognition Update** | |
| [Cognition Layer](Cognition-Layer) | Six cognitive primitives: forgetting, depth calibration, synthesis detection, unknown unknowns, productive contradiction, gravity |
| [Retrieval Router](Retrieval-Router) | Churn-aware routing, data source registry, feedback-driven reclassification |
| [Index Lifecycle Manager](Index-Lifecycle-Manager) | Self-healing indexes, event-driven re-indexing, circuit breakers, model drift detection |
| **Core Layers** | |
| [Memory Layer](Architecture) | Tiering, entity graph, conflict resolution, persistence |
| [Retrieval Layer](Architecture) | Hybrid search, multi-corpus routing, staleness detection |
| [Tool Execution Layer](Architecture) | DAG pipelines, caching, retry policies, sandboxing |
| [Planning & Spec Layer](Architecture) | Spec engine, sparring hook, dynamic revision, outcome eval |
| [Orchestration Core](Architecture) | Intent router, schema registry, cost ledger, tracing |
| **Reference** | |
| [MCP Tools Reference](MCP-Tools-Reference) | The 14 tools that work today, then the planned ones |
| [Pre-Response Sparring Hook](Pre-Response-Sparring-Hook) | Deep dive on the sparring hook design and usage |
| [Credits & Origins](Credits-and-Origins) | Full credit to all source repos and what each contributed |
| [Configuration](Integrations#environment-variables) | All config options, environment variables, workspace setup |
| [Integrations](Integrations) | Claude Desktop, Cursor, Windsurf, LangChain, OpenAI SDK |
| [Roadmap](Roadmap) | Phase-by-phase build plan with status |
| [Contributing](Contributing) | How to contribute, PR guidelines, code standards |
| [FAQ](FAQ) | Common questions and sharp answers |

---

## In One Paragraph

ContextOS is an MCP server that gives an AI agent saved memory, a router that decides how to fetch each data source, versioned plans, and a thinking step between retrieval and the answer. It is an alpha. Version 0.2.1 has 14 working tools. Search, indexes and the outside integrations are designed but not built.

```
pip install git+https://github.com/itallstartedwithaidea/ContextOS
```

---

## Quick Links

- [GitHub](https://github.com/itallstartedwithaidea/contextOS)
- [Issue Tracker](https://github.com/itallstartedwithaidea/contextOS/issues)
- [Discussions](https://github.com/itallstartedwithaidea/contextOS/discussions)
