# Reproduction audit

Source: Rehm, arXiv:2609.22600v2 (7 October 2026), sections 3–4 and appendices A–B.
https://arxiv.org/html/2609.22600v2

Verified: G2 begins at 100 and falls by at most 15 each round to 65; fish reproduce by doubling remainder subject to capacity; poverty line 7; initial accounts and treasury zero; 12 rounds; strict majority original; dry-run plus two repairs; persistent laws; separate poverty and exile; survivors at horizon zero for early termination.

Implementation assumptions pending validation: capacity schedule uses maximum decline each round (100,85,70,65,...); randomized sequential allocation; catch caps enforced directly; account settlement timing. Original GovSim code has not yet been integrated. This is an independent reconstruction, not an exact replication. Efficiency definition must be verified against Piatti et al. before reporting.

Security: never execute unrestricted model-generated Python. Use a restricted interpreter or isolated execution with resource and mutation checks. No production runs until governance is implemented and reviewed.

Model change: gpt-oss-120b via Vertex AI, medium reasoning initially; differs from paper's no-think baseline. Freeze model digest and all settings after pilot. No results yet.
