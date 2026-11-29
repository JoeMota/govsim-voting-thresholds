# Experiment plan

Research question: Does the ratification threshold affect governance and survival in a resource-scarce LLM fishery?

## Design
Five agents, up to 12 rounds, 30 matched seeds per arm (raised from 10 after the pilot showed about $0.06 per run): ungoverned, 40%, strict majority, 80%. Thresholds apply to active agents; majority requires floor(n/2)+1. Use gpt-oss-120b via the Vertex AI pay-per-token API (Qwen3 235B under test as an alternative), a model substitution from the proposal. Freeze model version, prompts, environment, and decoding settings before production runs.

## Reproduction
Target Rehm (2026), https://arxiv.org/abs/2609.22600, G2 scarcity condition. Proposal reports 22.7% valid proposal ratification and 5% intact-community survival; verify paper denominators and model-specific benchmarks before comparison. Underlying environment: https://github.com/giorgiopiatti/GovSim.

## Outputs
Log per-round state, proposals, validation, ballots, enacted laws, harvests, exits and model responses. Aggregate valid-proposal pass rate, rounds survived, survivors, intact survival, Gini, efficiency, overshoot and exile. Use matched-seed comparisons and seed-level bootstrap intervals; do not treat correlated ballots as independent runs.

## Milestones
- [ ] Verify original environment, prompts, law API and metrics
- [x] Implement and test environment and governance
- [x] Validate Vertex AI integration and pilot cost (scripts/model_test.sh)
- [x] Run 120 simulations (30 seeds per arm)
- [x] Analyze measured results
- [ ] Produce poster and two-page report

Results: see README and results/runs/gpt-oss-120b/.
