"""Seed-paired comparisons between arms from a per-run table (arm,seed,rounds,survivors,ics,...).
ICS: exact two-sided McNemar test on discordant seeds. Rounds and survivors: mean paired
difference with a 95% bootstrap interval over seeds (10,000 resamples).
Usage: python3 code/paired.py results/runs/gpt-oss-120b/per_run.csv"""
import csv, random, sys
from math import comb
rows = list(csv.DictReader(open(sys.argv[1])))
d = {}
for r in rows: d.setdefault(r["arm"], {})[int(r["seed"])] = r
def mcnemar(a, b, seeds):
    n10 = sum(int(d[a][s]["ics"]) > int(d[b][s]["ics"]) for s in seeds)
    n01 = sum(int(d[a][s]["ics"]) < int(d[b][s]["ics"]) for s in seeds)
    n = n10 + n01
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(n10, n01) + 1)) / 2 ** n) if n else 1.0
    return n10, n01, p
def boot(a, b, field, seeds):
    diffs = [float(d[a][s][field]) - float(d[b][s][field]) for s in seeds]
    rng = random.Random(2026)
    means = sorted(sum(rng.choices(diffs, k=len(diffs))) / len(diffs) for _ in range(10000))
    return sum(diffs) / len(diffs), means[250], means[9749]
print("comparison,ics_a_only,ics_b_only,mcnemar_p,rounds_diff,rounds_lo,rounds_hi,survivors_diff,survivors_lo,survivors_hi")
for a, b in [("40", "ungoverned"), ("majority", "ungoverned"), ("80", "ungoverned"), ("40", "majority"), ("majority", "80"), ("40", "80")]:
    seeds = sorted(set(d[a]) & set(d[b]))
    m = mcnemar(a, b, seeds); r = boot(a, b, "rounds", seeds); s = boot(a, b, "survivors", seeds)
    print(f"{a} vs {b},{m[0]},{m[1]},{m[2]:.2g},{r[0]:.2f},{r[1]:.2f},{r[2]:.2f},{s[0]:.2f},{s[1]:.2f},{s[2]:.2f}")
