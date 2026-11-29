#!/usr/bin/env bash
# One tiny call per candidate model id / region (fractions of a cent). Usage: bash scripts/probe_models.sh PROJECT
cd "$(dirname "$0")/.."
python3 code/probe.py --project "${1:?project}" \
  claude-haiku-4.5 claude-haiku-4.5@us-east5 claude-haiku-4.5@europe-west1 \
  claude-haiku-4.5=claude-sonnet-4-5@20250929 claude-haiku-4.5=claude-sonnet-4-5@20250929@us-east5 \
  qwen3-235b gpt-oss-20b@us-central1 gpt-oss-20b@us-east5 \
  gemini-2.5-flash=google/gemini-2.5-flash-lite gemini-2.5-flash=google/gemini-3-flash-preview \
  gemini-2.5-flash=google/gemini-3-pro-preview gemini-2.5-flash=google/gemini-2.0-flash-001 \
  gpt-oss-20b=meta/llama-3.3-70b-instruct-maas@us-central1 \
  gpt-oss-20b=meta/llama-4-maverick-17b-128e-instruct-maas@us-east5 \
  qwen3-235b=qwen/qwen3-next-80b-a3b-instruct-maas
