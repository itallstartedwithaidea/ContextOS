# Integrations

ContextOS works with every major MCP client and AI agent framework.

---

## Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "contextos": {
      "command": "contextos",
      "args": ["serve", "--stdio"],
      "env": {
        "CONTEXTOS_WORKSPACE": "claude-desktop",
        "CONTEXTOS_MEMORY_DB": "/full/path/to/contextos_memory.db"
      }
    }
  }
}
```

---

## Cursor

Add to `.cursor/mcp.json` in your project root:

```json
{
  "mcpServers": {
    "contextos": {
      "command": "contextos",
      "args": ["serve", "--stdio"]
    }
  }
}
```

---

## Windsurf

Add to `~/.codeium/windsurf/mcp_config.json`:

```json
{
  "mcpServers": {
    "contextos": {
      "serverUrl": "http://localhost:8080/mcp"
    }
  }
}
```

Start the server first: `contextos serve`

---

## Python SDK (direct)

```python
from contextos import ContextOS

ctx = ContextOS(workspace="my-project", sparring_hook=True)

# Store memory
ctx.memory().store("User prefers concise responses", scope="user", importance=0.8)

# Find it again
results = ctx.memory().retrieve("concise responses")

# Create and execute a plan
plan = ctx.planning().create_plan("Analyze Q3 campaign performance")
verdict = ctx.planning().spar("Delete all low-ROAS campaigns", context="Q4 planning")

# Check costs
print(ctx.cost_summary())
```

---

## LangChain, OpenAI Agents SDK and others

Run `contextos serve` and connect with the framework's MCP client at `http://127.0.0.1:8080/mcp`.

---

## Environment Variables

The `contextos` command reads these:

| Variable | Default | Description |
|---|---|---|
| `CONTEXTOS_WORKSPACE` | `default` | Workspace name. Memories are kept apart by workspace. |
| `CONTEXTOS_MEMORY_DB` | `./contextos_memory.db` | Memory file |
| `CONTEXTOS_HOST` | `127.0.0.1` | Server host |
| `CONTEXTOS_PORT` | `8080` | Server port |

The server has no login. Keep it on `127.0.0.1` unless something in front of it checks who is calling.

In Python, pass the same settings and the rest (`memory_persist`, `sparring_threshold`, `tool_caching` and others) to `ContextOS(...)`. They are listed in `contextos/core.py`.
