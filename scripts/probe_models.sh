#!/usr/bin/env bash
# One tiny call per candidate model id / region (fractions of a cent). Usage: bash scripts/probe_models.sh PROJECT [tries...]
cd "$(dirname "$0")/.."
P="${1:?project}"; shift
python3 code/probe.py --project "$P" ${@:-gemini-2.5-flash gemini-2.5-flash=google/gemini-2.5-flash-lite gemini-2.5-flash=google/gemini-2.5-pro gemini-2.5-flash=google/gemini-3-flash-preview gemini-2.5-flash=google/gemini-3-pro-preview gemini-2.5-flash=google/gemini-2.0-flash-001}
