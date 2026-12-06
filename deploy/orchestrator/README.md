# Cluster Orchestrator Core (`deploy/orchestrator`)

Zero-dependency Python 3.11+ building blocks for supervising high-concurrency `jcode` clusters:

- `durable_journal.py`: SQLite WAL step-level durable execution journal for zero-duplicate-token crash recovery.
- `anti_cheat.py`: Deterministic git-diff anti-cheat guard (empty diff, scope creep, test/assertion deletion, hallucinated compiler claims) and review citation verifier.
- `memory_wire.py`: Vendor-neutral MemoryWire store (`remember` / `recall`) with Canary A/B promotion gating to block negative RSI drift.

## Quick Verification

```bash
python3 -m unittest discover -s deploy/orchestrator -p "test_*.py" -v
```
