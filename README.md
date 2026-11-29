# Voting thresholds and self-governance in LLM agent societies

Five LLM agents share a shrinking fishery, write laws as Python programs and vote on them.
We ask whether the share of votes needed to pass a law (40%, a simple majority, or 80%)
changes which laws pass and whether the community survives.

**Status:** all 120 runs complete (gpt-oss-120b, 30 seeds per arm, $4.06). Report and poster are in progress.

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
python3 code/paired.py results/runs/gpt-oss-120b/per_run.csv
```

Compute: all 120 runs cost $4.06 on Vertex AI and took 83 minutes with 16 parallel workers (Cloud Shell).

## Results

| Arm | Passed (all valid) | Passed (real laws) | Rounds (of 12) | Survivors | ICS | Exiled/run |
| --- | --- | --- | --- | --- | --- | --- |
| Rehm 2026, majority (G2) | 22.7% | 22.7% | 8.57 | 0.62 | 5% | – |
| Ungoverned | – | – | 7.0 | 0.0 | 0% | – |
| 40% (2 of 5) | 82% | 36% | 9.3 | 1.5 | 47% | 1.03 |
| Majority (3 of 5) | 84% | 41% | 9.8 | 1.9 | 53% | 0.97 |
| 80% (4 of 5) | 61% | 25% | 7.7 | 0.4 | 10% | 0.20 |

"Real laws" change at least one value in the dry run; about three quarters of valid proposals were no-op programs
(`def law(world): return`) that agents wrote instead of abstaining.

![Survival by threshold](results/figures/survival.png)

- **Ratification partly reproduced, survival not.** Counting real laws, majority ratified 41% (95% CI 32-53%) vs the
  paper's 22.7%. But governance clearly improved survival over the same seeds ungoverned (ICS 53% vs 0%, McNemar
  p < 0.001), unlike the paper's 5% vs 5%. Likely causes: a reasoning model (the paper's baseline did not reason), our
  reconstructed environment and prompts, and survival bought by exile (no run kept all five agents).
- **An 80% threshold brings the ratification bottleneck back:** real-law pass rate 25%, ICS 10% (p < 0.001 vs majority),
  no longer distinguishable from ungoverned. **40% adds nothing over majority** (p = 0.79).
- **Trade-off:** thresholds that let laws pass also produce exile (~1 per run vs 0.2 at 80%) and higher inequality.

Per-arm intervals: `results/runs/gpt-oss-120b/summary.csv`; seed-paired tests: `paired_tests.csv`; per-run table:
`per_run.csv`; every run's JSON is in the same folder and the full call logs are in `call_logs.tar.gz`.

## References

1. G. B. Rehm. Executable Self-Governance in a GovSim Commons. 2026. arXiv:2609.22600.
2. G. Piatti et al. Cooperate or Collapse: Emergence of Sustainable Cooperation in a Society of LLM Agents. NeurIPS 2024.
3. J. M. Buchanan and G. Tullock. The Calculus of Consent. 1962.

## Acknowledgements

Final project for AI for Science (Fall 2026, instructor Nan Jiang). Authors: Sebastian Balderrama, Joe Mota.
