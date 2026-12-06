#!/usr/bin/env bash
set -euo pipefail

# Enforce telemetry opt-out for enterprise/cluster deployments
export JCODE_NO_TELEMETRY=1
export DO_NOT_TRACK=1

# Default Unix socket for shared daemon + SharedMcpPool multiplexing
export JCODE_SOCKET="${JCODE_SOCKET:-/run/jcode/cluster-daemon.sock}"
mkdir -p "$(dirname "${JCODE_SOCKET}")"

# Optional OpenAI-compatible AI gateway configuration
# Export JCODE_OPENAI_COMPAT_API_BASE, OPENAI_COMPAT_API_KEY, JCODE_OPENAI_COMPAT_DEFAULT_MODEL
exec jcode serve --socket "${JCODE_SOCKET}"
