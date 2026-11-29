# Cloud setup (Vertex AI, pay per token)

The default model is gpt-oss-120b on Vertex AI's managed open-model API, billed to the project's
billing account. No GPU, VM or quota request is needed.

1. In the Cloud console, pick the project linked to the credit and set a budget alert (e.g. $25 and $40).
   Alerts warn; they do not cap spending. `code/batch.py --budget` stops launching runs at a limit.
2. Enable the API: `gcloud services enable aiplatform.googleapis.com`
3. In Vertex AI Model Garden, open "gpt-oss 120B" and "Qwen3 235B" and click **Enable** if asked
   (accepts the model terms). If the model id or region differs from `configs/models.json`, pass
   `--model-id` / `--location` or edit the preset.
4. Authentication uses `gcloud auth print-access-token` (Cloud Shell is already signed in), or the
   `VERTEX_ACCESS_TOKEN` environment variable. Never commit keys or tokens.
5. Check access with `python3 code/smoke.py gpt-oss-120b qwen3-235b --project PROJECT_ID`.

Long batches: Cloud Shell stops after about an hour without browser activity. For the full run, use a
small VM (e2-small, no GPU, a few cents an hour) or keep the tab active, and run inside `tmux`.
`code/batch.py` skips finished runs, so rerunning the same command resumes.

The local Ollama path (`--model gpt-oss:20b`) still works for a self-hosted GPU.
