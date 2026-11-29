# Full run: gpt-oss-120b, 4 arms x 30 seeds (Cloud Shell, aiforscience-516123)
- Code: branch claude/project-thread-9auc67 @ 4e0d71b (17 tests OK)
- Main pass: 01:14:58Z to 02:20:12Z (65 min, 16 workers): 109/120 OK, 11 failed (mostly HTTP 429; retry 1 failed on lost gcloud creds)
- Retry pass: 02:23:48Z to 02:42:10Z (18 min, 8 workers): remaining 11 completed
- Final: 120/120 run JSONs, 0 outstanding failures
- Total spend (sum of run estimated_cost_usd): $4.0649 (cap $15); plus model test ~$0.07
- Figures generated in Cloud Shell results/figures: governance.pdf/png, survival.pdf/png, paper_comparison.md (needed `pip install --user matplotlib`)
- GitHub push from Cloud Shell: not possible (no GitHub credentials there)
