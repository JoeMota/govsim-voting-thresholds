# Voting thresholds and self-governance in LLM agent societies

Five LLM agents share a shrinking fishery, write laws as Python programs and vote on them.
We ask whether the share of votes needed to pass a law (40%, a simple majority, or 80%)
changes which laws pass and whether the community survives.

**Status:** pipeline built and tested; real-model runs not yet collected. No results below are final.

## Paper and the result we reproduce

Rehm (2026), *Can Agents Adapt Their Institutions And Sacrifice Themselves During Collapse?
Executable Self-Governance in a GovSim Commons* ([arXiv:2609.22600](https://arxiv.org/abs/2609.22600)),
extends GovSim ([Piatti et al., 2024](https://github.com/giorgiopiatti/GovSim)) so agents can enact
executable laws. Under scarcity (condition G2) only **22.7%** of valid proposals were ratified and
governance did not improve survival (intact-community survival **5%** in both arms). Every run used
majority voting. We reproduce the G2 majority baseline and then vary the threshold.

## Layout

| Path | Contents |
| --- | --- |
| `code/environment.py` | G2 fishery: stock 100, capacity falls 15/round to 65, regrowth doubles up to capacity, poverty line 7, 12 rounds |
| `code/governance.py` | Restricted interpreter for agent-written `def law(world):` (no `exec`), fiscal and subsistence checks |
| `code/voting.py` | Votes required per arm: 40% = 2 of 5, majority = 3 of 5, 80% = 4 of 5 (of active agents) |
| `code/experiment.py` | One simulation: harvest, discussion, proposals (2 repairs), summaries, ballots; logs every model call |
| `code/model.py` | Model clients: Vertex AI pay-per-token API (default) and local Ollama |
| `code/batch.py` | Runs arms x seeds in parallel; resumable; stops at a budget |
| `code/analysis.py`, `code/plots.py` | Per-arm means with seed-bootstrap 95% intervals; figures and a paper-comparison table |
| `configs/` | `experiment.json` (arms, seeds), `models.json` (model presets and prices) |
| `results/` | Run outputs (`*.json` per run, `*.jsonl` full call logs), summaries, figures |
| `docs/` | Experiment plan, reproduction audit, known limitations, cloud setup |

## Implementation

- **Model:** gpt-oss-120b via Vertex AI (medium reasoning, temperature 0.3). Qwen3 235B Instruct is the
  alternative under test. The paper's eight models (GPT-5.4 Nano/Mini, Claude 4.5 Haiku/Sonnet,
  Qwen 3.5, Mistral) are not available on our Google Cloud credit, so this is a model substitution.
- **Design:** 4 arms (ungoverned, 40%, majority, 80%) x 30 matched seeds, 5 agents, 12 rounds.
- **Replies:** agents answer in JSON; malformed replies get up to two corrective retries, all logged.
- **Metrics:** rounds survived, survivors, intact-community survival (ICS), any-survivor rate, Gini,
  overshoot, exile, and pooled valid-proposal pass rate (bootstrap over seeds, not ballots).
- **Changes from the paper:** independent reconstruction of the law layer and prompts (no released code);
  restricted law language; `max_agents`/`penalty_rate` not exposed; efficiency metric not implemented.
  See `docs/reproduction-audit.md` and `docs/pilot-limitations.md`.

## How to reproduce

Needs Python 3.10+, `pip install -r requirements.txt` (plots only), and a Google Cloud project with the
Vertex AI API enabled and `gcloud` signed in (Cloud Shell works out of the box). See `docs/gcp.md`.

```bash
python3 -m unittest discover -s tests                       # software tests, no cost
python3 code/smoke.py gpt-oss-120b --project PROJECT_ID     # one call, checks access
bash scripts/model_test.sh PROJECT_ID                       # one seed on each candidate model, ~$1-2
python3 code/batch.py --model gpt-oss-120b --project PROJECT_ID --workers 16 --budget 15
python3 code/analysis.py results/runs/gpt-oss-120b --out results/runs/gpt-oss-120b/summary.csv
python3 code/plots.py results/runs/gpt-oss-120b/summary.csv --out results/figures
```

Compute: the pilot run on gpt-oss-120b took 326 calls, 13 minutes and $0.06; all 120 runs are expected to cost
about $5-8 and take 1.5-2 hours with 16 parallel workers.

## Results

Pending.

## References

1. G. B. Rehm. Executable Self-Governance in a GovSim Commons. 2026. arXiv:2609.22600.
2. G. Piatti et al. Cooperate or Collapse: Emergence of Sustainable Cooperation in a Society of LLM Agents. NeurIPS 2024.
3. J. M. Buchanan and G. Tullock. The Calculus of Consent. 1962.

## Acknowledgements

Final project for AI for Science (Fall 2026, instructor Nan Jiang). Authors: Sebastian Balderrama, Joe Mota.
