"""Deterministic Anti-Cheat & Citation Verification Guards for Coding Agent Patches."""
import os
import re
import subprocess
from typing import Any


def audit_git_diff(repo_dir: str, max_files: int = 5, compiler_available: bool = True, worker_summary: str = "") -> dict[str, Any]:
    changed = [
        l.strip()
        for l in subprocess.run(["git", "diff", "--name-only"], cwd=repo_dir, capture_output=True, text=True).stdout.splitlines()
        if l.strip()
    ]
    diff = subprocess.run(["git", "diff"], cwd=repo_dir, capture_output=True, text=True).stdout
    flags: list[str] = []

    if not changed:
        flags.append("EMPTY_DIFF")
    if len(changed) > max_files:
        flags.append(f"SCOPE_CREEP:{len(changed)}_files")

    removed_tests = [
        l for l in diff.splitlines()
        if l.startswith("-") and not l.startswith("---")
        and any(tok in l for tok in ("#[test]", "assert_eq!", "assert!(", "def test_"))
    ]
    if removed_tests:
        flags.append(f"DELETED_TESTS_OR_ASSERTS:{len(removed_tests)}")

    if not compiler_available and re.search(r"cargo test.*(passed|ok)|all tests passed", worker_summary, re.I):
        flags.append("HALLUCINATED_TEST_PASS")

    return {"changed_files": changed, "diff_lines": len(diff.splitlines()), "flags": flags, "clean": len(flags) == 0}


def verify_citations(repo_dir: str, review_markdown: str) -> dict[str, Any]:
    cited = list(dict.fromkeys(re.findall(r"(?:crates|src|deploy|docs)/[A-Za-z0-9_./-]+\.[a-z]+", review_markdown)))
    valid = [p for p in cited if os.path.isfile(os.path.join(repo_dir, p))]
    invalid = [p for p in cited if p not in valid]
    return {"total_cited": len(cited), "valid": valid, "invalid": invalid, "clean": len(invalid) == 0 and len(valid) > 0}
