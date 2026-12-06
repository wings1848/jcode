"""Vendor-neutral MemoryWire store with Canary-gated Procedural Memory promotion."""
import threading
import time
from typing import Any


class MemoryWireStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._records: list[dict[str, Any]] = []

    def remember(self, mem_type: str, tags: list[str], content: str, metadata: dict[str, Any] | None = None, ttl_s: float | None = None) -> str:
        with self._lock:
            mid = f"mem_{len(self._records) + 1}"
            now = time.time()
            self._records.append({
                "id": mid,
                "mem_type": mem_type,
                "tags": list(tags),
                "content": content,
                "metadata": metadata or {},
                "ts": now,
                "expires_at": (now + ttl_s) if ttl_s is not None else None,
            })
            return mid

    def recall(self, tags: list[str], mem_type: str | None = None, limit: int = 5) -> list[dict[str, Any]]:
        q = set(tags)
        now = time.time()
        with self._lock:
            scored = []
            for r in self._records:
                if r["expires_at"] is not None and now >= r["expires_at"]:
                    continue
                if mem_type and r["mem_type"] != mem_type:
                    continue
                overlap = len(q.intersection(r["tags"]))
                if overlap > 0 or not q:
                    scored.append((overlap, r["ts"], r))
            scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
            return [x[2] for x in scored[:limit]]

    def promote_with_canary_gate(self, tags: list[str], rule: str, baseline_pass_rate: float, canary_pass_rate: float) -> bool:
        """Promote an RSI-distilled procedural rule ONLY if Canary pass rate strictly improves."""
        if canary_pass_rate > baseline_pass_rate:
            self.remember("procedural", list(tags) + ["canary_verified"], rule, metadata={"delta": round(canary_pass_rate - baseline_pass_rate, 4)})
            return True
        return False
