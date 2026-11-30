# Model-scale run: gemini-3.1-flash-lite, 4 arms x 30 seeds (Cloud Shell, aiforscience-516123)
- Model config: `{"backend": "vertex", "model": "google/gemini-3.1-flash-lite", "location": "global", "temperature": 0.3, "max_tokens": 4096, "reasoning_effort": "minimal", "json_mode": "schema", "dropped_fields": []}` (max_retries 12, 12 workers)
- Batch log: 2026-11-29T22:37:41 to 2026-11-30T04:19:53 (UTC), across 5 launches (Cloud Shell restarts); 120/120 run JSONs; 11 failed attempts (9 rate limit 429, 2 truncated replies), each rerun from scratch
- Spend (sum of run estimated_cost_usd, list prices): $14.22
- Call logs: call_logs.tar.gz (every prompt, reply and raw response, plus batch.out)
- Results copied out of Cloud Shell as a tarball (Cloud Shell has no GitHub credentials)
