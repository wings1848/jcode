# Custom Cluster Production Guide for `jcode`

This document summarizes the verified architecture for running `jcode` as a high-density headless Coding Agent cluster on `custom`.

## 1. Runtime Architecture

- **Shared Daemon Mode**: Run one `jcode serve --socket /run/jcode/cluster-daemon.sock` per node and multiplex sessions via `jcode acp --socket ...` or `jcode api-bridge`. This shares a single `SharedMcpPool` across sessions and keeps 10-way idle RSS under ~300 MB (vs ~800–1030 MB for independent heavy processes).
- **Container Sandbox Isolation**: Wrap write-capable workers inside `bubblewrap` (`bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --unshare-pid --die-with-parent`) with writable `--bind` mounts restricted strictly to each worker's isolated `git worktree` and `HOME`. Always run containers with `tini` (`--init`) as PID 1.
- **Sparse Worktrees**: For large repos, create worktrees with `git worktree add --no-checkout` + `git sparse-checkout set crates src` to avoid duplicating media/docs per worker.
- **Telemetry Off**: Always export `JCODE_NO_TELEMETRY=1` and `DO_NOT_TRACK=1`.

## 2. Rust Compilation & XFS/Btrfs CoW Target Caching

- **Pinned Toolchain**: Use **Rust `1.95.0`** (satisfies `aws-smithy-*` MSRV `1.94.1` and avoids Cargo `1.100.1` `[patch.crates-io]` internal error).
- **OOM-Safe Build Flags**: Use `lld` (`RUSTFLAGS="-C link-arg=-fuse-ld=lld"`), `CARGO_BUILD_JOBS=2` on 8 GiB nodes, `CARGO_BUILD_RUSTC_WRAPPER=""`, and avoid `[profile.release-lto]` on zero-swap containers.
- **CoW Target Reuse**: Warm one `target_base/` on XFS/Btrfs and clone per worktree with `cp -a --reflink=always target_base/ target_wt/` (milliseconds, ~0 bytes extra disk, zero Cargo lock contention).

## 3. Anti-Cheat & Verification Gates

- Every PR targeting `custom` must pass deterministic diff checks (non-empty diff, scoped files, no silent `#[test]` / `assert!` deletion) and truthful verification reporting.
- Verified upstream patch included in `deploy/cluster/patches/issue-2567-windows-network-retry.patch`.
