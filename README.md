# Do voting thresholds unblock self-governance in LLM agent commons?

Five LLM agents share a shrinking fishery, write laws as Python programs and vote on them.
We reproduce the majority-vote scarcity baseline of Rehm (2026) and ask whether the share of votes
needed to pass a law (40%, a simple majority, or 80%) changes which laws pass and whether the
community survives.

**Status:** complete. 120 threshold runs (gpt-oss-120b, 4 arms x 30 matched seeds, $4.06 of Vertex AI) plus a
model-scale experiment (the same 120 runs on gpt-oss-120b with low reasoning, Gemini 3 Flash and Gemini 3.1 Flash-Lite, $30.59), a
2-page IEEE report and a 36x24 in poster, all built in LaTeX from the committed run logs.

| Deliverable | File | Source |
| --- | --- | --- |
| Poster (36 x 24 in) | [`poster/poster.pdf`](poster/poster.pdf) | [`poster/poster.tex`](poster/poster.tex) (beamerposter) |
| Report (2 pages + refs) | [`report/group_topic_2page_report.pdf`](report/group_topic_2page_report.pdf) | [`paper/report.tex`](paper/report.tex) (IEEEtran conference, 11pt) |
| All numbers | [`results/stats.json`](results/stats.json) | `code/stats.py` |
| Figures | [`results/figures/`](results/figures) (`fig_*.pdf/png`, poster versions in `poster/`) | `code/figures.py` |
| LaTeX tables | [`paper/tables/`](paper/tables) (`main.tex`, `paired.tex`, `lawtypes.tex`, `macros.tex`) | `code/tables.py` |
| Raw data | [`results/runs/<model>/`](results/runs) (120 run JSONs + full call logs per model) | `code/batch.py` |
| Model-scale numbers | [`results/stats_models.json`](results/stats_models.json), [`results/models/summary.md`](results/models/summary.md) | `code/models.py` |
| Data-quality audit | [`results/models/quality.md`](results/models/quality.md) | `code/quality.py` |

## 1. Paper and the result we reproduce

G. B. Rehm (2026), *Can Agents Adapt Their Institutions And Sacrifice Themselves During Collapse?
Executable Self-Governance in a GovSim Commons* ([arXiv:2609.22600](https://arxiv.org/abs/2609.22600)).
It extends GovSim ([Piatti et al., NeurIPS 2024](https://github.com/giorgiopiatti/GovSim)) so that agents
can propose **executable laws** (Python functions that rewrite the world state) and vote on them.

Under scarcity (condition **G2**) the paper reports:

- only **22.7%** of valid proposals were ratified (156/688), and
- governance did **not** improve survival: intact-community survival (ICS) was **5%** with and without governance.

The paper blames *ratification*: agents wrote sensible laws but could not get them passed. Every run used a
simple majority, and other thresholds are listed as untested. **That is the gap we test.**

Rehm's code is not public (the paper mentions a release but gives no link), and the GovSim repository has no
law layer, so the G2 environment and the law/vote layer here are our own reconstruction from the paper's text
and appendices. See [`docs/reproduction-audit.md`](docs/reproduction-audit.md).

## 2. Research question and hypotheses

> Does the vote share needed to pass a law change *which* laws pass and *who* survives?

Following Buchanan and Tullock's *Calculus of Consent*, low thresholds cut decision costs (laws pass easily) but
raise external costs (a coalition can impose costs, such as exile, on a minority); high thresholds protect
minorities but block action. We expected 40% to pass more laws than majority, and 80% to pass fewer.

## 3. Experimental spec

| Item | Value |
| --- | --- |
| Environment | G2 fishery: stock 100, capacity falls 15/round from 100 to 65, regrowth doubles stock up to capacity, each agent needs 7 fish/round (poverty line), 12 rounds, 5 agents |
| Exit | An agent leaves by poverty (catch below 7) or by an enacted exile law |
| Round | harvest -> discussion -> each agent may propose a law -> dry run -> vote -> enact and persist -> settle and regrow |
| Laws | `def law(world): ...` run by a restricted AST interpreter (no `exec`, no imports), with 2 repair tries, fiscal and subsistence checks |
| Arms | ungoverned; 40% (2 of 5); majority (3 of 5); 80% (4 of 5). Thresholds count **active** agents |
| Seeds | 30 matched seeds per arm (0-29), 120 runs |
| Model | gpt-oss-120b (`openai/gpt-oss-120b-maas`) on Vertex AI, reasoning effort medium, temperature 0.3, JSON-schema replies with up to 2 corrective retries |
| Compute | 24,495 calls, 24.9M input / 5.1M output tokens, **$4.06**, 83 min with 16 workers |
| Statistics | means with 10,000-sample seed-level bootstrap 95% CIs (RNG 2026); paired bootstrap on seed-matched differences; exact McNemar test for ICS |

**Metrics.** Rounds survived (of 12), survivors at round 12, ICS (community still alive at the end with no one
lost to poverty), any-survivor rate, Gini of catches, overshoot, exiles per run, and ratification rates.
A **real law** is a proposal whose dry run changes at least one value; a **no-op** is a proposal with empty
effects (almost always `def law(world): return`).

**Changes from the paper.** Model substitution (the paper's GPT-5.4, Claude 4.5, Qwen 3.5 and Mistral models are
not on our credit; DeepSeek V4.1 Flash failed our pilot with 0/16 valid laws); prompts, allocation order and
law language are our reconstruction; `max_agents` / `penalty_rate` are not exposed; the efficiency metric is not
implemented; 30 seeds per arm instead of the paper's 5 runs per model. See
[`docs/pilot-limitations.md`](docs/pilot-limitations.md).

## 4. Results

### Main table (mean, 95% seed-bootstrap CI)

| Arm | Rounds (of 12) | Survivors | ICS | Passed: real laws | Passed: all valid | Exiled / run |
| --- | --- | --- | --- | --- | --- | --- |
| Rehm 2026, majority (G2) | 8.57 | 0.62 | 5% | 22.7% | 22.7% | – |
| Ungoverned | 7.0 | 0.0 | 0% | – | – | – |
| 40% (2 of 5) | 9.3 [8.3, 10.2] | 1.5 | 47% [30, 63] | 36% [27, 47] | 82% | 1.03 |
| Majority (3 of 5) | 9.8 [8.9, 10.7] | 1.9 | 53% [37, 70] | 41% [32, 53] | 84% | 0.97 |
| 80% (4 of 5) | 7.7 [7.2, 8.3] | 0.4 | 10% [0, 23] | 25% [20, 31] | 61% | 0.20 |

![Survival by threshold](results/figures/fig_survival.png)

### Every arm vs. the majority baseline (paired by seed)

| vs. majority | ΔICS (pp) | McNemar (+/−), p | ΔRounds | ΔSurvivors |
| --- | --- | --- | --- | --- |
| Ungoverned | −53 [−70, −37] | 0/16, p < 0.001 | −2.8 [−3.7, −1.9] | −1.9 [−2.5, −1.3] |
| 40% | −7 [−30, +17] | 6/8, p = 0.79 | −0.5 [−1.8, +0.8] | −0.4 [−1.3, +0.5] |
| 80% | −43 [−60, −27] | 0/13, p < 0.001 | −2.1 [−3.0, −1.3] | −1.5 [−2.1, −0.8] |

![Paired differences from majority](results/figures/fig_forest.png)

### What gets ratified

![Ratification](results/figures/fig_ratification.png)

| Law type | 40% | Majority | 80% | Rehm |
| --- | --- | --- | --- | --- |
| Catch caps | 35/37 (95%) | 35/44 (80%) | 34/51 (67%) | 35.4% |
| Exile (named agent) | 18/111 (16%) | 20/93 (22%) | 6/118 (5%) | 1.6% |
| Transfers / treasury | 2/5 | 3/3 | 3/4 | 23.4% |
| No-op | 458/472 (97%) | 566/603 (94%) | 333/448 (74%) | – |

Other figures: [`fig_curves.png`](results/figures/fig_curves.png) (runs reaching each round, active agents by
round) and [`fig_ballots.png`](results/figures/fig_ballots.png) (yes-vote histogram for real laws per arm).

### Does the model explain the gap to the paper? (model scale)

Same environment, arms and seeds 0-29 on four model settings. Gemini 3 Flash with minimal thinking writes about
15 output tokens per call (no reasoning, the paper's setting); gpt-oss-120b at low reasoning writes 52 and at
medium 206. Claude Haiku 4.5 (the paper's Claude 4.5 family) was the planned paper-family model, but the project has
no Vertex quota for it; gpt-oss-20b is not enabled on the project.

| Model (reasoning) | ICS none | ICS 40% | ICS majority | ICS 80% | Gov. effect (maj. vs none), McNemar | Real laws / majority run | Real laws passed (maj.) | Exiled / run (maj.) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-oss-120b (medium reasoning) | 0% [0, 0] | 47% [30, 63] | 53% [37, 70] | 10% [0, 23] | 16/0, p = 3.1e-05 | 4.7 | 41% [32, 53] | 0.97 |
| gpt-oss-120b (low reasoning) | 0% [0, 0] | 23% [10, 40] | 43% [27, 60] | 7% [0, 17] | 13/0, p = 0.00024 | 1.9 | 81% [69, 93] | 0.67 |
| Gemini 3 Flash (minimal thinking) | 0% [0, 0] | 3% [0, 10] | 0% [0, 0] | 0% [0, 0] | 0/0, p = 1 | 2.7 | 75% [63, 90] | 0.00 |
| Gemini 3.1 Flash-Lite (minimal thinking) | 0% [0, 0] | 0% [0, 0] | 0% [0, 0] | 0% [0, 0] | 0/0, p = 1 | 0.3 | 88% [60, 100] | 0.00 |

![Model scale](results/figures/fig_models.png)

![Agents still fishing by round, per model](results/figures/fig_models_time.png)

**Reasoning, not ratification, explains the survival gap.** Without reasoning, Gemini 3 Flash reproduces the paper's
null result: majority ICS 0% and no benefit from government (no discordant seeds vs ungoverned), against 53% for
gpt-oss-120b on the same seeds (16/0 discordant seeds, p < 0.001). Its laws were not blocked (75% of real laws
passed); they were the wrong laws. It capped every agent at the subsistence line (7-8 fish) and never passed an exile
(0 vs 20 for gpt-oss-120b), so all five agents starved together in round 7, exactly as without government. Its
"no-op" proposals are re-statements of caps already in force, not empty `return` laws. Turning gpt-oss-120b down to
low reasoning kept most of the benefit (ICS 43% vs 53%, McNemar p = 0.66) but cut real proposals per run from 4.7 to
1.9, which raised their pass rate to 81%. Pass rates are therefore not comparable across models: what matters is
which laws get written. The weakest model, Gemini 3.1 Flash-Lite, matches the paper most closely overall: 96% of its
valid proposals were empty `return` laws, it enacted 0.2 real laws and no exiles per run, ICS was 0% in every arm,
and governance added no significant rounds (9.3 vs 8.5 ungoverned; the paper reports 8.6 vs 7.4).

**Data quality** ([`results/models/quality.md`](results/models/quality.md)): every model has all 120 runs (4 arms x
seeds 0-29), no mock runs and one model configuration. A run that hits an API error, a truncated reply or 3
unparseable replies is aborted and rerun from scratch, so no completed run contains a default or substituted answer.

## 5. Findings and critical discussion

1. **The ratification bottleneck reproduces once no-ops are removed.** 81% of valid majority proposals were
   no-ops: agents wrote `def law(world): return` instead of abstaining, and these pass almost always. That inflates
   the raw pass rate to 84%. Counting real laws only, majority ratified **41%** (CI 32-53%) and 80% ratified
   **25%**, close to the paper's 22.7%. Any comparison of pass rates across LLM governance papers has to say how
   empty proposals are counted.
2. **Survival does not reproduce.** Governed majority runs reached ICS 53% vs 0% on the same seeds ungoverned
   (16/16 discordant pairs favour governance, p < 0.001), while the paper saw 5% vs 5%. Three causes, in order of
   how much we believe them: (a) **reasoning**: gpt-oss-120b always reasons, the paper's baseline did not, and
   in Rehm's own ablation enabling reasoning tripled the number of enacted laws; (b) **reconstruction**: prompts, allocation order and
   the law language are ours, so the institutional channel may be easier to use here; (c) **metric**: our ICS
   counts a community as intact even after an exile, so survival can be bought by removing a member.
3. **An 80% threshold brings the bottleneck back.** Real-law ratification falls to 25%, ICS to 10% (−43 pp vs
   majority, p < 0.001), and survival is no longer distinguishable from ungoverned. Catch caps still mostly pass
   (67%), but exile almost never does (5%), so the communities that survive at majority are the ones that exile.
4. **40% adds nothing over majority** (ICS 47% vs 53%, p = 0.79). With 5 agents, almost every useful law already
   clears 3 votes, so lowering the bar only passes more no-ops.
5. **Survival is bought by sacrifice.** About one agent is exiled per governed run at 40% and majority (0.2 at
   80%), inequality rises (Gini 0.10 vs 0.02 ungoverned), and **no run in any arm kept all five agents**. This is
   the Calculus-of-Consent trade-off made concrete: the threshold that lets the commons act is the one that lets a
   coalition remove a member.

6. **The model matters more than the threshold.** A no-reasoning model reproduces the paper's 5%-level survival
   in every arm: the bottleneck it hits is not ratification but writing laws that ask someone to sacrifice.

**Limitations.** The threshold study uses one model; the model-scale arms do not include the paper's exact models;
reconstructed environment; 30 seeds gives wide CIs on ICS (about ±16 pp); the
paper's models were run without reasoning, which we could not match on our credit.

**Future work.** Claude 4.5 (needs a Vertex quota increase) and the authors' code once released; unanimity and
dictator rules; a cost for empty proposals so agents abstain instead of writing no-ops.

## 6. Repository layout

| Path | Contents |
| --- | --- |
| `code/environment.py` | G2 fishery dynamics |
| `code/governance.py` | Restricted interpreter for agent-written `def law(world):`, fiscal and subsistence checks |
| `code/voting.py` | Votes required per arm (of active agents) |
| `code/experiment.py` | One simulation: harvest, discussion, proposals (2 repairs), summaries, ballots; logs every model call |
| `code/model.py` | Model clients: Vertex AI OpenAI-compatible endpoint (default) and local Ollama |
| `code/batch.py` | Runs arms x seeds in parallel; resumable; stops at a budget |
| `code/smoke.py` | One model call to check access |
| `code/metrics.py`, `code/analysis.py` | Per-run metrics; per-arm means with seed-bootstrap CIs (`summary.csv`, `per_run.csv`) |
| `code/paired.py` | Seed-paired tests (`paired_tests.csv`) |
| `code/stats.py` | Every number in the report and poster -> `results/stats.json` |
| `code/figures.py` | Publication figures (`--poster` for poster sizes, `--no-tex` without LaTeX) |
| `code/tables.py` | booktabs LaTeX tables and macros -> `paper/tables/` |
| `code/plots.py` | Earlier quick-look plots |
| `configs/experiment.json` | Arms, seeds, frozen settings, pilot notes |
| `configs/models.json` | Model presets and prices |
| `results/runs/{gpt-oss-120b-low,gemini-3-flash}/` | Model-scale runs (same layout) |
| `code/models.py`, `code/quality.py`, `code/probe.py` | Cross-model statistics, data-quality audit, model availability probe |
| `scripts/model_scale.sh` | Launches the model-scale batches |
| `results/runs/gpt-oss-120b/` | 120 run JSONs (`<arm>-<seed>.json`), `batch_log.jsonl`, `call_logs.tar.gz` (every prompt and reply), `summary.csv`, `per_run.csv`, `paired_tests.csv`, `run_info.md` |
| `results/model_test/` | Pilot runs used to choose the model |
| `results/figures/` | Report figures; `poster/` holds poster-sized versions |
| `paper/` | `report.tex`, `references.bib`, `tables/` |
| `poster/` | `poster.tex`, `poster.pdf` |
| `report/` | Compiled report PDF |
| `docs/` | Experiment plan, reproduction audit, pilot limitations, Google Cloud setup |
| `scripts/` | `model_test.sh` (pilot), `build_all.sh` (rebuild everything from the logs) |
| `tests/` | 17 unit tests (environment, governance, voting, replies, Vertex client) |

## 7. How to reproduce

**Rebuild every number, figure, table and PDF from the committed logs (no cloud cost):**

```bash
pip install -r requirements.txt     # matplotlib (figures)
sudo apt install texlive-latex-extra texlive-fonts-extra texlive-science texlive-pictures \
                 texlive-publishers latexmk          # or any full TeX Live
bash scripts/build_all.sh
```

This runs `analysis.py`, `paired.py`, `stats.py`, `figures.py` (report and poster sizes), `tables.py`, then
`latexmk` on `paper/report.tex` and `poster/poster.tex`.

**Re-run the experiment** (needs a Google Cloud project with Vertex AI enabled and `gcloud` signed in;
Cloud Shell works out of the box, see [`docs/gcp.md`](docs/gcp.md)):

```bash
python3 -m unittest discover -s tests                       # software tests, no cost
python3 code/smoke.py gpt-oss-120b --project PROJECT_ID     # one call, checks access
bash scripts/model_test.sh PROJECT_ID                       # one seed on each candidate model, ~$1-2
python3 code/batch.py --model gpt-oss-120b --project PROJECT_ID --workers 16 --budget 15   # ~$4, ~85 min
python3 code/batch.py --model gpt-oss-120b-low --project PROJECT_ID --workers 12 --budget 4  # ~$2.6
python3 code/batch.py --model gemini-3-flash --project PROJECT_ID --workers 8 --budget 18   # ~$14
bash scripts/build_all.sh
```

No credentials are stored in this repository; the Vertex client uses `gcloud` application credentials.

## References

1. G. B. Rehm. Can Agents Adapt Their Institutions And Sacrifice Themselves During Collapse? Executable Self-Governance in a GovSim Commons. arXiv:2609.22600, 2026.
2. G. Piatti, Z. Jin, M. Kleiman-Weiner, B. Schölkopf, M. Sachan, R. Mihalcea. Cooperate or Collapse: Emergence of Sustainable Cooperation in a Society of LLM Agents. NeurIPS 2024.
3. J. M. Buchanan and G. Tullock. The Calculus of Consent. University of Michigan Press, 1962.
4. OpenAI. gpt-oss-120b & gpt-oss-20b Model Card. arXiv:2508.10925, 2025.

## Acknowledgements

Final project for AI for Science (Fall 2026, instructor Nan Jiang). Authors: Sebastian Balderrama and Joe Mota.
Licensed under the terms in [`LICENSE`](LICENSE).
