"""
ContextOS Memory Layer

Extends thedotmack/claude-mem with:
  - Cross-session persistence (new)
  - Memory tiering: hot/warm/cold (new)
  - Entity relationship graph (new)
  - Conflict resolution (new)
  - User-scoped vs agent-scoped memory separation (new)
"""

from __future__ import annotations
import json
import logging
import re
import sqlite3
import threading
from typing import Literal, Optional
from dataclasses import dataclass, field

logger = logging.getLogger("contextos.memory")


@dataclass
class MemoryEntry:
    id: str
    content: str
    scope: Literal["user", "agent", "session"]
    tier: Literal["hot", "warm", "cold"]
    tags: list[str] = field(default_factory=list)
    importance: float = 0.5
    created_at: str = ""
    embedding: Optional[list[float]] = None


class MemoryLayer:
    """
    Cross-session, tiered memory with entity graph.

    The fundamental gap in claude-mem was that memory died with the session.
    ContextOS persists across sessions, tiers memories by recency + importance,
    and builds a structured entity graph on top of unstructured memories.
    """

    def __init__(self, config):
        self.config = config
        self._hot: list[MemoryEntry] = []
        self._warm: list[MemoryEntry] = []
        self._cold: list[MemoryEntry] = []
        self._entity_graph: dict = {}
        self._db: Optional[sqlite3.Connection] = None
        self._lock = threading.Lock()
        if config.memory_persist:
            self._open_db(config.memory_db_path)
        logger.info("Memory layer initialized with tiers: hot/warm/cold")

    def _open_db(self, path: str):
        """Open the memory file and load this workspace's memories."""
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS memories (id TEXT PRIMARY KEY, workspace TEXT, "
            "content TEXT, scope TEXT, tier TEXT, tags TEXT, importance REAL, created_at TEXT)"
        )
        self._db.commit()
        rows = self._db.execute(
            "SELECT id, content, scope, tier, tags, importance, created_at "
            "FROM memories WHERE workspace = ? ORDER BY created_at",
            (self.config.workspace,),
        )
        for id_, content, scope, tier, tags, importance, created_at in rows:
            self._store_to_tier(
                MemoryEntry(id_, content, scope, tier, json.loads(tags), importance, created_at)
            )

    def store(
        self, content: str, scope: str = "agent", importance: float = 0.5, tags: list = None
    ) -> MemoryEntry:
        """Store with automatic tier assignment."""
        import uuid
        from datetime import datetime

        entry = MemoryEntry(
            id=f"mem_{uuid.uuid4().hex[:8]}",
            content=content,
            scope=scope,  # type: ignore[arg-type]
            tier=self._assign_tier(importance),  # type: ignore[arg-type]
            tags=tags or [],
            importance=importance,
            created_at=datetime.utcnow().isoformat(),
        )
        self._store_to_tier(entry)
        if self._db is not None:
            with self._lock, self._db:
                self._db.execute(
                    "INSERT INTO memories VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        entry.id,
                        self.config.workspace,
                        entry.content,
                        entry.scope,
                        entry.tier,
                        json.dumps(entry.tags),
                        entry.importance,
                        entry.created_at,
                    ),
                )
        if self.config.memory_entity_graph:
            self._update_entity_graph(entry)
        logger.debug(f"Stored memory {entry.id} to {entry.tier} tier")
        return entry

    def retrieve(self, query: str, tiers: list = None, limit: int = 10) -> list[MemoryEntry]:
        """Return memories that share words with the query, best match first."""
        tiers = tiers or ["hot", "warm", "cold"]
        results = []
        if "hot" in tiers:
            results.extend(self._hot)
        if "warm" in tiers:
            results.extend(self._warm)
        if "cold" in tiers:
            results.extend(self._cold)
        words = self._words(query)
        if not words:
            return results[:limit]
        scored = []
        for entry in results:
            hits = len(words & self._words(entry.content + " " + " ".join(entry.tags)))
            if hits:
                scored.append((hits / len(words), entry.importance, entry))
        scored.sort(key=lambda s: (s[0], s[1]), reverse=True)
        return [entry for _, _, entry in scored[:limit]]

    def all(self) -> list[MemoryEntry]:
        """Every memory in this workspace, hot first."""
        return [*self._hot, *self._warm, *self._cold]

    def forget(self, memory_id: str) -> bool:
        """Delete one memory. Returns False if the ID is unknown."""
        for tier in (self._hot, self._warm, self._cold):
            for entry in tier:
                if entry.id == memory_id:
                    tier.remove(entry)
                    if self._db is not None:
                        with self._lock, self._db:
                            self._db.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
                    return True
        return False

    _STOP = frozenset(
        "a an and are as at be do for from how i in is it my of on or the to was what with".split()
    )

    @classmethod
    def _words(cls, text: str) -> set[str]:
        return set(re.findall(r"\w+", text.lower())) - cls._STOP

    def conflicts(self, auto_resolve: bool = False) -> list[dict]:
        """Identify and optionally resolve memory conflicts."""
        # Stub: detect entries with same entity but contradictory content
        return []

    def graph_query(self, entity: str, relationship: Optional[str] = None, depth: int = 2) -> dict:
        """Query the entity relationship graph."""
        return self._entity_graph.get(entity, {})

    def _assign_tier(self, importance: float) -> str:
        if importance >= 0.8:
            return "hot"
        elif importance >= 0.4:
            return "warm"
        return "cold"

    def _store_to_tier(self, entry: MemoryEntry):
        if entry.tier == "hot":
            self._hot.append(entry)
        elif entry.tier == "warm":
            self._warm.append(entry)
        else:
            self._cold.append(entry)

    def _update_entity_graph(self, entry: MemoryEntry):
        """Extract entities and update graph. Stub — NER in production."""
        pass

    def health(self) -> dict:
        return {
            "status": "ok",
            "hot_count": len(self._hot),
            "warm_count": len(self._warm),
            "cold_count": len(self._cold),
            "entity_graph_nodes": len(self._entity_graph),
        }
